# Crate Version Matrix

This matrix tracks the `base64-ng` crate family for release review. The core
crate remains the stable user entry point; companion crates are optional
integration packages for applications that explicitly admit their dependency
sets.

## 2.1.4 Synchronized Maintenance Release

The core, all twelve companions and the npm WASM loader move from 2.1.3
to 2.1.4 together. The sanitization companion and the optional PEM and
OpenPGP secret paths pin `sanitization` 2.2.2.

## 2.1.3 Synchronized Maintenance Release

The core, all twelve companions and the npm WASM loader move from 2.1.2
to 2.1.3 together. This includes the RVV encoding correction from PR #50.

## 2.1.2 Synchronized Maintenance Release

The core, all twelve companions and the npm WASM loader move to 2.1.2 together.

## 2.1.1 Selective Patch Release

Publish the core, bytes, serde, sanitization and Tokio crates at 2.1.1.
The npm loader also moves to 2.1.1 with rebuilt WASM artifacts. All other
2.1 companions keep version 2.1.0.

## 2.0.4 Selective Patch Release

Only packages with release-relevant changes move to `2.0.4`. This maintenance
patch keeps the 2.0.0 runtime, public API, active Rust toolchain, and MSRV
unchanged while updating `sanitization` and immutable CI Action pins.

| Crate | Version | Publish In 2.0.4 | Cargo |
| --- | --- | --- | --- |
| `base64-ng` | `2.0.4` | yes | <https://crates.io/crates/base64-ng> |
| `base64-ng-sanitization` | `2.0.4` | yes | <https://crates.io/crates/base64-ng-sanitization> |
| `base64-ng-derive` | `2.0.3` | no | <https://crates.io/crates/base64-ng-derive> |
| `base64-ng-serde` | `2.0.3` | no | <https://crates.io/crates/base64-ng-serde> |
| `base64-ng-bytes` | `2.0.3` | no | <https://crates.io/crates/base64-ng-bytes> |
| `base64-ng-subtle` | `2.0.3` | no | <https://crates.io/crates/base64-ng-subtle> |
| `base64-ng-tokio` | `2.0.3` | no | <https://crates.io/crates/base64-ng-tokio> |
| `base64-ng-imap` | `2.0.3` | no | <https://crates.io/crates/base64-ng-imap> |
| `base64-ng-mime` | `2.0.3` | no | <https://crates.io/crates/base64-ng-mime> |
| `base64-ng-multibase` | `2.0.3` | no | <https://crates.io/crates/base64-ng-multibase> |
| `base64-ng-password` | `2.0.3` | no | <https://crates.io/crates/base64-ng-password> |
| `base64-ng-openpgp` | `2.0.3` | no | <https://crates.io/crates/base64-ng-openpgp> |
| `base64-ng-pem` | `2.0.3` | no | <https://crates.io/crates/base64-ng-pem> |

## 1.3.9 Release Plan

The `1.3.9` release keeps the workspace crate family synchronized while
migrating `base64-ng-sanitization` to exact-pinned `sanitization` `2.0.3`.
The companion preserves its locked generation-error API, adds an explicit 2.0
fill-error method, adds fallible integrity-checked comparison helpers, and
establishes required controls before checked fixed-size plaintext decode. Its
protected-capacity path also establishes required controls before the built-in
checked dynamic decode closure runs. Its `high-assurance` feature includes
strict random-canary and assembly-comparison controls. A protected extension
preserves distinct protection and canary-integrity errors and adds bounded
dynamic decode before allocation. Core encode/decode behavior, SIMD admission,
unsafe boundaries, and
the core zero-dependency posture remain unchanged. The RISC-V RVV proof and
backend-admission review moves to `1.3.10`.

| Crate | Version | Publish In 1.3.9 | Cargo |
| --- | --- | --- | --- |
| `base64-ng` | `1.3.9` | yes | <https://crates.io/crates/base64-ng> |
| `base64-ng-sanitization` | `1.3.9` | yes | <https://crates.io/crates/base64-ng-sanitization> |
| `base64-ng-derive` | `1.3.9` | yes | <https://crates.io/crates/base64-ng-derive> |
| `base64-ng-serde` | `1.3.9` | yes | <https://crates.io/crates/base64-ng-serde> |
| `base64-ng-bytes` | `1.3.9` | yes | <https://crates.io/crates/base64-ng-bytes> |
| `base64-ng-subtle` | `1.3.9` | yes | <https://crates.io/crates/base64-ng-subtle> |
| `base64-ng-tokio` | `1.3.9` | yes | <https://crates.io/crates/base64-ng-tokio> |

## 1.3.8 Release Plan

The `1.3.8` release keeps the workspace crate family synchronized while
shipping two low-severity hardening fixes. The Tokio companion now performs
guarded read-all vector growth and wipes every replaced allocation before
deallocation. The Chromium-family wasm evidence gate now requires a
runtime-created DOM success attribute that is proven absent from the static
HTML source. Runtime encoding now uses `Alphabet::ENCODE` as its sole output
definition, so custom encode overrides cannot create backend-dependent output;
standard-family mapper selection is compile-time rather than repeated per
scalar call. Scheduled advisory monitoring covers all maintained lockfiles.
SIMD admission scope, unsafe boundaries, and the zero-dependency core posture
remain unchanged. The stronger RISC-V RVV proof and backend-admission review
moves to `1.3.9`.

| Crate | Version | Publish In 1.3.8 | Cargo |
| --- | --- | --- | --- |
| `base64-ng` | `1.3.8` | yes | <https://crates.io/crates/base64-ng> |
| `base64-ng-sanitization` | `1.3.8` | yes | <https://crates.io/crates/base64-ng-sanitization> |
| `base64-ng-derive` | `1.3.8` | yes | <https://crates.io/crates/base64-ng-derive> |
| `base64-ng-serde` | `1.3.8` | yes | <https://crates.io/crates/base64-ng-serde> |
| `base64-ng-bytes` | `1.3.8` | yes | <https://crates.io/crates/base64-ng-bytes> |
| `base64-ng-subtle` | `1.3.8` | yes | <https://crates.io/crates/base64-ng-subtle> |
| `base64-ng-tokio` | `1.3.8` | yes | <https://crates.io/crates/base64-ng-tokio> |

## 1.3.7 Release Plan

The `1.3.7` release keeps the workspace crate family synchronized while
preparing a clean maintenance release. It moves the active release compiler to
Rust `1.97.0` while retaining Rust `1.90.0` as MSRV, updates the optional bytes
and sanitization companions, pins audited GitHub Action releases, and refreshes
package metadata, public dependency examples, migration guidance, and
publishing order. The existing RISC-V QEMU functional and scalar/fallback
evidence remains unchanged; the stronger RVV proof and backend-admission
review is scheduled for `1.3.8`. No core encode/decode logic, SIMD admission
scope, unsafe boundary, or core zero-dependency posture changes in this
release.

| Crate | Version | Publish In 1.3.7 | Cargo |
| --- | --- | --- | --- |
| `base64-ng` | `1.3.7` | yes | <https://crates.io/crates/base64-ng> |
| `base64-ng-sanitization` | `1.3.7` | yes | <https://crates.io/crates/base64-ng-sanitization> |
| `base64-ng-derive` | `1.3.7` | yes | <https://crates.io/crates/base64-ng-derive> |
| `base64-ng-serde` | `1.3.7` | yes | <https://crates.io/crates/base64-ng-serde> |
| `base64-ng-bytes` | `1.3.7` | yes | <https://crates.io/crates/base64-ng-bytes> |
| `base64-ng-subtle` | `1.3.7` | yes | <https://crates.io/crates/base64-ng-subtle> |
| `base64-ng-tokio` | `1.3.7` | yes | <https://crates.io/crates/base64-ng-tokio> |

## 1.3.6 Release Plan

The `1.3.6` release keeps the workspace crate family synchronized. The main
crate and all companion crates carry the companion README header refresh so
crate pages share the project image, core documentation links, and a
crate-specific one-line summary. The main crate also moves the top
constant-time guide example to staged decode and adds the custom
`base64_ng_require_high_assurance` cfg so deployments can fail builds that
combine a high-assurance posture assertion with `simd`. No encode/decode logic,
SIMD admission scope, or runtime dependency posture changes in this release.

| Crate | Version | Publish In 1.3.6 | Cargo |
| --- | --- | --- | --- |
| `base64-ng` | `1.3.6` | yes | <https://crates.io/crates/base64-ng> |
| `base64-ng-sanitization` | `1.3.6` | yes | <https://crates.io/crates/base64-ng-sanitization> |
| `base64-ng-derive` | `1.3.6` | yes | <https://crates.io/crates/base64-ng-derive> |
| `base64-ng-serde` | `1.3.6` | yes | <https://crates.io/crates/base64-ng-serde> |
| `base64-ng-bytes` | `1.3.6` | yes | <https://crates.io/crates/base64-ng-bytes> |
| `base64-ng-subtle` | `1.3.6` | yes | <https://crates.io/crates/base64-ng-subtle> |
| `base64-ng-tokio` | `1.3.6` | yes | <https://crates.io/crates/base64-ng-tokio> |

## 1.3.5 Release Plan

The `1.3.5` release keeps the workspace crate family synchronized. The main
crate carries the RISC-V QEMU scalar/fallback evidence line, required
`riscv64gc-unknown-linux-gnu` QEMU coverage, stable Rust
`riscv_ext_intrinsics` blocker checks, and explicit documentation that RISC-V
RVV acceleration is not admitted until real hardware evidence and a reviewed
stable-intrinsic or assembly-backed backend exist. Companion crates receive
synchronized package metadata so downstream users see one coherent crate-family
version.

| Crate | Version | Publish In 1.3.5 | Cargo |
| --- | --- | --- | --- |
| `base64-ng` | `1.3.5` | yes | <https://crates.io/crates/base64-ng> |
| `base64-ng-sanitization` | `1.3.5` | yes | <https://crates.io/crates/base64-ng-sanitization> |
| `base64-ng-derive` | `1.3.5` | yes | <https://crates.io/crates/base64-ng-derive> |
| `base64-ng-serde` | `1.3.5` | yes | <https://crates.io/crates/base64-ng-serde> |
| `base64-ng-bytes` | `1.3.5` | yes | <https://crates.io/crates/base64-ng-bytes> |
| `base64-ng-subtle` | `1.3.5` | yes | <https://crates.io/crates/base64-ng-subtle> |
| `base64-ng-tokio` | `1.3.5` | yes | <https://crates.io/crates/base64-ng-tokio> |

## 1.3.4 Release Plan

The `1.3.4` release keeps the workspace crate family synchronized. The main
crate carries the big-endian QEMU scalar/fallback evidence line, required
`s390x-unknown-linux-gnu` QEMU coverage, stable Rust `s390x`/PowerPC64
intrinsic blocker checks, and explicit documentation that big-endian
acceleration is not admitted until stable intrinsics or a separate
assembly-backed review exists. Companion crates receive synchronized package
metadata so downstream users see one coherent crate-family version.

| Crate | Version | Publish In 1.3.4 | Cargo |
| --- | --- | --- | --- |
| `base64-ng` | `1.3.4` | yes | <https://crates.io/crates/base64-ng> |
| `base64-ng-sanitization` | `1.3.4` | yes | <https://crates.io/crates/base64-ng-sanitization> |
| `base64-ng-derive` | `1.3.4` | yes | <https://crates.io/crates/base64-ng-derive> |
| `base64-ng-serde` | `1.3.4` | yes | <https://crates.io/crates/base64-ng-serde> |
| `base64-ng-bytes` | `1.3.4` | yes | <https://crates.io/crates/base64-ng-bytes> |
| `base64-ng-subtle` | `1.3.4` | yes | <https://crates.io/crates/base64-ng-subtle> |
| `base64-ng-tokio` | `1.3.4` | yes | <https://crates.io/crates/base64-ng-tokio> |

## 1.3.3 Release Plan

The `1.3.3` release keeps the workspace crate family synchronized. The main
crate carries the narrow wasm `simd128` runtime-dispatch admission, Node/V8,
Wasmtime, Chromium-family browser, Firefox/SpiderMonkey, and Safari/WebKit
smoke evidence, release-gated wasm codegen evidence, wrapped-profile helper
ergonomics, wrapped/legacy decode staging, and stack-staged in-place
encode/decode admission. Companion crates receive synchronized package
metadata so downstream users see one coherent crate-family version.

| Crate | Version | Publish In 1.3.3 | Cargo |
| --- | --- | --- | --- |
| `base64-ng` | `1.3.3` | yes | <https://crates.io/crates/base64-ng> |
| `base64-ng-sanitization` | `1.3.3` | yes | <https://crates.io/crates/base64-ng-sanitization> |
| `base64-ng-derive` | `1.3.3` | yes | <https://crates.io/crates/base64-ng-derive> |
| `base64-ng-serde` | `1.3.3` | yes | <https://crates.io/crates/base64-ng-serde> |
| `base64-ng-bytes` | `1.3.3` | yes | <https://crates.io/crates/base64-ng-bytes> |
| `base64-ng-subtle` | `1.3.3` | yes | <https://crates.io/crates/base64-ng-subtle> |
| `base64-ng-tokio` | `1.3.3` | yes | <https://crates.io/crates/base64-ng-tokio> |

## 1.3.2 Release Plan

The `1.3.2` release keeps the workspace crate family synchronized. The main
crate carries the non-standard SIMD surface review, test-only evidence, and
release-governance updates. Companion crates receive synchronized package
metadata so downstream users see one coherent crate-family version.

| Crate | Version | Publish In 1.3.2 | Cargo |
| --- | --- | --- | --- |
| `base64-ng` | `1.3.2` | yes | <https://crates.io/crates/base64-ng> |
| `base64-ng-sanitization` | `1.3.2` | yes | <https://crates.io/crates/base64-ng-sanitization> |
| `base64-ng-derive` | `1.3.2` | yes | <https://crates.io/crates/base64-ng-derive> |
| `base64-ng-serde` | `1.3.2` | yes | <https://crates.io/crates/base64-ng-serde> |
| `base64-ng-bytes` | `1.3.2` | yes | <https://crates.io/crates/base64-ng-bytes> |
| `base64-ng-subtle` | `1.3.2` | yes | <https://crates.io/crates/base64-ng-subtle> |
| `base64-ng-tokio` | `1.3.2` | yes | <https://crates.io/crates/base64-ng-tokio> |

## 1.3.1 Release Plan

The `1.3.1` release kept the workspace crate family synchronized. The main
crate and `base64-ng-tokio` carried the async writer patch; the remaining
companion crates received synchronized package metadata so downstream users saw
one coherent crate-family version.

| Crate | Version | Publish In 1.3.1 | Cargo |
| --- | --- | --- | --- |
| `base64-ng` | `1.3.1` | yes | <https://crates.io/crates/base64-ng> |
| `base64-ng-sanitization` | `1.3.1` | yes | <https://crates.io/crates/base64-ng-sanitization> |
| `base64-ng-derive` | `1.3.1` | yes | <https://crates.io/crates/base64-ng-derive> |
| `base64-ng-serde` | `1.3.1` | yes | <https://crates.io/crates/base64-ng-serde> |
| `base64-ng-bytes` | `1.3.1` | yes | <https://crates.io/crates/base64-ng-bytes> |
| `base64-ng-subtle` | `1.3.1` | yes | <https://crates.io/crates/base64-ng-subtle> |
| `base64-ng-tokio` | `1.3.1` | yes | <https://crates.io/crates/base64-ng-tokio> |

## 1.3.0 Release Plan

The `1.3.0` family is published as a synchronized implementation-completion
release after the final release gate, Kani, hardware checks, GitHub CI, and
external review are clean.

| Crate | Version | Publish In 1.3.0 | Cargo |
| --- | --- | --- | --- |
| `base64-ng` | `1.3.0` | yes | <https://crates.io/crates/base64-ng> |
| `base64-ng-sanitization` | `1.3.0` | yes | <https://crates.io/crates/base64-ng-sanitization> |
| `base64-ng-derive` | `1.3.0` | yes | <https://crates.io/crates/base64-ng-derive> |
| `base64-ng-serde` | `1.3.0` | yes | <https://crates.io/crates/base64-ng-serde> |
| `base64-ng-bytes` | `1.3.0` | yes | <https://crates.io/crates/base64-ng-bytes> |
| `base64-ng-subtle` | `1.3.0` | yes | <https://crates.io/crates/base64-ng-subtle> |
| `base64-ng-tokio` | `1.3.0` | yes | <https://crates.io/crates/base64-ng-tokio> |

## Release Policy

- Publish `base64-ng` first when the core crate changes.
- Publish companion crates only when their own code, documentation, or public
  dependency requirement changes.
- Keep unchanged companion crates on their last published patch version; Cargo's
  normal compatible version ranges allow them to resolve with newer compatible
  `base64-ng` releases.
- Review companion crate dependencies at the integration layer. The core
  `base64-ng` package keeps its zero-runtime-dependency policy.
