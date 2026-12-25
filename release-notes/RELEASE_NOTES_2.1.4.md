# base64-ng 2.1.4

All 13 Rust crates and the npm WASM loader share version 2.1.4. Development
and release builds use Rust 1.101.0. The MSRV remains 1.90.0 and the core
crate remains dependency-free. No codec or API changes are required of users.

`CtEngine::decode_secret_staged` now returns `StagingTooSmall` before
allocating heap output if the validated input cannot fit in the staging
buffer. Malformed input still takes precedence over capacity errors.

The sanitization companion and the optional PEM and OpenPGP secret paths
now pin sanitization 2.2.2. Both scalar and SIMD WASM artifacts are rebuilt
with the new compiler and their loader checksums are updated.

The benchmark and protocol runners use base64 0.23.1. Historical comparison
results retain their original reference versions. The fuzz build uses cc
1.16.0. CI adds Rust 1.101.0 and pins install-action v2.91.8. The API
snapshot nightly remains pinned for reproducible comparisons.
