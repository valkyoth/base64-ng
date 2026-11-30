# base64-ng 2.1.2

This synchronized maintenance patch updates the release compiler to Rust 1.100.1
and the sanitization companion's exact dependency to 2.2.1. The minimum
supported Rust version remains 1.90. All 13 Rust crates and the npm loader
(including its rebuilt scalar and SIMD modules) share version 2.1.2.
There are no codec algorithm changes.

CI updates `taiki-e/install-action` to v2.90.11, `cargo-deny` to 0.22.2 and
the hash-verified PyYAML wheels to 6.0.4. The fuzz build updates `cc` to
1.12.0 and `find-msvc-tools` to 0.1.16.

The benchmark and protocol reference crate `base64` stays at 0.23.0 rather than 0.23.1
for comparability. The API snapshot nightly and Kani 0.67.0 evidence baseline
are unchanged. Earlier timing and assembly evidence is not evidence for the new
compiler's binaries.
