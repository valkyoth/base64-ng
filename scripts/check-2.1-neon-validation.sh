#!/usr/bin/env sh
set -eu

mode="${1:-}"
case "$mode" in ''|--qemu) ;; *) echo "usage: $0 [--qemu]" >&2; exit 1 ;; esac
python3 scripts/test-neon-validation-codegen.py
python3 scripts/test-2.0-skeleton.py
host="$(rustc -vV | sed -n 's/^host: //p')"
active="$(sed -n 's/^channel = "\([^"]*\)"/\1/p' rust-toolchain.toml)"
execute=0
case "$host" in
    aarch64-*) target="$host"; execute=1 ;;
    *) target=aarch64-unknown-linux-musl
       export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld ;;
esac
if [ "$mode" = --qemu ]; then
    target=aarch64-unknown-linux-musl
    command -v qemu-aarch64 >/dev/null
    export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_RUNNER='qemu-aarch64 -cpu max,sve=off'
    export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld
    execute=1
    echo "NEON validation: QEMU functional evidence only, not native hardware"
fi

# Compile through code generation: cargo check alone misses unsupported assembly.
soft=aarch64-unknown-none-softfloat
if ! rustup target list --installed --toolchain "$active" | grep -Fxq "$soft"; then
    rustup target add --toolchain "$active" "$soft"
fi
cargo +"$active" build --locked --target "$soft" --no-default-features --features simd --lib

for compiler in "$active" 1.90.0; do
    if ! rustup run "$compiler" rustc --version >/dev/null 2>&1; then
        rustup toolchain install "$compiler" --profile minimal --component clippy
    fi
    rustup component add --toolchain "$compiler" clippy
    if ! rustup target list --installed --toolchain "$compiler" | grep -F -x -q "$target"; then
        rustup target add --toolchain "$compiler" "$target"
    fi
    for features in '' simd simd,checked-backend std,simd std,simd,checked-backend; do
        cargo +"$compiler" clippy --locked --target "$target" --no-default-features \
            --features "$features" --lib --tests -- -D warnings
        case "$features" in
            simd|simd,checked-backend)
                if [ "$execute" -eq 1 ]; then
                    cargo +"$compiler" test --locked --release --target "$target" \
                        --no-default-features --features "$features" --lib \
                        simd::tests::neon_encode_block_matches_scalar_when_available -- --exact
                fi ;;
            std,*)
                if [ "$execute" -eq 1 ]; then
                    BASE64_NG_REQUIRE_NEON_VALIDATION=1 \
                    cargo +"$compiler" test --locked --release --target "$target" \
                        --no-default-features --features "$features" --lib neon_candidate -- --test-threads=1
                    cargo +"$compiler" test --locked --release --target "$target" \
                        --no-default-features --features "$features" --lib simd::neon::ordinary::tests -- --test-threads=1
                    cargo +"$compiler" test --locked --release --target "$target" \
                        --no-default-features --features "$features" --lib simd::neon_direct_tests -- --test-threads=1
                    cargo +"$compiler" test --locked --release --target "$target" \
                        --no-default-features --features "$features" --lib ordinary_decode::vector -- --test-threads=1
                    cargo +"$compiler" test --locked --release --target "$target" \
                        --no-default-features --features "$features" --test decode_validation
                    cargo +"$compiler" test --locked --release --target "$target" \
                        --no-default-features --features "$features" --lib backend_health -- --test-threads=1
                    cargo +"$compiler" test --locked --release --target "$target" \
                        --no-default-features --features "$features" --lib ordinary_encode -- --test-threads=1
                fi ;;
        esac
    done
done
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT INT TERM
for features in std,simd std,simd,checked-backend all; do
    directory="$tmp/$(printf '%s' "$features" | tr , -)"
    case "$features" in
        all) set -- --all-features ;;
        *) set -- --no-default-features --features "$features" ;;
    esac
    CARGO_TARGET_DIR="$directory" cargo rustc --locked --release --target "$target" \
        "$@" --lib -- --emit="llvm-ir=$directory/base64_ng-validation.ll,asm=$directory/base64_ng-validation.s"
    python3 scripts/check-neon-validation-codegen.py "$directory" production
    python3 scripts/check-neon-validation-codegen.py "$directory" assembly
done
sh scripts/validate-unsafe-boundary.sh
sh scripts/validate-panic-policy.sh
if [ "$execute" -eq 0 ]; then
    echo "NEON validation: cross-build/codegen passed; execution not run (use --qemu or native ARM)"
else
    echo "NEON validation: execution, feature/MSRV and codegen checks passed ($host; mode=${mode:-native})"
fi
