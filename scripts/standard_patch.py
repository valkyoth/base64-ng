"""Standard maintenance closeout for the explicitly reviewed 2.1 patches."""
import tomllib

import scoped_candidate as metadata
from scoped_campaign import git
from scoped_evidence import read_regular


RELEASE = {"version": "2.1.1", "policy": "selective-patch"}
REVIEWED = "9a045427e28ad431c4405dfc5bf3ae6f4c5e7950"
SYNC_RELEASE = {"version": "2.1.2", "policy": "synced-family"}
SYNC_REVIEWED = "dddd238a27b5c802bc387f4acaa26e8ed146a9ad"
SYNC_TRANSPORT_FIX = "2bab11137133335acbf17ed74d0e99184c197a81"
RVV_RELEASE = {"version": "2.1.3", "policy": "synced-family"}
RVV_BASELINE = "2c854a7fa5dcc22a5160fce3b3ea986a8249065d"
TOOLCHAIN_RELEASE = {"version": "2.1.4", "policy": "synced-family"}
TOOLCHAIN_BASELINE = "1e853bb0908f09885e75085090964dbe7b6597a4"
SYNC_RELEASES = (SYNC_RELEASE, RVV_RELEASE, TOOLCHAIN_RELEASE)
PATCH_RELEASES = (RELEASE, *SYNC_RELEASES)
TRANSPORT_PATHS = {"docs/RELEASE.md", "scripts/crates_io_transport.py",
                   "scripts/test-crates-io-transport.py"}
SYNC_CLOSEOUT_PATHS = {
    "docs/RELEASE_STANDARD.md", "scripts/standard_patch.py", "scripts/standard_release.py",
    "scripts/test-standard-release.py", "scripts/test-release-readiness.sh",
}
# Only these regular-file blobs may replace the original CI inputs. Keep
# workflow paths out of CLOSEOUT_PATHS (which permits further content edits).
CI_CORRECTION = {
    ".github/workflows/ci.yml": "bdf95251ce5c7213910b7570ca0d90efe482084b",
    "scripts/test-ci-release-mode.py": "a6abdfe3090e61023f2ac1506c1dfc3d5c66b93a",
}
CLOSEOUT_PATHS = {
    "security/pentest/v2.1.1.md", "docs/RELEASE_STANDARD.md",
    "scripts/scoped_candidate.py", "scripts/standard_patch.py", "scripts/standard_release.py",
    "scripts/test-standard-release.py", "scripts/validate-release-readiness.sh",
    "scripts/test-release-readiness.sh",
}
CHECKS = {"security-review", "artifact-inspection", "compiler-and-dependency-validation"}


def plan(root):
    return tomllib.loads(read_regular(root / "release-crates.toml").decode())


def check_sync_history(root, tip, anchor, required_fix):
    seen_fix = required_fix is None
    while tip != anchor:
        # Inspect actual parent headers, not a path-filtered or simplified git log.
        header = git(root, "cat-file", "commit", tip).split(b"\n\n", 1)[0]
        parents = [line[7:].decode("ascii") for line in header.split(b"\n") if line.startswith(b"parent ")]
        if len(parents) != 1:
            raise ValueError("maintenance history must be linear: " + tip)
        parent = parents[0]
        allowed = TRANSPORT_PATHS if tip == required_fix else SYNC_CLOSEOUT_PATHS
        raw = git(root, "diff-tree", "-r", "-t", "--raw", "--no-commit-id", "--no-renames",
                  "--ignore-submodules=none", "-z", parent, tip, "--")
        # With renames disabled each raw record is exactly metadata NUL path NUL.
        fields = raw.split(b"\0")
        touched = set()
        for i in range(0, len(fields) - 1, 2):
            old, new = fields[i].split()[:2]
            path = fields[i + 1].decode()
            if old == b":040000" and new == b"040000" and path in ("docs", "scripts"):
                continue  # Existing container trees for the permitted regular files.
            if path not in allowed:
                raise ValueError(f"change outside the reviewed maintenance scope at {tip}: {path}")
            if old not in (b":100644", b":100755") or new != old[1:]:
                raise ValueError(f"maintenance closeout file removed or mode changed at {tip}: {path}")
            touched.add(path)
        if tip == required_fix:
            if touched != TRANSPORT_PATHS:
                raise ValueError("registry timing correction inventory mismatch")
            seen_fix = True
        tip = parent
    if not seen_fix:
        raise ValueError("required registry timing correction is missing from maintenance history")


def impact(root, current, release):
    if release == TOOLCHAIN_RELEASE:
        anchor = TOOLCHAIN_BASELINE
    elif release == RVV_RELEASE:
        anchor = RVV_BASELINE
    elif release == SYNC_RELEASE:
        anchor = SYNC_REVIEWED
    elif release == RELEASE:
        anchor = REVIEWED
    else:
        raise ValueError("unsupported maintenance release plan")
    git(root, "merge-base", "--is-ancestor", anchor, current["commit"])
    paths = sorted(filter(None, git(root, "diff", "--no-renames", "--ignore-submodules=none", "--name-only", "-z",
                                    anchor, current["commit"]).decode().split("\0")))
    if release in SYNC_RELEASES:
        required_fix = SYNC_TRANSPORT_FIX if release == SYNC_RELEASE else None
        check_sync_history(root, current["commit"], anchor, required_fix)
    else:
        unexpected = set(paths) - CLOSEOUT_PATHS
        if unexpected == CI_CORRECTION.keys() and all(
            git(root, "ls-tree", current["commit"], "--", path).decode().rstrip("\n")
            == f"100644 blob {blob}\t{path}" for path, blob in CI_CORRECTION.items()
        ):
            unexpected.clear()
        if unexpected:
            raise ValueError("change outside the reviewed maintenance scope: " +
                             ", ".join(sorted(unexpected)))
    return {"baseline": {"commit": anchor,
                         "tree": git(root, "rev-parse", anchor + "^{tree}").decode().strip()},
            "paths": paths}


def ci_jobs(release):
    # The pinned CI correction changes provisioning, not the required job matrix.
    jobs = {"Format, lint, test, and audit", "2.1 feature gates", "Miri",
            "Address, Leak, and Thread Sanitizers", "Big-endian QEMU functional evidence",
            "RISC-V QEMU and RVV candidate evidence", "AArch64 SVE QEMU candidate evidence"}
    for version in ("1.90.0", "1.91.0", "1.92.0", "1.93.0", "1.94.0", "1.95.0",
                    "1.96.0", "1.96.1", "1.97.0", "1.97.1", "1.98.0", "1.98.1",
                    "1.99.0", "1.99.1", "1.100.0"):
        jobs.add(f"Rust compatibility ({version})")
    for target in ("x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu",
                   "x86_64-unknown-freebsd", "wasm32-unknown-unknown", "thumbv7em-none-eabihf"):
        jobs.update((f"Rust 1.90 target contract ({target})", f"no_std target build ({target})"))
    for os in ("ubuntu-latest", "macos-latest", "macos-15", "macos-26", "macos-15-intel",
               "windows-latest"):
        jobs.add(f"Platform tests ({os})")
    if release in SYNC_RELEASES:
        jobs.add("Rust compatibility (1.100.1)")
        if release == TOOLCHAIN_RELEASE:
            jobs.add("Rust compatibility (1.101.0)")
    elif release != RELEASE:
        raise ValueError("unsupported maintenance release plan")
    return jobs


def verify(root, evidence, current, inventory):
    value = plan(root)
    release = value["release"]
    if (release not in PATCH_RELEASES or value["npm"]["publish"] is not True
            or value["npm"]["version"] != release["version"]):
        raise ValueError("not the reviewed maintenance release plan")
    selected = {name for name, entry in value["crates"].items() if entry["publish"] is True}
    # impact() pins the plan (and hence every package name) to the reviewed tree.
    if release in SYNC_RELEASES and (len(selected) != 13 or selected != set(value["crates"])):
        raise ValueError("expected the complete synchronized maintenance family")
    metadata.verify_ci_jobs(evidence, current, inventory, ci_jobs(release))
    metadata.verify_build(evidence, current, inventory)
    metadata.verify_package_set(root, evidence, current, inventory, value, selected)

    expected = {"RELEASE-CHECKLIST.json", "candidate/security-review.md", metadata.CI,
                metadata.RUST, metadata.NPM, *metadata.SBOMS, "sbom-MANIFEST.txt",
                "reproducible/MANIFEST.txt"}
    expected.update("reproducible/" + name for pair in metadata.REPRO_PAIRS for name in pair)
    expected.update("candidate/npm/" + name for name in (
        "package.tgz", "files.txt", "PROVENANCE.json", "base64-ng-scalar.wasm", "base64-ng-simd128.wasm"))
    for name in selected:
        expected.update((f"candidate/rust/{name}-{release['version']}.crate",
                         f"candidate/rust/{name}-files.txt"))
    if (set(inventory["files"]) != expected or set(inventory["directories"]) !=
            {"candidate", "candidate/rust", "candidate/npm", "reproducible"}):
        raise ValueError("unexpected files in maintenance evidence collection")
