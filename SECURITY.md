# Security Policy

`base64-ng` is infrastructure code. Security reports are treated as correctness reports, even when the issue is not directly exploitable.

## Supported Versions

Only the latest released minor line of `2.x` receives security fixes.

## Reporting

Please [report a vulnerability privately through GitHub](https://github.com/valkyoth/base64-ng/security/advisories/new)
or select **Security > Report a vulnerability** in this repository.
Do not post suspected vulnerabilities or reproducers in public issues or pull requests.

Include:

- Affected version or commit.
- A minimal reproducer or input corpus using synthetic data, not real secrets.
- Target architecture and CPU features.
- Build configuration, including `no_std` and enabled features such as `simd`, `stream`, or `secrets`.

## Security Bar

Required for release:

- `cargo fmt --all --check`
- `cargo clippy --all-targets --all-features -- -D warnings`
- `cargo test --all-targets --all-features`
- `cargo test --no-default-features`
- `cargo +nightly miri test --no-default-features` when nightly Miri is installed
- `cargo deny check`
- `cargo audit`
- daily and manually dispatchable RustSec and cargo-deny advisory monitoring
- `cargo license --json`
- SBOM generation
- Reproducible build check

The local release gate skips only the large deterministic sweep tests under
Miri. Those tests still run in the normal stable test suite; Miri focuses on the
scalar and in-place safety surface that benefits most from interpreter checks.

The core crate uses scalar encoding and decoding by default. Enabling `simd`
allows automatic acceleration of eligible ordinary operations when the target,
input and backend health checks permit it. Otherwise dispatch falls back to
scalar code. Secret and `ct` operations do not use ordinary SIMD dispatch.

The crate root uses `#![deny(unsafe_code)]`. Reviewed exceptions cover cleanup
and barriers in `src/cleanup.rs`, constant-time helpers in `src/ct/`, SIMD
backends in `src/simd/`, and protected-memory and attestation contracts in
`src/v2/assurance/`. See [the unsafe-code inventory](docs/UNSAFE.md) for
the safety invariants and exact scope of these exceptions.

Security-sensitive deployments can call `runtime::backend_report()` to record
independent ordinary encode, ordinary strict-decode, and scalar
constant-time-oriented secret-decode backends, detected candidates, Wasm
artifact posture, SIMD feature status, and unsafe-boundary status.
`runtime::require_backend_policy()` can
enforce scalar-only execution, no-SIMD builds, no detected SIMD candidate, or
the combined `HighAssuranceScalarOnly` policy at process startup.

The scalar encoder avoids input-derived alphabet table indexes, and the scalar
decoder avoids obvious alphabet `match` ladders by using branch-minimized
arithmetic for ASCII classification. The `ct` module provides a separate
constant-time-oriented scalar decode path that avoids secret-indexed lookup
tables while mapping Base64 symbols. Its malformed-content errors are
intentionally opaque and non-localized so error tracking does not reveal the
first malformed byte position or the malformed-content category. Invalid
length, output-buffer capacity, final success/failure, and decoded length are
public API results. Its clear-tail variants clear caller-owned output on error
so rejected sensitive payloads do not leave partially decoded bytes in that
buffer. This reduces easy timing and retention pitfalls, but `base64-ng` does
not currently claim a formally verified cryptographic constant-time encode or
decode API.

The default strict decoders intentionally return detailed diagnostics.
`DecodeError::InvalidByte` includes the rejected byte and strict error values
may include exact input indexes. Do not log strict `DecodeError` values
verbatim for secret-bearing or secret-adjacent input; log
`DecodeError::kind()` or use the `ct` module's opaque malformed-input errors
where error-content disclosure matters.

If a deployment treats final success/failure timing or exact ciphertext length
as sensitive, the caller must continue protocol processing in a fixed-shape
way after decode failure, for example by substituting dummy output and running
the same downstream validation or comparison steps. The `ct` module narrows
the Base64 symbol-mapping timing target; it does not hide the public `Result`,
input length, padding length, or decoded length from the surrounding protocol.

The clear-tail encode and decode APIs provide best-effort cleanup for
caller-owned buffers by writing zero bytes over unused tail bytes on success and
over the whole buffer on encode/decode error. The cleanup primitive uses
volatile byte writes plus an architecture-gated inline assembly barrier where
stable Rust supports it, a hardware store-ordering fence on supported native
architectures, and a `SeqCst` compiler fence. Treat these APIs as
buffer-retention reduction, not as a complete secret-erasure guarantee against
historical stack-frame copies, compiler spills, CPU registers, cache lines,
write buffers, allocator behavior, core dumps, swap, hibernation images,
cold-boot remanence, hardware observation, or other process memory disclosure
bugs. Callers that require a platform-specific formal zeroization policy should
apply that policy to their own buffers in addition to using crate cleanup APIs.
For in-place clear-tail methods, "whole buffer on error" includes any original
plaintext or encoded input already present in the caller's buffer. Preserve a
separate audit/retry copy before calling an in-place clear-tail API if recovery
of the original input is required after a validation or sizing failure.

High-assurance deployments handling classified or long-lived key material
should pair `base64-ng` with OS and platform memory controls: locked memory
where available (`mlock`/`VirtualLock` or equivalent), disabled or encrypted
swap and hibernation, crash-dump suppression, short key lifetimes, allocator
isolation for secret buffers, and the deployment's approved zeroization
primitive at the ownership boundary.

The 2.0 `assurance` module requires both a generation-bound token and an
allocation-specific `ProtectedSecret` for assured encode/decode. Safe code
cannot mint attested evidence or substitute an ordinary mutable slice. The
included `BestEffortProvider` is bounded and quarantines failed teardown, but
does not lock pages, exclude dumps, attest hardware, or persist recovery state.
Base 2.0 ships no persistent teardown provider. See
`docs/2.0_ASSURANCE_AND_PROTECTED_MEMORY.md` before implementing the unsafe
provider or platform-attestation protocols.

Token reports carry independent backend, secret-algorithm, wipe, and
result-gate generations without claiming protected storage. Physical
protection is reported only by `ProtectedSecret::operation_report` for the
exact participating allocation. Cleanup snapshots keep wipe, protection,
accounting, lifecycle, pending teardown, and address-free allocation presence
separate. See `docs/2.0_OPERATION_REPORTING.md`.

Services that accept attacker-controlled payloads must enforce protocol-level
size caps before calling allocation helpers or constant-time-oriented decode.
The allocation helpers allocate proportionally to accepted input size, and the
`ct` decoder deliberately spends fixed work scanning all 64 alphabet entries
per input symbol. Use streaming adapters, caller-owned slices, or stack-backed
`decode_buffer::<MAX>()` APIs when a service needs bounded memory and CPU.
The sanitization companion's fixed, staged, bounded, and default-limited secret
helpers derive and enforce an encoded-input ceiling before entering that scan;
custom direct uses of `ct::CtEngine` still require a caller-owned input limit.

The Serde companion's ordinary compatibility adapters enforce a 1 MiB decoded
default, expose protocol-specific const-generic limits, and reject encoded
input beyond the derived ceiling before full validation or decoded-output
allocation. Its stack-backed ordinary adapters reject capacities above 4096
bytes at compile time. These controls do not bound allocations made by the
upstream Serde data format before it delivers the encoded value; configure
parser-level input and nesting limits separately.

The redacted buffer comparison helpers are dependency-free best-effort
equal-length scans, not audited MAC, bearer-token, password-hash, or
authentication-secret comparison primitives. High-assurance applications that
can admit dependencies should use a reviewed constant-time comparison primitive
such as `subtle` at the protocol boundary.

For projects that already admit the `zeroize` crate in their own dependency
policy, the recommended pattern is to keep `base64-ng` dependency-free and
zeroize the caller-owned buffers at the application boundary:

```rust
use base64_ng::{STANDARD, decoded_capacity};
use zeroize::Zeroize;

let input = b"aGVsbG8=";
let mut output = vec![0u8; decoded_capacity(input.len())];

let result = STANDARD.decode_slice_clear_tail(input, &mut output);
match result {
    Ok(written) => {
        // Use output[..written] here.
        output.zeroize();
    }
    Err(err) => {
        // decode_slice_clear_tail already cleared output; this is an
        // application-policy extra cleanup step.
        output.zeroize();
        return Err(err);
    }
}
# Ok::<(), base64_ng::DecodeError>(())
```

This pattern lets high-assurance applications use their approved cleanup
wrapper while the `base64-ng` crate itself remains zero-runtime-dependency.

The `SecretBuffer` owned wrapper is available with the `alloc` feature for
sensitive encoded or decoded bytes that should not be accidentally logged. It
redacts `Debug` and `Display`, requires explicit reveal methods, and clears
initialized bytes and vector spare capacity on drop with the same best-effort
cleanup helper. It cannot clean historical copies outside the wrapper or make
guarantees about allocator internals after ownership is exposed.

Streaming wrappers apply best-effort cleanup to their small internal staging
buffers. Encoders clear pending plaintext bytes when those bytes are consumed
and again when the wrapper is dropped. Decoders clear pending Base64 input when
it is consumed or when the wrapper is dropped. `DecoderReader` and
`EncoderReader` use fixed-size internal output queues instead of allocator
backed queues, clear queue slots as bytes are consumed, and clear the full
queue capacity on drop. This is retention reduction for small internal buffers,
not a formal zeroization guarantee.

Public encoded-length helpers report overflow with `Result` or `Option` rather
than panicking. Code that handles untrusted length metadata should use these
helpers before allocating or accepting framed payloads.

Runtime scalar APIs are expected to return `Result` or `Option` for malformed
input and size errors instead of unwinding. Compile-time array encoding is the
exception: it intentionally fails const evaluation when the caller supplies an
incorrect output array length. Do not use `Engine::encode_array` as a runtime
API for untrusted size decisions; use `checked_encoded_len`, `encoded_len`, or
caller-owned slice APIs instead.
`scripts/validate-panic-policy.sh` release-gates new non-test panic-like sites
and requires reviewed exceptions to remain documented in `docs/PANIC_POLICY.md`.

Bounded-memory users should prefer `checked_encoded_len`, `decoded_capacity`,
`decode_slice`, and `decode_in_place` so allocation limits are chosen by the
caller. The `alloc` helper `decode_vec` validates input before allocating the
decoded buffer.

Requirements for SIMD backend changes:

- Keep unsafe code within the reviewed boundaries enforced by
  `scripts/validate-unsafe-boundary.sh`.
- Every unsafe block has a local safety explanation.
- Scalar/SIMD differential tests.
- Fuzz targets covering strict and legacy modes.
- Miri on scalar, in-place, and SIMD dispatch APIs.
- Kani proofs for in-place bounds invariants.
- Architecture-specific CI or documented local evidence.

See `docs/SIMD.md` for the full SIMD admission policy.
See `docs/TRUST.md` and `docs/SECURITY_CONTROLS.md` for adoption-focused
trust and CWE/security-control mapping.
