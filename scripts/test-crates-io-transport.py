"""Exercise registry pacing and failure handling without sleeping or publishing."""
import hashlib
import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

import crates_io_transport as tx
import release_crates as release


LIMIT = ("error: failed to publish to registry at https://crates.io\n"
         "  failed to get a 200 OK response, got 429\n  retry-after: 180\n")
DIGEST = "a" * 64


def record(**fields):
    row = dict(name="base64-ng", vers="2.1.2", yanked=False, cksum=DIGEST)
    row.update(fields)
    return json.dumps(row).encode() + b"\n"


class TransportTests(unittest.TestCase):
    def setUp(self):
        # Deliberately simulated Cargo errors must not look like failures in CI logs.
        self.enterContext(redirect_stderr(io.StringIO()))
        self.enterContext(redirect_stdout(io.StringIO()))

    def test_explicit_upload_limit_checks_index_before_retry(self):
        events = []
        replies = iter([Mock(returncode=1, stderr=LIMIT), Mock(returncode=0, stderr="")])
        def upload(*args, **kwargs):
            events.append("upload")
            return next(replies)
        with patch.object(tx.subprocess, "run", upload), \
                patch.object(tx, "delay", side_effect=lambda n, why: events.append(n)), \
                patch.object(tx, "indexed", side_effect=lambda *a: events.append("check")):
            tx.upload(["cargo", "publish"], ".", "base64-ng", "2.1.2", DIGEST)
        self.assertEqual(events, ["upload", 180, "check", "upload"])

    def test_visible_or_ambiguous_upload_is_not_replayed(self):
        for msg, error in [(LIMIT, RuntimeError), ("download failed: 429", subprocess.CalledProcessError),
                           ("timed out after upload", subprocess.CalledProcessError)]:
            with self.subTest(msg=msg), patch.object(tx.subprocess, "run", return_value=Mock(
                    returncode=1, stderr=msg)) as upload, patch.object(tx, "delay"), \
                    patch.object(tx, "indexed", return_value=True), self.assertRaises(error):
                try:
                    tx.upload([], ".", "base64-ng", "2.1.2", DIGEST)
                finally:
                    self.assertEqual(upload.call_count, 1)

    def test_persistent_rate_limits_stop_after_four_attempts(self):
        limited = Mock(returncode=1, stderr=LIMIT)
        with patch.object(tx.subprocess, "run", return_value=limited) as upload, \
                patch.object(tx, "delay") as delay, patch.object(tx, "indexed", return_value=False):
            with self.assertRaises(subprocess.CalledProcessError):
                tx.upload([], ".", "base64-ng", "2.1.2", DIGEST)
            self.assertEqual((upload.call_count, delay.call_count), (4, 3))
        with patch.object(tx, "urlopen", side_effect=HTTPError("", 429, "", {}, None)) as read, \
                patch.object(tx, "delay") as delay:
            with self.assertRaises(HTTPError):
                tx.indexed("base64-ng", "2.1.2", DIGEST, tx.time.monotonic() + tx.MAX_REGISTRY_WAIT)
            self.assertEqual((read.call_count, delay.call_count), (4, 3))

    def test_wait_for_exact_live_version(self):
        missing = HTTPError("", 404, "", {}, None)
        limited = HTTPError("", 429, "", {"Retry-After": "75"}, None)
        old = record(vers="2.1.1")
        new = record()
        with patch.object(tx, "urlopen", side_effect=[missing, limited, io.BytesIO(old),
                                                      io.BytesIO(old + new)]), patch.object(tx, "delay") as delay:
            tx.wait_index("base64-ng", "2.1.2", DIGEST)
            self.assertEqual([call.args[0] for call in delay.call_args_list], [10, 75, 10])
        for invalid in [new.replace(b"false", b"true"), new.replace(b"base64-ng", b"other")]:
            with patch.object(tx, "urlopen", return_value=io.BytesIO(invalid)), self.assertRaises(ValueError):
                tx.wait_index("base64-ng", "2.1.2", DIGEST)

    def test_index_polls_and_nested_limits_share_one_clock(self):
        now = [0]
        def sleep(seconds):
            now[0] += seconds
        limited = HTTPError("", 429, "", {"Retry-After": "300"}, None)
        with patch.object(tx.time, "monotonic", side_effect=lambda: now[0]), \
                patch.object(tx.time, "sleep", side_effect=sleep) as waits, \
                patch.object(tx, "urlopen", side_effect=[limited, io.BytesIO(), limited]) as requests:
            with self.assertRaisesRegex(RuntimeError, "wait budget"):
                tx.wait_index("base64-ng", "2.1.2", DIGEST)
        self.assertEqual([c.args[0] for c in waits.call_args_list], [300, 10])
        self.assertEqual(requests.call_count, 3)

    def test_upload_and_index_recheck_share_retry_budget(self):
        limited = Mock(returncode=1, stderr=LIMIT.replace("180", "595"))
        with patch.object(tx.time, "monotonic", side_effect=[0, 0, 0, 595, 595, 596]), \
                patch.object(tx.time, "sleep") as waits, patch.object(tx.subprocess, "run", return_value=limited) as upload, \
                patch.object(tx, "urlopen", side_effect=HTTPError("", 429, "", {}, None)) as read:
            with self.assertRaisesRegex(RuntimeError, "wait budget"):
                tx.upload([], ".", "base64-ng", "2.1.2", DIGEST)
        waits.assert_called_once_with(595)
        self.assertEqual(read.call_args.kwargs["timeout"], 5)
        self.assertEqual(upload.call_count, 1)

    def test_deadline_exhaustion_never_schedules_another_attempt(self):
        digest_args = ("base64-ng", "2.1.2", DIGEST)
        with patch.object(tx.time, "monotonic", return_value=500), patch.object(tx.time, "sleep") as sleep:
            with self.assertRaisesRegex(RuntimeError, "wait budget"):
                tx.retry_wait(600, 99.1, "read limited")
            sleep.assert_not_called()
        with patch.object(tx.time, "monotonic", side_effect=[0, 0, 1, 601]), \
                patch.object(tx.time, "sleep") as sleep, patch.object(tx, "urlopen", return_value=io.BytesIO()) as read:
            with self.assertRaisesRegex(RuntimeError, "wait budget"):
                tx.wait_index(*digest_args)
            self.assertEqual(read.call_count, 1)
            sleep.assert_not_called()

    def test_exact_record_and_total_limits(self):
        body = record(vers="2.1.1") + record()
        size = len(record()) - 1
        class LimitedStream(io.BytesIO):
            def readline(self, limit=-1):
                if not 0 < limit <= size + 2:
                    raise AssertionError("unbounded read")
                return super().readline(limit)

        with patch.object(tx, "MAX_RECORD_BYTES", size), patch.object(tx, "MAX_INDEX_BYTES", len(body)):
            for valid in (body, body[:-1]):
                self.assertTrue(tx.matches_index(LimitedStream(valid), "base64-ng", "2.1.2", DIGEST))
            for invalid, reason in [(body + b" ", "response"), (record() + b" " * (size + 1), "record"),
                                    (b" " + record(), "record")]:
                with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason + " exceeds"):
                    tx.matches_index(LimitedStream(invalid), "base64-ng", "2.1.2", DIGEST)

    def test_index_requires_a_unique_matching_checksum(self):
        missing = json.loads(record())
        del missing["cksum"]
        for body in (json.dumps(missing).encode(), record(cksum=None), record(cksum="b" * 64),
                     record(cksum=123), record() + record()):
            with self.subTest(body=body), self.assertRaisesRegex(ValueError, "checksum|duplicate"):
                tx.matches_index(io.BytesIO(body), "base64-ng", "2.1.2", DIGEST)

    def test_upload_limit_checks_local_digest_before_retry(self):
        limited = Mock(returncode=1, stderr=LIMIT)
        with patch.object(tx.subprocess, "run", return_value=limited) as upload, \
                patch.object(tx, "delay"), patch.object(tx, "urlopen", return_value=io.BytesIO(record())), \
                self.assertRaisesRegex(ValueError, "checksum"):
            try:
                tx.upload([], ".", "base64-ng", "2.1.2", "b" * 64)
            finally:
                self.assertEqual(upload.call_count, 1)

    def test_mismatch_blocks_dependents_even_on_resume_and_skip_checks(self):
        args = SimpleNamespace(allow_dirty=False, no_verify=False, dry_run=False, skip_checks=True)
        names = ("base64-ng", "base64-ng-serde")
        plan = {"crates": {name: {"version": "2.1.2"} for name in names}}
        for resume in (False, True):
            with self.subTest(resume=resume), patch.object(release, "package_checksum", return_value="b" * 64), \
                    patch.object(tx, "urlopen", return_value=io.BytesIO(record())), patch.object(tx, "upload") as upload:
                with self.assertRaisesRegex(ValueError, "checksum"):
                    release.publish_sequence(args, names[1:] if resume else names, plan,
                                             prior=names[:1] if resume else ())
                self.assertEqual(upload.call_count, 0 if resume else 1)

    def test_digest_comes_from_a_fresh_package(self):
        targets = []
        def pack(command, *, dry_run):
            self.assertFalse(dry_run)
            target = Path(command[command.index("--target-dir") + 1])
            self.assertFalse(list(target.iterdir()))
            self.assertEqual(command[:5], ["cargo", "package", "--locked", "--registry", "crates-io"])
            targets.append(target)
            (target / "package").mkdir()
            (target / "package/base64-ng-2.1.2.crate").write_bytes(b"candidate")
        with patch.object(release, "run", side_effect=pack):
            for _ in range(2):
                self.assertEqual(release.package_checksum("base64-ng", "2.1.2", SimpleNamespace(allow_dirty=False)),
                                 hashlib.sha256(b"candidate").hexdigest())
        self.assertNotEqual(*targets)
        self.assertFalse(any(target.exists() for target in targets))

    def test_bounds_and_retry_times(self):
        with patch.object(tx, "indexed", return_value=False) as read, patch.object(tx, "delay"):
            with self.assertRaises(RuntimeError):
                tx.wait_index("base64-ng", "2.1.2", DIGEST)
            self.assertEqual(read.call_count, 31)
        with patch.object(tx.time, "time", return_value=1000):
            self.assertEqual(tx.retry_delay("Thu, 01 Jan 1970 00:25:00 GMT", 120), 500)
            self.assertEqual(tx.retry_delay("1", 120), 120)
        with self.assertRaises(ValueError):
            tx.retry_delay("invalid", 120)
        with self.assertRaises(RuntimeError):
            tx.delay(3601, "rate limit")

    def test_dry_run_never_contacts_registry_or_sleeps(self):
        args = SimpleNamespace(allow_dirty=False, no_verify=False, dry_run=True, skip_checks=False)
        with patch.object(tx, "wait_index") as read, patch.object(tx, "delay") as delay, \
                patch.object(tx, "upload") as upload, patch.object(release, "package_checksum") as package:
            release.publish_sequence(args, ["leaf"], {"crates": {n: {"version": "2.1.2"}
                                     for n in ("core", "leaf")}}, prior=["core"])
        for mock in (read, delay, upload, package):
            mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
