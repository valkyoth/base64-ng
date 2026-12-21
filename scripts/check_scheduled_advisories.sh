#!/usr/bin/env sh
set -eu

deny_advisories() {
    manifest="$1"
    config="$2"

    if cargo deny --help 2>/dev/null | grep -q -- '--config'; then
        cargo deny --manifest-path "$manifest" --config "$config" check advisories
    else
        cargo deny --manifest-path "$manifest" check advisories --config "$config"
    fi
}

echo "scheduled advisories: workspace RustSec audit"
cargo audit --file Cargo.lock

echo "scheduled advisories: workspace cargo-deny advisory policy"
deny_advisories Cargo.toml deny.toml

for package in dudect fuzz perf perf/public-api semantic-corpus/runner \
    protocol-registry/runner packages/base64-ng-wasm-loader/wasm portability/windows_native; do
    echo "scheduled advisories: $package RustSec audit"
    cargo audit --file "$package/Cargo.lock"

    case "$package" in
        dudect|fuzz|perf|semantic-corpus/runner|protocol-registry/runner)
            echo "scheduled advisories: $package cargo-deny advisory policy"
            deny_advisories "$package/Cargo.toml" "$package/deny.toml"
            ;;
    esac
done

echo "scheduled advisories: ok"
