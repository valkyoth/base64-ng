# base64-ng 2.1.3

This maintenance release fixes a RISC-V vector encoding error. The encoder
now preserves masked-off lanes during alphabet mapping instead of relying
on the implementation to leave them unchanged. Thanks to @carlosqwqqwq
for [PR #50](https://github.com/valkyoth/base64-ng/pull/50).

The QEMU regression check forces mask-agnostic lanes to ones and compares
the candidate with scalar encoding at VLEN 128, 256, 512 and 1024. This is
functional coverage, not new hardware admission. AArch64 builds without
NEON use scalar fallback. A successful backend self-test no longer
overwrites a concurrent quarantine. The SIMD WASM artifact is rebuilt.

The PEM and OpenPGP parsers wipe retired allocations during buffer growth.
Their `secrets` features use the pinned `sanitization` 2.2.1 dependency.
Secret Serde encoding uses wiping storage, and successful secret in-place
decode clears the input suffix beyond the decoded output, leaving bytes
outside the input untouched. Routine allocation limits no longer invalidate
healthy provider state. OpenPGP CRC-24 uses a masked polynomial update;
this is not a constant-time guarantee.

All 13 Rust crates and the npm WASM loader share version 2.1.3. Rust remains
at 1.100.1 with MSRV 1.90.0. The dependency refresh includes Tokio 1.55.0,
Serde 1.0.230 and serde_json 1.0.157. The core stays dependency-free.

CI updates install-action to v2.91.5, cargo-nextest to 0.9.154, cargo-deny
to 0.22.3, cargo-public-api to 0.53.0 and PyYAML to 6.0.5. The benchmark
and protocol reference stays at base64 0.23.0 for comparability. The API
snapshot nightly and Kani 0.67.0 evidence baseline remain pinned.
Scheduled advisory checks cover all nine maintained Cargo lockfiles
and use the tools' default advisory databases instead of shared temporary paths.
