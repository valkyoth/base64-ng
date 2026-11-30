#!/usr/bin/env sh
set -eu

if [ "$#" -gt 1 ]; then
    echo "usage: scripts/checks.sh [--all|--core|--development]" >&2
    exit 2
fi
suite="${1---all}"
case "$suite" in
    --all|--core|--development) ;;
    *) echo "usage: scripts/checks.sh [--all|--core|--development]" >&2; exit 2 ;;
esac

# One assurance regression intentionally aborts a confined child process.
# Keep that proof without leaving host core files or triggering crash storage.
ulimit -c 0 2>/dev/null || true

development_checks() {
    echo "checks: 2.1 baseline and validation policies"
    sh scripts/check-2.1-baseline.sh
    sh scripts/check-2.1-validation-policy.sh
    sh scripts/check-2.1-ssse3-validation.sh
    sh scripts/check-2.1-avx2-validation.sh
    echo "checks: 2.1 AVX-512 validation"
    sh scripts/check-2.1-avx512-validation.sh
    echo "checks: 2.1 public strict decode"
    sh scripts/check-2.1-public-decode.sh
    echo "checks: 2.1 public ordinary encode"
    sh scripts/check-2.1-public-encode.sh
    sh scripts/check-2.1-forwarding.sh
    sh scripts/check-2.1-decode-composition.sh
    sh scripts/check-2.1-borrowed-view.sh
    sh scripts/check-2.1-incremental-bulk.sh
    sh scripts/check-2.1-adapter-bulk.sh
    sh scripts/check-2.1-in-place-bulk.sh
    sh scripts/check-2.1-companion-features.sh
    sh scripts/check-2.1-progressive.sh
    sh scripts/check-2.1-security.sh
    sh scripts/check-2.1-neon-validation.sh
    sh scripts/check-2.1-public-api.sh
}

if [ "$suite" = --development ]; then
    development_checks
    echo "checks: development ok"
    exit 0
fi

echo "checks: CI partition coverage"
python3 scripts/test-ci-install-rust.py
python3 scripts/test-public-api-policy.py
python3 scripts/test-native-policy-measurement.py
python3 scripts/test-macos-policy-capture.py
python3 scripts/test-check-partitions.py
python3 scripts/test-cargo-test-executable.py
python3 scripts/check-companion-features.py --audit-only
python3 scripts/test-companion-features.py

echo "checks: formatting"
cargo fmt --all --check

echo "checks: release metadata"
scripts/validate-release-metadata.sh

echo "checks: generated-evidence source provenance"
scripts/test-evidence-source.sh
python3 scripts/test-evidence-equivalence.py
python3 scripts/test-campaign-source-equivalence.py
python3 scripts/test-scoped-evidence.py
python3 scripts/test-scoped-campaign.py
python3 scripts/test-scoped-finalizer.py
python3 scripts/test-scoped-index.py
python3 scripts/test-scoped-python.py
python3 scripts/test-standard-release.py

echo "checks: release evidence outcomes"
scripts/test-release-evidence-outcomes.sh

echo "checks: distributed fuzz evidence"
python3 scripts/test-fuzz-shard-evidence.py
python3 scripts/test-fuzz-evidence-manager.py

echo "checks: dudect release policy"
scripts/test-dudect-release-policy.sh

echo "checks: authorized release signer policy"
scripts/test-release-tag-policy.sh
scripts/test-release-evidence-signature.sh
scripts/test-release-evidence-artifacts.py

echo "checks: portable CT assembly symbol matching"
scripts/test-ct-asm-symbols.sh

echo "checks: crate publish plan"
scripts/release_crates.py --check
python3 scripts/test-release-crates.py
python3 scripts/test-crates-io-transport.py
python3 scripts/test-wasm-release.py
python3 scripts/test-development-release.py
python3 scripts/test-development-release-optimization.py
scripts/test-release-readiness.sh

echo "checks: MSRV policy"
scripts/validate-msrv-policy.sh

echo "checks: documentation versions"
scripts/validate-doc-versions.sh

echo "checks: 2.0 governance"
scripts/validate-2.0-governance.sh
scripts/validate-2.0-checkpoint-record.py
scripts/test-2.0-checkpoint-record.py

echo "checks: retained NEON evidence policy"
scripts/test-neon-admission-bundle.py
python3 scripts/test-neon-campaign.py

echo "checks: native RVV admission evidence policy"
scripts/test-rvv-admission-bundle.py
python3 scripts/test-rvv-admission-capture.py
env -u CARGO_ENCODED_RUSTFLAGS RUSTFLAGS='--cfg base64_ng_perf_evidence' \
    cargo test --locked --manifest-path perf/Cargo.toml rvv::tests
env -u CARGO_ENCODED_RUSTFLAGS \
    RUSTFLAGS='--cfg base64_ng_perf_evidence --cfg base64_ng_rvv_candidate' \
    cargo test --locked --manifest-path perf/Cargo.toml rvv::tests

echo "checks: Kani proof inventory"
scripts/validate-kani-proof-inventory.py

echo "checks: public API audit"
scripts/validate-api-audit.sh

echo "checks: 2.0 API migration ledger"
scripts/validate-2.0-api-ledger.sh

echo "checks: baseline and development public API snapshots"
scripts/check-api-snapshots.sh
if [ "$suite" = --all ]; then
    development_checks
fi

echo "checks: 2.0 release-candidate freeze"
scripts/check-2.0-release-freeze.sh

echo "checks: 2.0 migration examples"
scripts/check-2.0-migration-smoke.sh

echo "checks: 2.0 feature contract"
scripts/check-2.0-feature-contract.sh

echo "checks: 2.0 crate skeleton"
python3 scripts/test-2.0-skeleton.py
scripts/validate-2.0-skeleton.sh

echo "checks: 2.0 validated alphabet"
scripts/check-2.0-alphabet.sh

echo "checks: 2.0 codec specifications"
scripts/check-2.0-specifications.sh

echo "checks: 2.0 line wrapping"
scripts/check-2.0-line-wrapping.sh

echo "checks: 2.0 operation contracts"
scripts/check-2.0-contracts.sh

echo "checks: 2.0 incremental encoder"
scripts/check-2.0-incremental-encoder.sh

echo "checks: 2.0 incremental padded decoder"
scripts/check-2.0-incremental-padded-decoder.sh

echo "checks: 2.0 incremental decoder finalization"
scripts/check-2.0-incremental-decoder-finalization.sh

echo "checks: 2.0 transactional one-shot operations"
scripts/check-2.0-one-shot.sh

echo "checks: 2.0 const transforms and bounded buffers"
scripts/check-2.0-const-buffers.sh

echo "checks: 2.0 in-place transforms"
scripts/check-2.0-in-place.sh

echo "checks: 2.0 formatting, append, and chunks"
scripts/check-2.0-format-append-chunks.sh

echo "checks: 2.0 WHATWG forgiving Base64"
scripts/check-2.0-web-forgiving.sh

echo "checks: 2.0 profiles and protocol terminology"
scripts/check-2.0-profiles.sh

echo "checks: 2.0 MIME content-transfer body"
scripts/check-2.0-mime-body.sh
echo "checks: 2.0 Base64-family multibase"
scripts/check-2.0-multibase.sh
echo "checks: 2.0 RFC 7468 textual encoding"
scripts/check-2.0-pem.sh
echo "checks: 2.0 IMAP modified-Base64 payload"
scripts/check-2.0-imap.sh
echo "checks: 2.0 password-record Base64 transforms"
scripts/check-2.0-password.sh

echo "checks: 2.0 OpenPGP ASCII armor"
scripts/check-2.0-openpgp.sh

echo "checks: 2.0 secret storage and explicit exposure"
scripts/check-2.0-secret-storage.sh

echo "checks: 2.0 bounded secret decoder"
scripts/check-2.0-secret-decoder.sh

echo "checks: RFC 4648 source lock"
scripts/verify-rfcs.sh
scripts/check-rfc-source-mutations.py

echo "checks: cross-crate semantic corpus"
scripts/check-semantic-corpus.sh

echo "checks: 2.0 memory, resource, and hardware evidence contract"
BASE64_NG_ALLOW_DIRTY_EVIDENCE=1 scripts/check-2.0-memory-hardware-evidence.sh

echo "checks: protocol and interoperability registry"
scripts/check-protocol-registry.sh

echo "checks: file line budget"
scripts/validate-file-line-budget.sh

echo "checks: minimal dependency graph"
scripts/validate-dependencies.sh

echo "checks: companion crates"
scripts/check_companion_crates.sh

echo "checks: 2.0 sanitization protected fill"
scripts/check-2.0-sanitization.sh

echo "checks: 2.0 reviewed subtle equality integration"
scripts/check-2.0-subtle.sh

echo "checks: 2.0 hardened derive integration"
scripts/check-2.0-derive.sh

echo "checks: reserved feature placeholders"
scripts/check_reserved_features.sh

echo "checks: unsafe boundary"
scripts/validate-unsafe-boundary.sh

echo "checks: wasm SIMD posture"
scripts/validate-wasm-posture.sh

echo "checks: big-endian QEMU posture"
scripts/validate-big-endian-posture.sh

echo "checks: RISC-V QEMU posture"
scripts/validate-riscv-posture.sh

echo "checks: AArch64 SVE QEMU posture"
scripts/validate-sve-posture.sh

echo "checks: wasm SIMD codegen evidence"
BASE64_NG_ALLOW_DIRTY_EVIDENCE=1 scripts/generate_wasm_simd_evidence.sh

echo "checks: wasm SIMD runtime dispatch"
scripts/check_wasm_runtime_dispatch.sh

echo "checks: 2.1 wasm validation"
sh scripts/check-2.1-wasm-validation.sh

echo "checks: 2.0 wasm loader package"
scripts/check-2.0-wasm-loader.sh

echo "checks: 2.0 wasm loader Chromium dispatch"
scripts/check_wasm_loader_browser_dispatch.sh

echo "checks: 2.0 wasm loader Firefox dispatch"
scripts/check_wasm_loader_browser_firefox_dispatch.sh

echo "checks: wasm SIMD browser dispatch"
scripts/check_wasm_browser_dispatch.sh

echo "checks: wasm SIMD Firefox dispatch"
scripts/check_wasm_browser_firefox_dispatch.sh

echo "checks: SIMD admission policy"
scripts/validate-simd-admission.sh

echo "checks: SIMD encode admission draft"
scripts/validate-simd-encode-admission-draft.sh

echo "checks: SIMD non-standard surface review"
scripts/validate-simd-non-standard-surfaces.sh

echo "checks: SIMD feature bundles"
scripts/check_simd_feature_bundles.sh

echo "checks: panic policy"
scripts/validate-panic-policy.sh

echo "checks: constant-time policy"
scripts/validate-constant-time-policy.sh

echo "checks: 2.0 timing and generated-code boundaries"
scripts/validate-2.0-timing-boundaries.sh

echo "checks: 2.0 secret encoder"
scripts/check-2.0-secret-encoder.sh

echo "checks: 2.0 secret capability split"
scripts/check-2.0-secret-capabilities.sh

echo "checks: 2.0 assurance and protected memory"
scripts/check-2.0-assurance.sh

echo "checks: 2.0 per-operation reporting"
scripts/check-2.0-operation-reporting.sh

echo "checks: 2.0 backend health and quarantine"
scripts/check-2.0-backend-health.sh

echo "checks: 2.0 x86 encode hot paths"
scripts/check-2.0-x86-encode-hot-paths.sh

echo "checks: 2.0 x86 decode hot paths"
scripts/check-2.0-x86-decode-hot-paths.sh

echo "checks: 2.0 AArch64 NEON hot paths"
scripts/check-2.0-neon-hot-paths.sh

echo "checks: 2.0 final dispatch and performance matrix"
scripts/validate-2.0-dispatch-matrix.sh

echo "checks: 2.0 synchronous I/O"
scripts/check-2.0-sync-io.sh

echo "checks: 2.0 bytes integration"
scripts/check-2.0-bytes.sh

echo "checks: 2.0 Tokio AsyncRead integration"
scripts/check-2.0-tokio-readers.sh

echo "checks: 2.0 Tokio AsyncWrite integration"
scripts/check-2.0-tokio-writers.sh

echo "checks: 2.0 Serde integration"
scripts/check-2.0-serde.sh

echo "checks: dudect timing harness"
scripts/check_dudect.sh

echo "checks: fuzz harness"
scripts/check_fuzz.sh

echo "checks: 2.0 fuzz and property campaigns"
scripts/check-2.0-fuzz-campaigns.sh

echo "checks: performance harness"
scripts/check_perf.sh

echo "checks: clippy default"
cargo clippy --all-targets -- -D warnings

echo "checks: clippy all features"
cargo clippy --all-targets --all-features -- -D warnings

echo "checks: no_std library build"
cargo check --no-default-features --lib

echo "checks: no-alloc portability smoke"
scripts/check_no_alloc_smoke.sh

echo "checks: migration guide smoke"
scripts/check_migration_smoke.sh

echo "checks: tests default"
cargo test --all-targets

echo "checks: tests all features"
cargo test --all-targets --all-features

echo "checks: tests no default features"
cargo test --no-default-features --all-targets

echo "checks: doctests"
cargo test --doc --all-features

echo "checks: doctests no default features"
cargo test --doc --no-default-features

echo "checks: docs"
cargo doc --no-deps --all-features

echo "checks: docs no default features"
cargo doc --no-deps --no-default-features

echo "checks: dependency policy"
cargo deny check

echo "checks: RustSec advisories"
cargo audit

echo "checks: license inventory"
cargo license --json >/tmp/base64-ng-cargo-license.json
test -s /tmp/base64-ng-cargo-license.json

echo "checks: ok"
