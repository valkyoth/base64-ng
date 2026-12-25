# Standard Release Closeout

This is the default maintainer process. The executable closeout supports the
synchronized 2.1.0 family, the 2.1.1 selective patch and the synchronized
2.1.2 through 2.1.4 maintenance patches. Review and final evidence are specific to each candidate.
The older detailed campaign gates remain available for explicitly requested
high-assurance work. Neither process is a military or whole-program certification.

## One Candidate, One Checklist

1. Finish source/tooling edits, review the changes, and freeze a clean commit.
2. Collect exact-candidate CI, packages, SBOMs and reproducibility records. Keep
   applicable campaigns with their original source IDs and documented limits.
3. Attach the candidate security review and complete one checklist outside Git
   history. Inspect actual logs/artifacts, not just `passed` labels.
4. The maintainer authorizes unsigned indexing, verifies/seals that inventory,
   then separately authorizes tagging and publication. No command here publishes.

Do not commit a final report that creates another candidate. The source's old
`security/pentest/v2.1.0.md` stays historical; standard readiness instead checks
`candidate/security-review.md` in the signed evidence collection.

There is no separate integration-commit approval, approved-candidate-record
digest, or approval of the approval document in standard mode. The maintained
release tooling, reviewed checklist and authorized evidence signature are the
trust boundary. A collector may prepare records but must not invent review or
maintainer approval. Use a trusted interpreter and an isolated release account.

## Verification By Change

| Changes | Required verification |
| --- | --- |
| Codec, unsafe code, dispatch, secret handling | Relevant correctness, fuzz, sanitizer, native and performance campaigns; security review |
| Compiler, dependencies, build configuration | Rebuild and rerun affected campaigns |
| CI, packaging, release/test tooling | Focused regression tests and affected CI/package checks; assess any effect on captured builds |
| Documentation or evidence summaries | Content, provenance and integrity checks; no automatic runtime campaign rerun |

Routine CI continues to run tests, Clippy, formatting, feature/platform and
dependency checks. The final 2.1 candidate still needs the complete full-release
Rust CI job inventory, including all four deferred jobs. Failed, cancelled,
skipped or incomplete required jobs never count as passes.

For **2.1.0**, unchanged runtime/build/package inputs are compared against
the reviewed recapture source `516f785`. Unknown input paths fail closed. The
original two packets, seven review records and fourteen claim dispositions are
still verified, not replaced by a statement that everything passed at new HEAD.
Intervening documentation and Python/shell/PowerShell tooling paths are listed
in the checklist for explicit impact review. Tooling changes are not automatically
irrelevant: if a changed collector alters flags, tests or generated binaries,
recapture the affected properties and reassess the reuse policy. This bounded
2.1 route will not accept new runtime inputs simply by editing checklist text.

### 2.1.1 Maintenance Patch

The baseline is the reviewed maintenance commit `9a04542`, **not** the old
compiler or binaries. Only the identified report and closeout documentation,
validator and regression-test files may differ from that commit, plus the
exact CI correction and its test: install locked cargo-deny from source and
use Ubuntu 24.04 RISC-V guest libraries for the vector-disabled CPU. The
required job matrix is unchanged. A further
crate, compiler, workflow or codec change needs a new impact assessment.

Start with an empty private evidence directory in a clean checkout of the
final commit. Collect and stage only these records:

- The exact commit's full-release CI snapshot (use the command below), both
  SBOMs and their manifest, and the reproducible core build manifest and pairs.
- The candidate Rust package report and archives/inventories for the five
  publish-selected crates: core, bytes, serde, sanitization and Tokio. Use the
  candidate artifact schema linked below, substituting 2.1.1 for 2.1.0.
- The candidate npm report, tested tarball, file list, generated provenance
  and both rebuilt WASM binaries. Inspect the tarball and check its contents
  against the staged files. Keep detailed build logs outside this collection.
- The exact-candidate review and checklist. The review may reference the
  committed assessment of `9a04542` **plus** review of the final tooling delta.
  Do not edit the older report to claim it reviewed a later commit.

Use the same template, check, write, seal and verify commands below, with tag
`v2.1.1`. For this route the third checklist entry is
`compiler-and-dependency-validation`: inspect the compiler/MSRV tests,
changed dependency integrations, relevant generated code and WASM checks.
Do **not** copy the 2.1.0 scoped packets, claim approvals or old build outputs.
The patch index retains no historical campaign claims. No repeat of the old
one-hour fuzz or native performance campaigns is required by this closeout;
it does not claim those properties were verified on the new binaries.

### 2.1.2 Maintenance Patch

The baseline is `dddd238a27b5c802bc387f4acaa26e8ed146a9ad`, including
the reviewed crate-publisher fixes. The finalizer checks every parent-to-child
change from that baseline and rejects merges. A forbidden edit still fails
after a revert, even though the checklist shows only the net diff.

Only the standard finalizer, patch rules, their regression tests and this
document may change. The sole publisher exception is commit
`2bab11137133335acbf17ed74d0e99184c197a81`, limited to the registry retry
budget, its regression tests and the publishing instructions. The exception
does not permit later edits to those files. The 2.1.1 CI exception does not
apply. Other changes to package, compiler, publisher or workflow inputs
require reassessment.

Use the maintenance checklist above, including `compiler-and-dependency-validation`,
with fresh records for **all 13 Rust crates** and the npm loader at **2.1.2**.
The required full-release CI run has **39 successful jobs**, including Rust
1.100.1 and the four release-only jobs. Collect the SBOMs, reproducibility
pairs, npm provenance and external review for the final commit, not for the
baseline. The reviewer may reference the baseline pentest and review the
closeout delta. Do not copy previous campaign packets or sign a baseline index.

### 2.1.3 Maintenance Patch

The maintenance baseline is `2c854a7fa5dcc22a5160fce3b3ea986a8249065d`.
This pin identifies the source, not a review or authorization. The finalizer
checks each commit after it, permitting only the same five closeout files
as 2.1.2. Neither the earlier publisher nor CI exceptions apply.

Collect fresh evidence for all 13 crates and the npm loader at **2.1.3**,
including the same 39 full-release CI jobs, SBOMs, reproducibility pairs,
package inventories and npm provenance. Review the complete `v2.1.2..HEAD`
delta, including PR #50, the secret handling and backend health corrections,
the parser dependency changes, advisory tooling and final closeout changes.
Earlier reviews do not cover the corrected baseline. For the RVV encoder
correction, inspect the masked-lane scalar comparisons at VLEN 128, 256, 512
and 1024 in the RISC-V job and assess the affected native route. QEMU is
functional evidence only, not hardware admission or performance evidence.

### 2.1.4 Maintenance Patch

The source baseline is `1e853bb0908f09885e75085090964dbe7b6597a4`.
The same five closeout files and linear history rules as 2.1.3 apply.
The pin grants no approval. Review `v2.1.3..HEAD` including the compiler,
dependency, comparison tooling, CI and closeout changes. Verify that
`decode_secret_staged` rejects insufficient staging capacity without
allocating heap output and preserves malformed-input error precedence.

Collect the standard maintenance evidence for all 13 crates and the npm
loader at **2.1.4**. Full-release CI now requires **40 successful jobs**,
adding Rust 1.101.0 to the previous matrix. Check the Rust 1.90.0 MSRV,
sanitization integration and both rebuilt WASM artifacts. Use fresh package,
provenance, SBOM and reproducibility records for the exact final commit.

## Prepare The Collection

Use a private `0700` `target/release-evidence` directory in the candidate checkout.
For 2.1.0 only, retain the existing `scoped/` packets/reviews unchanged. Generate the candidate
artifacts using the existing workspace package, WASM-loader, SBOM and
reproducibility collectors. The layout and report schemas are the same as the
[candidate artifact inventory](RELEASE_EVIDENCE.md#scoped-index-activation-contract).
Retain build logs, failures and their resolutions. Do not overwrite a sealed
collection, mix old manifests into it, or relabel a previous candidate's output.

After pushing the frozen commit to `main`, dispatch full-release CI once.
Capture the completed run (not the routine push run) into `candidate/ci.json`:

```sh
gh workflow run ci.yml --ref main -f full_release=true
gh run view RUN_ID --json conclusion,event,headSha,jobs,url,workflowName
```

Confirm that run through authenticated GitHub access. It must be the exact frozen
commit, `Rust CI`, `workflow_dispatch`, and every required job must have passed.
The local JSON snapshot is evidence, not a GitHub signature.

Generate the pending checklist, without running campaigns or granting approval:

```sh
sh scripts/finalize-release-evidence.sh --standard --template
```

This creates `RELEASE-CHECKLIST.json` only if absent. Fill in the reviewer,
change-impact rationale, and the three checks after completing the actual review:

- `security-review`: the attached review covers the exact candidate.
- `artifact-inspection`: package contents, all-family build results, npm install
  smoke, provenance, SBOMs, reproducibility and authenticated CI were inspected.
- For 2.1.0, `retained-campaigns`: the listed changes do not invalidate the accepted
  scopes. For 2.1.1 through 2.1.4 use `compiler-and-dependency-validation` instead;
  no historical campaign claims are retained.

The external `candidate/security-review.md` must contain singleton fields:

```text
Status: PASS
Reviewed-Commit: <full frozen commit>
Reviewed-Tree: <full frozen tree>
Tester: <actual reviewer>
Scope: <actual reviewed scope and any retained review references>
```

Include the actual assessment below those fields. Do not turn a review of an
older source into an exact-candidate approval by changing its header. A review
may reference previous assessments plus the final delta; that scope must be clear.

## Check, Seal, Publish

Read-only closeout validation is the default release gate:

```sh
sh scripts/stable_release_gate.sh
# Equivalent: sh scripts/finalize-release-evidence.sh --standard --check
```

After the maintainer explicitly approves this candidate's complete checklist:

```sh
BASE64_NG_FINALIZE_RELEASE_COMMIT=<approved-full-commit> \
  sh scripts/finalize-release-evidence.sh --standard --write
```

This publishes `RELEASE-INDEX.json` and an unsigned `FINAL-MANIFEST.txt` with
atomic, no-overwrite publication of each file, not an atomic transaction across
both files. If interrupted after publishing only the index, rerun the same
command: it revalidates all inputs and resumes only when the existing index
matches exactly. Stale or altered indexes and existing final manifests or
signatures are rejected. A failed retry preserves a pre-existing index.
This is interruption recovery, not a guarantee of power-loss durability.
Both outputs retain `release_authorized=false`.
No separate candidate-record hash approval is needed. Set the tag once in the
release shell and use that same shell for the commands below. Verify that the
index and release plan match the intended tag **before** using the evidence key:

```sh
release_tag="v2.1.4"
sh scripts/finalize-release-evidence.sh --standard --verify --tag "$release_tag"
```

After verification succeeds, seal with the dedicated evidence key. The sealing
script calls `validate-release-readiness.sh` with the same tag and exits
successfully only if the signed inventory and exact candidate pass readiness:

```sh
BASE64_NG_EVIDENCE_SIGNING_KEY=/path/to/evidence-only-key \
  scripts/seal-release-evidence.sh "${release_tag:?set and verify the release tag first}"
```

Only after full-release CI and sealing/readiness pass for the same commit, and
the maintainer separately authorizes tagging, create and verify the local tag:

```sh
git tag -s "${release_tag:?set and verify the release tag first}" -m "base64-ng ${release_tag#v}"
scripts/verify-release-tag.sh "$release_tag"
```

Tagging does not push or publish. For authorized publication follow
[RELEASE.md](RELEASE.md). Publish the checked npm archive, not a different rebuild.
Leave the evidence/report attachments outside source history and attach them to
the release. The older `stable_release_gate.sh check|candidate|release` modes
remain explicit opt-ins to the high-assurance campaigns, not required reruns
after standard closeout.
