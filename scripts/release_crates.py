#!/usr/bin/env python3
"""Publish base64-ng workspace crates in crates.io dependency order."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import crates_io_transport as transport

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - release host guard.
    print("Python 3.11+ is required because this script uses tomllib.", file=sys.stderr)
    raise


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "release-crates.toml"
CHANGE_KINDS = ("code", "dependency", "metadata", "unchanged")
RELEASE_POLICIES = ("synced-family", "selective-patch", "development-blocked")

PUBLISH_ORDER = (
    "base64-ng",
    "base64-ng-imap",
    "base64-ng-mime",
    "base64-ng-multibase",
    "base64-ng-password",
    "base64-ng-openpgp",
    "base64-ng-pem",
    "base64-ng-sanitization",
    "base64-ng-derive",
    "base64-ng-serde",
    "base64-ng-bytes",
    "base64-ng-subtle",
    "base64-ng-tokio",
)


def run(command: list[str], *, dry_run: bool) -> None:
    print(f"+ {' '.join(command)}", flush=True)
    if dry_run:
        return
    subprocess.run(command, cwd=ROOT, check=True)


def capture(command: list[str]) -> str:
    return subprocess.check_output(command, cwd=ROOT, text=True).strip()


def try_capture(command: list[str]) -> str | None:
    result = subprocess.run(
        command,
        cwd=ROOT,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def load_toml(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def parse_version(version: str) -> tuple[int, int, int]:
    parts = version.split(".")
    if len(parts) != 3:
        raise RuntimeError(f"version must be MAJOR.MINOR.PATCH: {version}")
    try:
        major, minor, patch = (int(part) for part in parts)
    except ValueError as exc:
        raise RuntimeError(f"version must be numeric: {version}") from exc
    return (major, minor, patch)


def release_version(plan_path: Path = DEFAULT_PLAN) -> str:
    plan = load_toml(plan_path)
    return plan["release"]["version"]


def cargo_metadata() -> dict:
    raw = capture(["cargo", "metadata", "--format-version", "1", "--no-deps"])
    return json.loads(raw)


def workspace_packages(metadata: dict) -> dict[str, dict]:
    workspace_ids = set(metadata["workspace_members"])
    return {
        package["name"]: package
        for package in metadata["packages"]
        if package["id"] in workspace_ids
    }


def release_plan(plan_path: Path) -> dict:
    plan = load_toml(plan_path)
    release = plan.get("release", {})
    crates = plan.get("crates", {})
    npm = plan.get("npm", {})
    version = release.get("version")
    policy = release.get("policy")
    if not isinstance(version, str):
        raise RuntimeError("release-crates.toml is missing [release].version")
    if policy not in RELEASE_POLICIES:
        raise RuntimeError(
            "release-crates.toml has unsupported [release].policy "
            f"{policy!r}; expected one of {RELEASE_POLICIES}"
        )
    if set(crates) != set(PUBLISH_ORDER):
        raise RuntimeError(
            "release-crates.toml crates are not in sync with PUBLISH_ORDER: "
            f"expected {tuple(sorted(PUBLISH_ORDER))}, actual {tuple(sorted(crates))}"
        )
    parse_version(version)
    for package_name, entry in crates.items():
        validate_plan_entry(package_name, entry, version, policy)
    validate_release_policy(crates, version, policy)
    validate_npm_plan(npm, policy, version)
    return {"version": version, "policy": policy, "crates": crates, "npm": npm}


def validate_npm_plan(
    entry: dict, policy: str = "synced-family", release: str | None = None
) -> None:
    name = entry.get("name")
    previous = entry.get("previous_version")
    version = entry.get("version")
    change = entry.get("change")
    publish = entry.get("publish")
    reason = entry.get("reason")
    if name != "@valkyoth/base64-ng-wasm-loader":
        raise RuntimeError("npm release plan has an unexpected package name")
    if not all(
        isinstance(value, str) for value in (previous, version, change, reason)
    ):
        raise RuntimeError("npm release plan has incomplete metadata")
    if change not in CHANGE_KINDS:
        raise RuntimeError(f"npm release plan has invalid change kind {change!r}")
    if not isinstance(publish, bool):
        raise RuntimeError("npm release plan publish must be true or false")

    previous_version = parse_version(previous)
    planned_version = parse_version(version)
    if policy == "development-blocked":
        if publish:
            raise RuntimeError("npm publication is forbidden under development-blocked")
        if version != release or planned_version <= previous_version:
            raise RuntimeError("npm development version must increase to the release version")
        return
    if change == "unchanged":
        if planned_version != previous_version:
            raise RuntimeError(
                "unchanged npm package version differs from previous_version"
            )
        if publish:
            raise RuntimeError("unchanged npm package cannot be selected for publication")
    else:
        if planned_version <= previous_version:
            raise RuntimeError("changed npm package must increase its independent version")
        if not publish:
            raise RuntimeError("changed npm package must be selected for publication")


def validate_release_policy(crates: dict, release: str, policy: str) -> None:
    if policy == "synced-family":
        if any(
            entry["version"] != release or not entry["publish"]
            for entry in crates.values()
        ):
            raise RuntimeError(
                "synced-family releases must publish every crate at the release version"
            )
    elif policy == "selective-patch":
        core = crates["base64-ng"]
        if core["version"] != release or not core["publish"]:
            raise RuntimeError(
                "selective patch releases must publish base64-ng at the release version"
            )


def validate_plan_entry(
    package_name: str,
    entry: dict,
    release: str,
    policy: str = "synced-family",
) -> None:
    previous = entry.get("previous_version")
    version = entry.get("version")
    change = entry.get("change")
    publish = entry.get("publish")
    reason = entry.get("reason")
    if not all(isinstance(value, str) for value in (previous, version, change, reason)):
        raise RuntimeError(f"{package_name} has incomplete release plan metadata")
    if change not in CHANGE_KINDS:
        raise RuntimeError(f"{package_name} has invalid change kind {change!r}")
    if not isinstance(publish, bool):
        raise RuntimeError(f"{package_name} publish must be true or false")

    previous_version = parse_version(previous)
    planned_version = parse_version(version)
    release_parts = parse_version(release)

    if policy == "development-blocked":
        if planned_version <= previous_version:
            raise RuntimeError(f"{package_name} development version must increase")
        if planned_version != release_parts:
            raise RuntimeError(
                f"{package_name} development version must be {release}"
            )
        if publish:
            raise RuntimeError(
                f"{package_name} cannot publish while the release plan is "
                "development-blocked"
            )
        return

    if policy == "selective-patch" and change != "unchanged":
        if planned_version != release_parts:
            raise RuntimeError(
                f"{package_name} is selected for the selective patch, so version "
                f"must be {release}"
            )
        same_line = planned_version[:2] == previous_version[:2]
        patch_bump = planned_version[2] > previous_version[2]
        if not same_line or not patch_bump:
            raise RuntimeError(
                f"{package_name} selective patch must increase the patch version "
                "on the same major/minor line"
            )
        if not publish:
            raise RuntimeError(
                f"{package_name} changed under selective-patch but publish is false"
            )

    if change == "code":
        if planned_version != release_parts:
            raise RuntimeError(
                f"{package_name} has code changes, so version must be {release}"
            )
        if not publish:
            raise RuntimeError(f"{package_name} has code changes but publish is false")
    elif change in ("dependency", "metadata"):
        if policy == "synced-family":
            if (
                planned_version != release_parts
                or planned_version <= previous_version
                or not publish
            ):
                raise RuntimeError(
                    f"{package_name} synchronized dependency/metadata change must "
                    "increase to the release version and publish"
                )
            return
        same_line = planned_version[:2] == previous_version[:2]
        patch_bump = planned_version[2] > previous_version[2]
        if not same_line or not patch_bump:
            raise RuntimeError(
                f"{package_name} {change}-only bumps must stay on the existing "
                "minor line and increase only the patch number"
            )
        if not publish:
            raise RuntimeError(
                f"{package_name} has {change}-only changes but publish is false"
            )
    else:
        if planned_version != previous_version:
            raise RuntimeError(
                f"{package_name} is unchanged but version differs from previous_version"
            )
        if publish:
            raise RuntimeError(f"{package_name} is unchanged but publish is true")


def require_clean_tree(*, allow_dirty: bool) -> None:
    if allow_dirty:
        return

    status = capture(["git", "status", "--porcelain"])
    if status:
        print("Refusing to publish from a dirty worktree:", file=sys.stderr)
        print(status, file=sys.stderr)
        print("Commit or stash changes, or pass --allow-dirty.", file=sys.stderr)
        sys.exit(1)


def verify_publish_order(packages: dict[str, dict], plan: dict) -> None:
    package_names = tuple(packages)
    expected_names = tuple(sorted(PUBLISH_ORDER))
    actual_names = tuple(sorted(package_names))
    if actual_names != expected_names:
        raise RuntimeError(
            "release_crates.py PUBLISH_ORDER is not in sync with workspace "
            f"packages: expected {expected_names}, actual {actual_names}"
        )

    seen: set[str] = set()
    for package_name in PUBLISH_ORDER:
        package = packages[package_name]
        planned_version = plan["crates"][package_name]["version"]
        if package["version"] != planned_version:
            raise RuntimeError(
                f"{package_name} is version {package['version']}, "
                f"expected {planned_version}"
            )
        if plan.get("policy") == "development-blocked" and package.get("publish") != []:
            raise RuntimeError(f"{package_name} must declare publish = false during development")
        if plan["crates"][package_name]["publish"] and package.get("publish") == []:
            raise RuntimeError(f"{package_name} is selected but its manifest blocks publication")

        for dependency in package["dependencies"]:
            dependency_name = dependency["name"]
            if dependency_name in packages and dependency_name not in seen:
                raise RuntimeError(
                    f"{package_name} depends on {dependency_name}, but "
                    f"{dependency_name} appears later in PUBLISH_ORDER"
                )
        seen.add(package_name)


def verify_npm_package(plan: dict) -> None:
    package_dir = ROOT / "packages" / "base64-ng-wasm-loader"
    package = json.loads((package_dir / "package.json").read_text(encoding="utf-8"))
    lock = json.loads((package_dir / "package-lock.json").read_text(encoding="utf-8"))
    npm = plan["npm"]
    if plan.get("policy") == "development-blocked" and package.get("private") is not True:
        raise RuntimeError("npm development package must be private")
    if npm.get("publish", False) and package.get("private") is True:
        raise RuntimeError("selected npm package is private")
    if package.get("name") != npm["name"]:
        raise RuntimeError("npm package name does not match release plan")
    if package.get("version") != npm["version"]:
        raise RuntimeError("npm package version does not match release plan")
    if lock.get("name") != npm["name"] or lock.get("version") != npm["version"]:
        raise RuntimeError("npm lock root does not match release plan")
    locked_package = lock.get("packages", {}).get("", {})
    if (
        locked_package.get("name") != npm["name"]
        or locked_package.get("version") != npm["version"]
    ):
        raise RuntimeError("npm locked package does not match release plan")


def npm_plan_output(plan: dict) -> str:
    npm = plan["npm"]
    selected = "true" if npm["publish"] else "false"
    return (
        f"release={plan['version']}\nname={npm['name']}\n"
        f"version={npm['version']}\npublish={selected}"
    )


def check_release_tag(version: str, *, require_tag: bool) -> None:
    tag = f"v{version}"
    head = try_capture(["git", "rev-parse", "HEAD"])
    tagged_commit = try_capture(["git", "rev-list", "-n", "1", tag])
    if head is None or tagged_commit is None:
        message = f"release tag {tag!r} was not found"
        if require_tag:
            print(f"Refusing to publish: {message}.", file=sys.stderr)
            sys.exit(1)
        print(f"Warning: {message}.", file=sys.stderr)
        return

    if head != tagged_commit:
        message = f"HEAD is not tagged as {tag} (HEAD {head}, {tag} {tagged_commit})"
        if require_tag:
            print(f"Refusing to publish: {message}.", file=sys.stderr)
            sys.exit(1)
        print(f"Warning: {message}.", file=sys.stderr)
        return

    tag_signature = subprocess.run(
        [str(ROOT / "scripts" / "verify-release-tag.sh"), tag],
        cwd=ROOT,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if tag_signature.returncode != 0:
        detail = (tag_signature.stderr or tag_signature.stdout).strip()
        message = f"release tag {tag!r} is not signed or could not be verified"
        if detail:
            message = f"{message}: {detail}"
        if require_tag:
            print(f"Refusing to publish: {message}.", file=sys.stderr)
            sys.exit(1)
        print(f"Warning: {message}.", file=sys.stderr)
        return

    print(f"Release tag {tag} points at HEAD and has an authorized signature.")


def confirm_no_verify(args: argparse.Namespace) -> int:
    if not args.no_verify or args.dry_run:
        return 0

    print(
        "\nWARNING: --no-verify bypasses cargo package verification.\n"
        "Use it only with a documented release incident or crates.io issue.\n"
        "Type 'no-verify confirmed' to continue:",
        file=sys.stderr,
    )
    response = input().strip()
    if response != "no-verify confirmed":
        print("Aborted.", file=sys.stderr)
        return 1
    return 0


def publish_dry_run(package: str, args: argparse.Namespace) -> None:
    command = ["cargo", "publish", "--locked", "--registry", "crates-io", "-p", package, "--dry-run"]
    if args.allow_dirty:
        command.append("--allow-dirty")
    run(command, dry_run=args.dry_run)


def run_preflight(args: argparse.Namespace, steps: tuple[str, ...]) -> None:
    if args.skip_checks:
        print("Skipping preflight checks by request.")
        return

    parse_version(args.version)
    if args.full_gate:
        # Publishing is post-tag. Repeat strict evidence without the pre-tag
        # rule that the release tag must still be absent.
        run(["scripts/stable_release_gate.sh", "candidate"], dry_run=args.dry_run)
        return

    run(["scripts/checks.sh"], dry_run=args.dry_run)


def publish_plan(plan: dict) -> tuple[str, ...]:
    return tuple(
        package
        for package in PUBLISH_ORDER
        if plan["crates"][package]["publish"]
    )


def selected_steps(start_at: str, steps: tuple[str, ...]) -> tuple[str, ...]:
    if not steps:
        return ()
    try:
        index = steps.index(start_at)
    except ValueError as exc:
        raise RuntimeError(f"unknown package for --start-at: {start_at}") from exc
    return steps[index:]


def package_checksum(package: str, version: str, args: argparse.Namespace) -> str:
    # Never use an archive left over from an earlier release attempt.
    with tempfile.TemporaryDirectory(prefix="base64-ng-package-") as target:
        command = ["cargo", "package", "--locked", "--registry", "crates-io",
                   "--target-dir", target, "--no-verify", "-p", package]
        if args.allow_dirty:
            command.append("--allow-dirty")
        run(command, dry_run=False)
        with (Path(target) / "package" / f"{package}-{version}.crate").open("rb") as archive:
            return hashlib.file_digest(archive, "sha256").hexdigest()


def publish_command(package: str, args: argparse.Namespace) -> list[str]:
    command = ["cargo", "publish", "--locked", "--registry", "crates-io", "-p", package]
    if args.allow_dirty:
        command.append("--allow-dirty")
    if args.no_verify:
        command.append("--no-verify")
    return command


def publish_sequence(args: argparse.Namespace, steps: tuple[str, ...], plan: dict, *, prior=()) -> None:
    for package in prior:
        version = plan["crates"][package]["version"]
        if args.dry_run:
            print(f"[dry-run] would verify previously published {package} {version}")
        else:
            transport.wait_index(package, version, package_checksum(package, version, args))
    next_upload = 0.0
    for package in steps:
        if not args.skip_checks:
            publish_dry_run(package, args)
        version = plan["crates"][package]["version"]
        command = publish_command(package, args)
        if args.dry_run:
            print(f"+ {' '.join(command)}")
            print(f"[dry-run] would verify the indexed checksum for {package} {version}")
            continue
        checksum = package_checksum(package, version, args)
        transport.delay(next_upload - time.monotonic(), "Publication pacing")
        print(f"+ {' '.join(command)}", flush=True)
        transport.upload(command, ROOT, package, version, checksum)
        next_upload = time.monotonic() + transport.UPDATE_INTERVAL
        transport.wait_index(package, version, checksum)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Publish base64-ng workspace crates in crates.io order."
    )
    parser.add_argument(
        "--version",
        default=None,
        help="Expected release version. Defaults to release-crates.toml.",
    )
    parser.add_argument(
        "--plan",
        default=str(DEFAULT_PLAN),
        help="Path to the per-crate release plan.",
    )
    parser.add_argument(
        "--npm-plan",
        action="store_true",
        help="Validate and print the npm package release-plan entry, then exit.",
    )
    parser.add_argument(
        "--start-at",
        default=None,
        choices=PUBLISH_ORDER,
        help="Resume publishing at a package if an earlier step already succeeded.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate publish order and versions, then exit.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print publish commands without running them or waiting.",
    )
    parser.add_argument(
        "--allow-dirty",
        action="store_true",
        help="Allow publishing from a dirty worktree and pass --allow-dirty to cargo.",
    )
    parser.add_argument(
        "--skip-checks",
        action="store_true",
        help="Skip local checks and cargo publish dry-runs before publishing.",
    )
    parser.add_argument(
        "--full-gate",
        action="store_true",
        help=(
            "Run scripts/stable_release_gate.sh candidate before publishing. "
            "This opts into the high-assurance campaign. By default, the publish "
            "helper assumes standard or high-assurance release readiness was "
            "completed before tagging; see docs/RELEASE_STANDARD.md."
        ),
    )
    parser.add_argument(
        "--no-verify",
        action="store_true",
        help="Pass --no-verify to cargo publish. Use only with a documented reason.",
    )
    parser.add_argument(
        "--require-tag",
        action="store_true",
        help="Refuse to continue unless HEAD matches the v<version> release tag.",
    )
    parser.add_argument(
        "--allow-untagged",
        action="store_true",
        help=(
            "Allow publishing from an untagged HEAD. Use only for a documented "
            "crates.io recovery incident."
        ),
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Do not ask for the initial confirmation.",
    )
    args = parser.parse_args()
    raw_plan_path = Path(args.plan)
    plan_path = (
        raw_plan_path
        if raw_plan_path.is_absolute()
        else (ROOT / raw_plan_path).resolve()
    )
    plan = release_plan(plan_path)
    if args.version is None:
        args.version = plan["version"]
    elif args.version != plan["version"]:
        print(
            f"Refusing to publish: --version {args.version} does not match "
            f"{plan_path.name} release {plan['version']}.",
            file=sys.stderr,
        )
        return 1

    verify_npm_package(plan)
    if args.npm_plan:
        print(npm_plan_output(plan))
        return 0

    metadata = cargo_metadata()
    packages = workspace_packages(metadata)
    verify_publish_order(packages, plan)

    if args.check:
        print("release_crates.py publish order is up to date.")
        print(f"release_crates.py release plan is {args.version}.")
        if plan["policy"] == "development-blocked":
            print(f"release_crates.py publishing is blocked during {args.version} development.")
        return 0

    if plan["policy"] == "development-blocked":
        print(
            "Refusing to publish: release-crates.toml policy is "
            "development-blocked.",
            file=sys.stderr,
        )
        return 1

    require_clean_tree(allow_dirty=args.allow_dirty or args.dry_run)
    require_tag = args.require_tag or (not args.dry_run and not args.allow_untagged)
    check_release_tag(args.version, require_tag=require_tag)

    planned_publish = publish_plan(plan)
    start_at = args.start_at or (planned_publish[0] if planned_publish else "")
    steps = selected_steps(start_at, planned_publish)

    print(f"Workspace root: {ROOT}")
    print(f"Release version: {args.version}")
    print("Publish sequence:")
    if steps:
        for package in steps:
            version = plan["crates"][package]["version"]
            change = plan["crates"][package]["change"]
            print(f"  - {package} {version} ({change})")
    else:
        print("  - no crates selected for publishing")
    print()

    if not args.yes:
        answer = input("Type the release version to start publishing: ").strip()
        if answer != args.version:
            print("Version confirmation did not match; aborting.", file=sys.stderr)
            return 1

    no_verify_result = confirm_no_verify(args)
    if no_verify_result != 0:
        return no_verify_result

    run_preflight(args, steps)

    publish_sequence(args, steps, plan, prior=planned_publish[:len(planned_publish) - len(steps)])

    print()
    if args.dry_run:
        print("Release publish dry-run completed.")
    else:
        print("Release publish sequence completed.")
    print(f"Recommended follow-up: cargo info base64-ng@{args.version}")
    published_companions = [package for package in steps if package != "base64-ng"]
    if published_companions:
        print("Verify published companion crates:")
        for package in published_companions:
            version = plan["crates"][package]["version"]
            print(f"  cargo info {package}@{version}")

    npm = plan["npm"]
    if npm["publish"]:
        print(
            f"Publish {npm['name']}@{npm['version']} separately from the same "
            "signed Rust release tag. Choose one:"
        )
        print("From your desktop (without npm CI provenance):")
        print("  scripts/release_wasm_loader.sh publish-desktop")
        print("From CI configured for npm provenance:")
        print("  scripts/release_wasm_loader.sh publish")
    else:
        print(
            f"{npm['name']} is unchanged at {npm['version']}; do not republish "
            f"it for {args.version}."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
