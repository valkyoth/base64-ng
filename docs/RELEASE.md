# Release Checklist

This checklist is for maintainers preparing a `base64-ng` release.

For 2.1.0 follow the [standard closeout](RELEASE_STANDARD.md): freeze one source
commit, attach its review outside Git history, verify CI/packages and retained
campaigns, and make one maintainer closeout decision. The report-only commit and
per-integration approval chain are not required in standard mode.

The detailed campaign procedure below is the optional high-assurance route.
It remains available, but is not the default release process. The
[freeze record](RELEASE_FREEZE_2.1.md) retains original campaign identities and
limitations; changing process does not relabel old binaries as new executions.

For 2.0.0, [`2.0_RELEASE_FREEZE.md`](2.0_RELEASE_FREEZE.md) records the exact
candidate boundary. The synchronized publish plan does not authorize release
without Commit 55, final pentest acceptance, green required CI, and the signed
tag.

The 2.1.4 maintenance release uses `synced-family` for all 13 crates and
the npm loader. Patch releases can instead use the `selective-patch` plan
(as in 2.1.1). Under that policy the core release version and only companions with
package changes are published; unchanged companions retain their prior patch
version because their compatible Cargo requirements already admit the new core
patch. The npm WASM loader is versioned and published only when its package or
generated artifacts change. Its independent version and publication decision
are recorded under `[npm]` in `release-crates.toml`.

## Preflight

- Confirm `Cargo.toml` has the intended version.
- Confirm each crate's `repository` is `https://github.com/valkyoth/base64-ng`. Omit `homepage` unless it points to a different site.
- Confirm `CHANGELOG.md` has a section for that version.
- Confirm `license = "MIT OR Apache-2.0"` remains unchanged.
- Confirm `LICENSE-MIT` and `LICENSE-APACHE` are present at the repository root.
- Confirm no unwanted dependencies were added.
- Confirm every package selected in `release-crates.toml` has a frozen
  `api-snapshots/vX.Y.Z/` record.
- Confirm the wasm loader provenance binds its npm version, artifact digests,
  and exact Git source commit.

## Optional High-Assurance Gate

During development, run:

```sh
scripts/stable_release_gate.sh check
```

After the source and pentest fixes stop moving, run strict candidate evidence:

```sh
scripts/stable_release_gate.sh candidate
```

Commit 55 then runs `release` as described in the publish section. Both strict
modes refuse pre-release versions and unavailable required evidence tools.
Candidate or release mode may reuse an accepted expensive campaign only when
`BASE64_NG_REUSE_EVIDENCE_FROM` names a clean ancestor and the metadata-only
equivalence gate accepts every intervening path and protected-tree hash.

The release gate covers:

- stable-version enforcement when run in `release` mode
- formatting
- metadata
- documentation version consistency checks
- public API audit status checks
- packaged release script presence, executable-bit, and shebang validation
- dependency graph
- packaged dependency admission policy
- reserved feature placeholder checks with inert-feature and per-feature
  dependency graph validation
- fail-closed wasm wipe policy check and explicit
  `allow-wasm32-best-effort-wipe` opt-in build check
- fuzz-only dependency checks when `fuzz/` is present
- clippy
- feature-mode tests
- Miri no-default-features tests and exact-source manifests; unavailable Miri
  is a hard failure in `candidate` and `release`
- all-features and no-default-features doctests
- all-features and no-default-features docs
- packaged async admission policy while the `tokio` feature remains inert
- installed cross-target `no_std` checks
- no-alloc portability smoke crate checks for installed Linux, FreeBSD, wasm32,
  ARM, and Cortex-M targets
- CI target-matrix no-alloc smoke checks for each installed `no_std` target
- SIMD feature-bundle compile checks for AVX2, AVX-512 VBMI,
  SSSE3/SSE4.1, NEON, and wasm `simd128` when the corresponding Rust targets
  are installed
- cargo-deny policy
- RustSec audit
- license inventory
- dudect-style timing harness compile and dependency checks
- fixed-work timing/source-boundary policy checks
- constant-time assembly evidence generation
- SBOM generation
- reproducible package/build check

## Local Toolchain Setup

Install the cross targets used by `scripts/check_targets.sh` and CI:

```sh
rustup target add aarch64-unknown-linux-gnu x86_64-unknown-freebsd wasm32-unknown-unknown thumbv7em-none-eabihf s390x-unknown-linux-gnu powerpc64-unknown-linux-gnu riscv64gc-unknown-linux-gnu
```

On openSUSE, the big-endian and RISC-V QEMU evidence scripts use user-mode
QEMU plus SUSE-style cross compiler names:

```sh
sudo zypper install qemu-linux-user
sudo zypper install cross-s390x-gcc16 cross-s390x-binutils cross-s390x-glibc-devel cross-s390x-linux-glibc-devel
sudo zypper install cross-ppc64-gcc16 cross-ppc64-binutils cross-ppc64-glibc-devel cross-ppc64-linux-glibc-devel
sudo zypper install cross-riscv64-gcc16 cross-riscv64-binutils cross-riscv64-glibc-devel cross-riscv64-linux-glibc-devel
```

Commit 31 and the stable release gate require both big-endian targets:

```sh
scripts/check_big_endian_qemu.sh --all
```

The script accepts SUSE and Debian/Ubuntu cross-toolchain layouts and
preflights target start files and libc objects. On Debian/Ubuntu install
`qemu-user`, `gcc-s390x-linux-gnu`, `libc6-dev-s390x-cross`,
`gcc-powerpc64-linux-gnu`, and `libc6-dev-ppc64-cross`. Per-target diagnostic
modes do not count as complete release evidence. QEMU proves functional
correctness and scalar fallback only; it is not real-hardware performance,
timing, cleanup, or side-channel evidence.

Native operators can produce a structurally checked community report with
`scripts/check_big_endian_hardware.sh` and the schema under
`hardware-evidence/big-endian/`. A report does not admit acceleration without
the separate backend review.

`scripts/check_riscv_qemu.sh` requires the `riscv64gc` path and the `lp64d`
glibc sysroot used by the SUSE cross packages. It runs complete scalar suites
and the isolated Commit 32 RVV candidate at VLEN 128 and 256.
`scripts/generate_rvv_asm_evidence.sh` checks candidate instruction and cleanup
shape. This is not native RVV performance, ABI/signal preservation, timing,
microarchitectural, register-retention, or side-channel evidence. Native
operators use `scripts/check_riscv_hardware.sh` and the checked schema under
`hardware-evidence/riscv/`. Production RVV dispatch is limited to the accepted
Linux/SpacemiT X60 identity; QEMU, other RISC-V CPUs, non-Linux, and safe
`no_std` builds stay scalar.

`scripts/check_sve_qemu.sh` builds a static AArch64 Linux test binary with the
bundled `rust-lld`, runs the complete portable fallback suites, and exercises
the isolated Commit 33 SVE candidate at vector lengths 128, 256, and 512.
`scripts/generate_sve_asm_evidence.sh` checks the exact leaf symbols,
structured loads/stores, predicate mapping, register cleanup, and absence of
nested calls or stack use. Cross-host runs require AArch64 binutils
(`binutils-aarch64-linux-gnu` on Debian/Ubuntu or
`cross-aarch64-binutils` on openSUSE). This is emulation and codegen evidence
only. Native operators use `scripts/check_sve_hardware.sh` and the checked schema under
`hardware-evidence/sve/`; public AArch64 dispatch remains admitted NEON or
scalar until evidence from two real SVE systems with different vector lengths
and external review are accepted.

The no-alloc portability smoke crate checks the same installed target list with:

```sh
scripts/check_no_alloc_smoke.sh
```

Install release and deep-check tools:

CI and local release scripts use `scripts/ci_install_rust.sh`; that script uses
`rust-toolchain.toml` as the single source of truth for the active release
toolchain and fails if the selected `rustc` does not exactly match that pin.
MSRV remains Rust `1.90.0` and is checked separately in the compatibility
matrix.

```sh
cargo install --locked cargo-audit --version 0.23.0
cargo install --locked cargo-deny --version 0.22.3
cargo install --locked cargo-license --version 0.7.0
cargo install --locked cargo-sbom --version 0.10.0
cargo install --locked cargo-nextest --version 0.9.154
rustup toolchain install nightly-2026-07-13 --profile minimal
cargo install --locked cargo-public-api --version 0.53.0
cargo install --locked cargo-fuzz --version 0.13.2
cargo install --locked kani-verifier --version 0.69.0
```

Verify installation:

```sh
cargo audit --version
cargo deny --version
cargo license --version
cargo sbom --version
cargo nextest --version
cargo fuzz --version
cargo kani --version
```

The release gate detects these as Cargo subcommands, for example `cargo
nextest --version`, not by looking for standalone binaries named
`cargo-nextest`, `cargo-fuzz`, or `cargo-kani` on `PATH`.

Optional local timing evidence for the constant-time-oriented decoder can be
collected with:

```sh
BASE64_NG_RUN_DUDECT=1 scripts/check_dudect.sh
```

The timing manifest distinguishes thresholded equal-work classes from
informational public-length scaling. It binds a run to the source commit,
lockfile, compiler, target, CPU, release feature set, flags, and output
checksum. Run it on idle native hardware for each target included in a timing
claim.

Generate target-specific release/LTO code-generation evidence with:

```sh
BASE64_NG_CT_ASM_TARGET=aarch64-unknown-linux-gnu \
  scripts/generate_ct_asm_evidence.sh
```

Cross-compiled assembly does not substitute for native timing evidence. The
full claim boundary and reviewer procedure are in
[`2.0_TIMING_AND_CODEGEN.md`](2.0_TIMING_AND_CODEGEN.md).

## Miri Setup

Miri is a nightly Rust component. Install it with:

```sh
rustup toolchain install nightly --component miri
rustup component add rust-src --toolchain nightly
cargo +nightly miri setup
```

Kani may need a one-time setup after `cargo install --locked kani-verifier`:

```sh
cargo kani setup
```

Kani bundles its own Rust compiler and is intentionally documented as a
separate verifier pairing. Use Rust `1.90.0` to launch Kani. The historical 2.0
evidence used `cargo-kani 0.67.0`; `scripts/check_kani.sh` runs the
no-default-features harness set through that toolchain when it is available.
The exact 2.0 release-host advanced set runs with:

```sh
BASE64_NG_KANI_ALL_ADVANCED=1 scripts/check_kani_advanced.sh
```

Both runners enforce bounded resources and retain evidence under
`target/release-evidence/kani/`.
If a future Kani/compiler pairing is incompatible with this crate's
`rust-version`, the script records an explicit skip rather than treating it as
proof.
The Kani compatibility and verifier policy is documented in
[`KANI.md`](KANI.md).

The standard local gate runs isolated dudect, fuzz, and performance harness
compile/dependency checks without running timing campaigns, fuzz campaigns, or
benchmarks. The local release gate also runs:

```sh
scripts/check_miri.sh
scripts/check-2.0-in-place-sanitizers.sh
```

If nightly Miri is not installed, the gate prints an explicit skip message.
`scripts/check_miri.sh` covers the no-default-features scalar surface and the
all-features alloc/stream surface. The large deterministic sweep tests remain
part of the normal stable test suite, but are ignored under Miri because Miri
interprets code and those sweeps are not practical there.
The sanitizer command requires nightly `rust-src` and records the in-place
AddressSanitizer result under `target/release-evidence/`.

## Evidence

Release evidence is generated under:

```text
target/release-evidence/
```

Expected artifacts:

- `base64-ng.spdx.json`
- `base64-ng.cyclonedx.json`

Release/check scripts, toolchain pins, cargo-deny policy and evidence stay on
GitHub, outside the lean crate archive. Inspect the signed source tag for the
complete engineering gate; the crate includes runtime source, tests, examples,
user-facing metadata and licenses.

Fuzz-only dependencies are included in the standard local gate and can also be
checked directly with:

```sh
scripts/check_fuzz.sh
```

The `fuzz/` package is not part of the published crate. Corpus admission rules
are documented in `docs/FUZZING.md` and checked by
`scripts/check_fuzz_corpus.sh`.

Run the streaming fuzz smoke when changing stream state machines:

```sh
cargo +nightly fuzz run stream_chunks -- -runs=1000
```

Run every bounded campaign with:

```sh
BASE64_NG_RUN_FUZZ_SMOKE=1 scripts/check_fuzz.sh
```

Before the final 2.0 release seal, run the release-duration campaign and retain
its generated evidence:

```sh
BASE64_NG_RUN_FUZZ_RELEASE=1 \
BASE64_NG_FUZZ_SECONDS_PER_TARGET=3600 \
scripts/check_fuzz.sh
```

Review generated local corpus files before committing. Commit only small,
non-sensitive inputs that preserve a regression, protocol boundary, or edge
case not already represented by deterministic tests.

Compile-check SIMD target-feature bundles with:

```sh
scripts/check_simd_feature_bundles.sh
```

Capture local backend evidence with:

```sh
scripts/check_backend_evidence.sh
```

The script writes a backend evidence manifest under
`target/release-evidence/backend/` with toolchain metadata, command status, and
checksums for the captured runtime backend report and inactive SIMD prototype
equivalence output.

## Pentest Evidence

Root `PENTEST.md` is temporary scratch input. Do not commit it.

For the 2.0 final candidate:

1. Finish every pre-seal source, documentation, and checkpoint-record change.
2. Run `scripts/stable_release_gate.sh check`, push, and require green CI.
3. Run the requested recent-range pentests and a preliminary full-range review
   against the exact pre-seal source. Fix every finding before moving forward.
4. From a clean checkout of that accepted commit, run
   `scripts/stable_release_gate.sh candidate`. Candidate mode fails closed on
   missing Miri, sanitizer, release-duration fuzz, dudect, normal and advanced
   Kani, native-backend, assembly, SBOM, and reproducibility evidence. It writes
   `target/release-evidence/FINAL-MANIFEST.txt` bound to clean `HEAD`. The
   build gate deliberately leaves it unsigned and rejects an exported
   `BASE64_NG_EVIDENCE_SIGNING_KEY`.
5. Complete the checkpoint table and immutable workflow/evidence references,
   then request final acceptance review of that exact pre-seal commit. The
   pentester decides whether this is a full-range rerun or a focused delta over
   the already accepted full review. Do not change those records in Commit 55.
6. Fix every final-review finding, repeat steps 2-5 as needed, delete temporary
   root `PENTEST.md`, and make Commit 55 add only the normalized
   permanent report at `security/pentest/v2.0.0.md`.
7. Push Commit 55, require green CI and CodeQL, then run release mode from a
   clean checkout. A new exact campaign uses
   `scripts/stable_release_gate.sh release`. When all intervening commits are
   reviewed release-process metadata and protected repository contents are
   unchanged, set `BASE64_NG_REUSE_EVIDENCE_FROM=<campaign-commit>`. The reuse
   path preserves original campaign provenance and regenerates package, SBOM,
   and reproducibility evidence for the tag candidate. Both paths validate the
   report-only final commit and run
   `scripts/validate-2.0-checkpoint-record.py --final`, which rejects any
   remaining `Pending` cell, non-`PASS` pentest disposition, or missing exact
   Commit 1-54 hash. The self-referential Commit 55 row uses the frozen
   `Report-only release commit (HEAD)` marker and is resolved by the separate
   report-only-commit check. Reuse never permits scripts, workflows, signer
   policy, or the reuse allowlist to change; those changes require a new exact
   campaign.

Before candidate mode, capture the two required native NEON bundles from the
same clean frozen source commit:

```sh
# Apple Silicon macOS
scripts/capture-2.0-neon-admission.sh \
  performance-baselines/dispatch-2.0-neon-apple-silicon

# Server-class AArch64 Linux
scripts/capture-2.0-neon-admission.sh \
  performance-baselines/dispatch-2.0-neon-aarch64-linux
```

Commit both complete directories before candidate mode. The strict hardware
gate independently validates their schema, checksums, source ancestry,
runtime-source identity, host class, metadata allowlist, statistical policy,
and common source commit. Publishable bundles exclude hostnames, UUIDs, home
paths, and unrelated system-wide `sysctl` state. The retained AMD AVX-512
campaign supports exact-host wording; a second AVX-512 microarchitecture is a
2.0.1 corroboration target, not a 2.0.0 claim.

Ordinary executions of `scripts/checks.sh` validate retained NEON captures as
historical evidence and do not require them to match every development commit.
This keeps per-commit CI focused on current code correctness. Candidate and
release modes set `BASE64_NG_REQUIRE_COMMIT53_NATIVE=1`; only those explicit
gates require the captures to match the release runtime source exactly.

The persistent evidence manager also includes `riscv_hardware` as a separate
native admission job. It must run on non-virtualized RVV 1.0 Linux hardware
and emits an independently validated bundle containing direct correctness,
malformed-input, signal-state, thread context-switch, FFI boundary, register
cleanup, assembly, and paired performance evidence. This is not a nineteenth
fuzz target and is never included in the fuzz aggregate.

Before candidate mode, point the strict gate at the downloaded exact-campaign
bundle. The gate independently validates it and archives a checked copy into
the final evidence tree:

```sh
BASE64_NG_RVV_ADMISSION_BUNDLE=/path/to/riscv_hardware \
  scripts/stable_release_gate.sh candidate
```

For the frozen 2.0 pre-seal release-tooling correction after campaign commit
`1a6802d5748cb419d6c93bad84522751b7c9a0ab`, bind both the distributed fuzz
collection and native RVV bundle to that source explicitly:

```sh
BASE64_NG_CAMPAIGN_SOURCE_COMMIT=1a6802d5748cb419d6c93bad84522751b7c9a0ab \
BASE64_NG_FUZZ_SHARD_DIR=/path/to/shards \
BASE64_NG_RVV_ADMISSION_BUNDLE=/path/to/riscv_hardware \
  scripts/stable_release_gate.sh candidate
```

The gate first proves that only the frozen release-tooling correction changed.
It rejects runtime, crate, test, fuzz, dependency, toolchain, corpus, protocol,
or portability drift and preserves the original campaign source in retained
artifact manifests.

QEMU and generated RVV assembly cannot satisfy this requirement. The finalizer
requires the archived bundle, revalidates its complete checksum inventory, and
binds its `source_commit` to the accepted campaign commit rather than merely
trusting the Commit 53 summary label. For a later report-only Commit 55, the
metadata-equivalence verifier first proves the release commit is a permitted
linear descendant and checks every retained RVV artifact against the signed
campaign manifest; release mode then deliberately expects the campaign commit.

The permanent pentest report commit must only change the report file. The
report must contain `Status: PASS`, `Reviewed-Commit:`, `Tester:`, `Scope:`,
and `Date:` metadata. CodeQL or GitHub security findings that affect the
release decision belong in the same permanent report.

## Publish

The strict pre-seal evidence command is:

```sh
scripts/stable_release_gate.sh candidate
```

After the report-only Commit 55 exists, run the exact-tag-candidate gate or
the fail-closed metadata-equivalent form:

```sh
scripts/stable_release_gate.sh release

BASE64_NG_REUSE_EVIDENCE_FROM=<campaign-commit> \
  scripts/stable_release_gate.sh release
```

When the retained candidate itself records the frozen external fuzz/RVV
campaign, preserve both provenance links explicitly:

```sh
BASE64_NG_REUSE_EVIDENCE_FROM=<retained-candidate-commit> \
BASE64_NG_CAMPAIGN_SOURCE_COMMIT=<external-campaign-commit> \
  scripts/stable_release_gate.sh release
```

The external campaign is checked against the retained candidate before the
signed metadata-equivalence check binds that candidate to the report-only
release commit.

Both commands run without an evidence-signing private key. After the selected
gate exits successfully, run the isolated sealing step with the dedicated
evidence-only key:

```sh
BASE64_NG_EVIDENCE_SIGNING_KEY="$HOME/.ssh/base64-ng-evidence-v2" \
  scripts/seal-release-evidence.sh v2.0.0
```

The sealing script signs the completed manifest, unsets the private-key
variable, verifies the detached signature against `security/evidence-signers`,
and then runs release-readiness checks. It never falls back to the Git/tag key.

An exact strict campaign is intentionally expensive. It requires Miri, sanitizers,
one-hour-per-target release fuzz campaigns, dudect timing, all normal and
advanced Kani harnesses, native NEON evidence, generated assembly, SBOMs,
reproducibility, and the standard local gate. Metadata-equivalent mode reuses
only unchanged expensive campaigns, reruns ordinary checks and current package
evidence, and records both commits. `release` additionally enforces the
permanent pentest metadata, reviewed-parent, and report-only Commit 55.

After the full release gate passes, push the commit, wait for GitHub to become
green, then create and push the immutable signed release tag:

```sh
git tag -s v2.0.0 -m "base64-ng 2.0.0"
scripts/verify-release-tag.sh v2.0.0
git push origin v2.0.0
```

Publish only from the tagged commit:

```sh
scripts/release_crates.py --check
scripts/release_crates.py --dry-run
scripts/release_crates.py
```

`scripts/release_crates.py` reads `release-crates.toml`, validates workspace
crate versions and dependency order, refuses real publishing unless `HEAD`
matches a verified signed `v<version>` tag, runs the standard local gate and
`cargo publish --dry-run` for each selected crate, publishes `base64-ng` first,
waits for crates.io visibility, and then publishes all selected dependent
companions in the order recorded by `release-crates.toml`: IMAP, MIME,
multibase, password-record, OpenPGP, PEM, sanitization, derive, Serde, bytes,
subtle, and Tokio.

There is no Enter prompt between packages. Before each upload, the helper
hashes a fresh, locked crate archive. It requires the crates.io sparse index to
confirm the same SHA-256 for each exact, non-yanked version (including the last).
Index reads are limited to 8 MiB per response and 256 KiB per record. It spaces
updates at least two minutes apart within a run. It honors registry retry times
for explicit upload rate limits. Each index confirmation and each upload retry
sequence has a ten-minute monotonic retry budget, shared with nested index
requests. A requested delay that leaves no time for another attempt stops the
sequence; it is never shortened to retry early. This bounds scheduled waits,
not the duration of a running Cargo process or an in-flight network operation.
On a timeout or ambiguous upload failure,
verify the version and checksum on crates.io before using `--start-at` with
the first unpublished crate. On resume, the helper also rebuilds and checks
every skipped archive before attempting another upload. A dry run performs
no uploads or registry waits.

The publish helper intentionally does not rerun Kani by default. Kani belongs
to the pre-tag stable release gate so a verifier failure does not happen after
an immutable GitHub tag has already been created. If a release manager wants to
rerun the expensive gate immediately before publishing, use:

```sh
scripts/release_crates.py --full-gate
```

This post-tag rerun uses `scripts/stable_release_gate.sh candidate`: it repeats
strict evidence but intentionally does not require that the release tag be
absent. The same evidence-reuse environment variable may be used when the
signed tag still satisfies the metadata-only equivalence policy. Pentest
readiness was already enforced by `release` before tagging.

For manual fallback, first print the exact selected package sequence:

```sh
scripts/release_crates.py --dry-run
```

Run only the printed `cargo publish` commands, in order. Wait for crates.io to
serve each package before publishing a selected dependent. Never infer the
selection from matching version numbers or publish unchanged companions.

Always check the supported JavaScript package from the signed tag. Run its
dry-run and publication modes only when `[npm].publish = true` in
`release-crates.toml`:

```sh
scripts/release_wasm_loader.sh check
scripts/release_wasm_loader.sh dry-run
scripts/release_wasm_loader.sh publish
```

The script's `publish` mode uses `npm publish --provenance` and requires a
supported CI provenance provider; it is not the desktop publication command.
For the maintainer's manual desktop workflow, use this from the repository root:

```sh
scripts/release_wasm_loader.sh publish-desktop
```

Both publication modes check the clean source and authorized signed tag before
building and again immediately before publication. They publish the exact
tarball extracted and tested by the gate, from a fresh private directory, with
its checksum rechecked and lifecycle scripts disabled. They never rebuild after
verification. Raw directory `npm publish` is deliberately rejected by the
`prepublishOnly` hook; do not bypass it with `--ignore-scripts`.
The gate's `BASE64_NG_WASM_INSTALL_DIR` override must resolve strictly beneath
the repository's `target/`; symlink escapes and symlinked output paths are
rejected before cleanup. The repository's `target/` itself must not be a symlink.
The same preflight rejects symlink components and cached descendants in the
WASM evidence, path-independent rebuild, absolute npm cache, and package-owned
artifact/build output trees. Inherited Cargo intermediate-directory overrides
are cleared. This protects against stale redirected caches, not concurrent
filesystem changes by another process running as the publishing user.
Preflight also rejects special files and hard-linked outputs. Cargo's normal
artifact aliases are permitted only when every inode link is accounted for
inside the same designated Cargo cache; links outside that cache are rejected.

The desktop path retains artifact hashes and `PROVENANCE.json` but does not
claim npm CI provenance. Development builds may use a dirty checkout; their
HEAD record alone is not release provenance. Only the clean, tagged release
wrapper establishes that binding. Do not run concurrent checkout edits during
release preparation or expose the publishing account to untrusted processes.
Do not fake CI environment variables to obtain an
attestation. Never store an npm token in the repository. Both the scripted npm
and crates.io publishers verify the containing signed Rust release tag against
the exact SSH principal and public key in `security/release-signers`; a
signature that is merely valid under a maintainer's ambient keyring is
insufficient.

This order is required because companion crates depend on the same released
`base64-ng` version from crates.io while using a local path only during
repository development.

The publish sequence is intentionally kept out of
`scripts/stable_release_gate.sh`, because publishing updates the crates.io index
and requires release credentials. If publishing fails because of a crates.io or
credential issue after the tag exists, keep the tag and rerun the publish
helper. If publishing fails because the tagged source is wrong, do not move the
tag; cut a new patch release.

## Gate Modes

- `check` is the development gate. It may skip unavailable optional executors,
  but prints every skip and never treats generated dirty-tree artifacts as
  release evidence.
- `candidate` is the strict pre-seal evidence gate. Required tools, full
  campaigns, clean-source provenance, native backend evidence, and the final
  evidence index are mandatory.
- `release` enforces candidate requirements and additionally validates the
  final report-only commit. Expensive campaigns may be retained only through
  the explicit metadata-equivalence gate; no required outcome may be skipped.
