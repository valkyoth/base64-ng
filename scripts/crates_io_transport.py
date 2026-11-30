"""Bounded pacing and index checks for updates to existing crates.io crates."""

import json
import math
import re
import subprocess
import sys
import time
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError
from urllib.request import Request, urlopen


UPDATE_INTERVAL = 120
MAX_REGISTRY_WAIT = 600  # Per index confirmation or upload retry sequence.
MAX_INDEX_BYTES = 8 * 1024 * 1024
MAX_RECORD_BYTES = 256 * 1024  # Excludes the JSON-lines LF separator.


def delay(seconds, reason):
    seconds = math.ceil(seconds)
    if seconds > 3600:
        raise RuntimeError(f"{reason}: requested wait exceeds one hour; stop and resume later")
    if seconds > 0:
        print(f"{reason}: waiting {seconds}s", flush=True)
        time.sleep(seconds)


def retry_delay(hint, minimum):
    if hint is None:
        return minimum
    hint = hint.strip()
    if re.fullmatch(r"[0-9]+", hint):
        return max(minimum, int(hint))
    when = parsedate_to_datetime(hint)
    if when.tzinfo is None:
        raise ValueError("registry retry time lacks a timezone")
    return max(minimum, when.timestamp() - time.time())


def matches_index(response, name, version, expected_checksum):
    remaining = MAX_INDEX_BYTES
    found = False
    while True:
        line = response.readline(min(MAX_RECORD_BYTES + 2, remaining + 1))
        if not line:
            return found
        remaining -= len(line)
        if remaining < 0:
            raise ValueError(f"{name}: registry index response exceeds limit")
        if len(line.removesuffix(b"\n")) > MAX_RECORD_BYTES:
            raise ValueError(f"{name}: registry index record exceeds limit")
        row = json.loads(line)
        if row["name"] != name:
            raise ValueError(f"{name}: mismatched registry record")
        if row["vers"] == version:
            if found:
                raise ValueError(f"{name} {version}: duplicate registry record")
            if row["yanked"] is not False:
                raise ValueError(f"{name} {version} is yanked")
            actual = row.get("cksum")
            if not isinstance(actual, str) or actual != expected_checksum:
                raise ValueError(f"{name} {version}: registry checksum mismatch")
            found = True


def remaining(deadline):
    seconds = deadline - time.monotonic()
    if seconds <= 0:
        raise RuntimeError("registry wait budget exhausted; verify publication before resuming")
    return seconds


def retry_wait(deadline, seconds, reason):
    # Never shorten a registry-mandated delay in order to fit our budget.
    if math.ceil(seconds) >= remaining(deadline):
        raise RuntimeError(f"{reason}: retry exceeds the registry wait budget")
    delay(seconds, reason)
    remaining(deadline)


def indexed(name, version, expected_checksum, deadline):
    # All names in PUBLISH_ORDER are at least four ASCII characters.
    request = Request(f"https://index.crates.io/{name[:2]}/{name[2:4]}/{name}",
                      headers={"User-Agent": "base64-ng-release (github.com/valkyoth/base64-ng)"})
    for attempt in range(4):
        try:
            with urlopen(request, timeout=min(20, remaining(deadline))) as response:
                match = matches_index(response, name, version, expected_checksum)
                remaining(deadline)
                return match
        except HTTPError as exc:
            if exc.code == 404:
                return False
            if exc.code != 429 or attempt == 3:
                raise
            retry_wait(deadline, retry_delay(exc.headers.get("Retry-After"), 60), "Registry read limited")


def wait_index(name, version, expected_checksum):
    deadline = time.monotonic() + MAX_REGISTRY_WAIT
    for attempt in range(31):
        if indexed(name, version, expected_checksum, deadline):
            return
        if attempt != 30:
            retry_wait(deadline, 10, f"Waiting for {name} {version} in the index")
    raise RuntimeError(f"{name} {version} not yet visible; verify the upload before resuming")


def upload(command, root, name, version, expected_checksum):
    deadline = time.monotonic() + MAX_REGISTRY_WAIT
    for attempt in range(4):
        remaining(deadline)
        result = subprocess.run(command, cwd=root, text=True, stderr=subprocess.PIPE)
        print(result.stderr, end="", file=sys.stderr, flush=True)
        if result.returncode == 0:
            return
        # A download error or a timeout after uploading does not justify another write.
        err = result.stderr
        if (attempt == 3 or not re.search(
                r"(?im)^error: failed to publish[^\n]*registry at https://crates\.io(?:/|\s|$)", err)
                or not re.search(r"(?im)^\s*(?:failed to get a 200 OK response, got 429\b|"
                                 r"the remote server responded with an error \(status 429\b)", err)):
            raise subprocess.CalledProcessError(result.returncode, command)
        header = re.search(r"(?im)^\s*retry-after:[ \t]*([^\r\n]+)", err)
        body = re.search(r'(?i)try again after ([A-Za-z]{3}, [^"\n]+? GMT)', err)
        hint = header or body
        retry_wait(deadline, retry_delay(hint[1] if hint else None, UPDATE_INTERVAL), f"{name}: upload limited")
        if indexed(name, version, expected_checksum, deadline):
            raise RuntimeError(f"{name} {version} is already visible; verify before resuming")
