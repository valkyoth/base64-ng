"""Exercise registry pacing and failure handling without sleeping or publishing."""
import io
from contextlib import redirect_stderr, redirect_stdout
import subprocess
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

import crates_io_transport as tx
import release_crates as release


LIMIT = ("error: failed to publish to registry at https://crates.io\n"
         "  failed to get a 200 OK response, got 429\n  retry-after: 180\n")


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
            tx.upload(["cargo", "publish"], ".", "base64-ng", "2.1.2")
        self.assertEqual(events, ["upload", 180, "check", "upload"])

    def test_visible_or_ambiguous_upload_is_not_replayed(self):
        for msg, error in [(LIMIT, RuntimeError), ("download failed: 429", subprocess.CalledProcessError),
                           ("timed out after upload", subprocess.CalledProcessError)]:
            with self.subTest(msg=msg), patch.object(tx.subprocess, "run", return_value=Mock(
                    returncode=1, stderr=msg)) as upload, patch.object(tx, "delay"), \
                    patch.object(tx, "indexed", return_value=True), self.assertRaises(error):
                try:
                    tx.upload([], ".", "base64-ng", "2.1.2")
                finally:
                    self.assertEqual(upload.call_count, 1)

    def test_persistent_rate_limits_stop_after_four_attempts(self):
        limited = Mock(returncode=1, stderr=LIMIT)
        with patch.object(tx.subprocess, "run", return_value=limited) as upload, \
                patch.object(tx, "delay") as delay, patch.object(tx, "indexed", return_value=False):
            with self.assertRaises(subprocess.CalledProcessError):
                tx.upload([], ".", "base64-ng", "2.1.2")
            self.assertEqual((upload.call_count, delay.call_count), (4, 3))
        with patch.object(tx, "urlopen", side_effect=HTTPError("", 429, "", {}, None)) as read, \
                patch.object(tx, "delay") as delay:
            with self.assertRaises(HTTPError):
                tx.indexed("base64-ng", "2.1.2")
            self.assertEqual((read.call_count, delay.call_count), (4, 3))

    def test_wait_for_exact_live_version(self):
        missing = HTTPError("", 404, "", {}, None)
        limited = HTTPError("", 429, "", {"Retry-After": "75"}, None)
        old = b'{"name":"base64-ng","vers":"2.1.1","yanked":false}\n'
        new = old.replace(b"2.1.1", b"2.1.2")
        with patch.object(tx, "urlopen", side_effect=[missing, limited, io.BytesIO(old),
                                                      io.BytesIO(old + new)]), patch.object(tx, "delay") as delay:
            tx.wait_index("base64-ng", "2.1.2")
            self.assertEqual([call.args[0] for call in delay.call_args_list], [10, 75, 10])
        for invalid in [new.replace(b"false", b"true"), new.replace(b"base64-ng", b"other")]:
            with patch.object(tx, "urlopen", return_value=io.BytesIO(invalid)), self.assertRaises(ValueError):
                tx.wait_index("base64-ng", "2.1.2")

    def test_bounds_and_retry_times(self):
        with patch.object(tx, "indexed", return_value=False) as read, patch.object(tx, "delay"):
            with self.assertRaises(RuntimeError):
                tx.wait_index("base64-ng", "2.1.2")
            self.assertEqual(read.call_count, 31)
        with patch.object(tx.time, "time", return_value=1000):
            self.assertEqual(tx.retry_delay("Thu, 01 Jan 1970 00:25:00 GMT", 120), 500)
            self.assertEqual(tx.retry_delay("1", 120), 120)
        with self.assertRaises(ValueError):
            tx.retry_delay("invalid", 120)
        with self.assertRaises(RuntimeError):
            tx.delay(3601, "rate limit")

    def test_dry_run_never_contacts_registry_or_sleeps(self):
        from types import SimpleNamespace
        args = SimpleNamespace(allow_dirty=False, no_verify=False, dry_run=True, skip_checks=False)
        with patch.object(tx, "wait_index") as read, patch.object(tx, "delay") as delay, \
                patch.object(tx, "upload") as upload:
            release.publish_sequence(args, ["base64-ng"], {"crates": {"base64-ng": {"version": "2.1.2"}}})
        for mock in (read, delay, upload):
            mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
