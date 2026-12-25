#!/usr/bin/env python3
"""Standard closeout preserves checks without per-commit approval recursion."""

import importlib.util
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import standard_release as standard


ROOT = standard.scoped.campaign.ROOT
spec = importlib.util.spec_from_file_location("index_fixtures", ROOT / "scripts/test-scoped-index.py")
fixtures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixtures)


class CloseoutTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.IndexTests()
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        self.f.prepared.update({"approved_policy": {"commit": "d" * 40},
                                "scoped_claim_approval": {"scope": "historical properties"},
                                "packets": {"historical": "original digest"},
                                "conditions_preserved": ["original source and scope"],
                                "assembly_boundary": "bounded review only"})
        self.root, self.evidence = self.f.root, self.f.evidence
        self.impact = {"baseline": {"commit": "d" * 40, "tree": "e" * 40},
                       "paths": ["scripts/check-companion-features.py"]}
        for mock in (patch.object(standard, "assessment", return_value=({}, self.impact)),
                     patch.object(standard.scoped, "prepare_claims", return_value=self.f.prepared)):
            mock.start()
            self.addCleanup(mock.stop)
        self.value = {"schema": 1, "candidate": self.f.candidate, "reviewer": "Maintainer",
                      "security_review": "candidate/security-review.md",
                      "checks": dict.fromkeys(sorted(standard.CHECKS), "passed"),
                      "change_assessment": dict(self.impact, rationale="Tooling only; cold-cache gate passed.")}
        self.f.json(standard.CHECKLIST, self.value)
        self.f.write("candidate/security-review.md", (
            "Status: PASS\nReviewed-Commit: " + self.f.candidate["commit"] +
            "\nReviewed-Tree: " + self.f.candidate["tree"] +
            "\nTester: Reviewer\nScope: Exact candidate tooling changes\n").encode())
        self.env = {standard.WRITE_ENV: self.f.candidate["commit"]}

    def run_mode(self, mode, env=None):
        standard.run(self.root, self.evidence, self.env if env is None else env, mode)

    def test_check_is_read_only_and_write_requires_one_explicit_decision(self):
        self.run_mode("check", {})
        self.assertFalse((self.evidence / standard.INDEX).exists())
        for env in ({}, {standard.WRITE_ENV: "f" * 40}):
            with self.assertRaisesRegex(ValueError, "explicit maintainer"):
                self.run_mode("write", env)
        self.run_mode("write")
        self.run_mode("verify", {})
        result = json.loads((self.evidence / standard.INDEX).read_bytes())
        self.assertEqual(result["retained_claims"],
                         {key: self.f.prepared[key] for key in standard.CLAIM_FIELDS})
        self.assertNotIn("pending", result["retained_claims"])
        self.assertIs(result["release_authorized"], False)
        self.assertFalse((self.evidence / "FINAL-MANIFEST.txt.sig").exists())
        with self.assertRaisesRegex(ValueError, "refusing to replace"):
            self.run_mode("write")

    def test_template_is_pending_and_does_not_overwrite_review(self):
        with self.assertRaises(FileExistsError):
            self.run_mode("template")
        (self.evidence / standard.CHECKLIST).unlink()
        self.run_mode("template")
        value = json.loads((self.evidence / standard.CHECKLIST).read_bytes())
        self.assertEqual(set(value["checks"].values()), {"pending"})
        with self.assertRaises(ValueError):
            self.run_mode("check")

    def test_schema_identity_and_complete_assessment_are_required(self):
        for field, wrong in (("schema", True), ("schema", 1.0), ("schema", "1"),
                             ("candidate", {"commit": "f" * 40}), ("reviewer", " "),
                             ("checks", {}), ("security_review", "../review.md"),
                             ("change_assessment", dict(self.impact, paths=[], rationale="x")),
                             ("change_assessment", dict(self.impact, rationale=""))):
            with self.subTest(field=field, value=wrong):
                self.f.json(standard.CHECKLIST, dict(self.value, **{field: wrong}))
                with self.assertRaises((ValueError, KeyError, TypeError)):
                    self.run_mode("check")
        self.f.json(standard.CHECKLIST, self.value)

    def test_exact_external_review_is_required_not_a_report_only_commit(self):
        path = self.evidence / "candidate/security-review.md"
        original = path.read_bytes()
        for changed in (original.replace(b"PASS", b"PENDING"),
                        original.replace(b"a" * 40, b"f" * 40),
                        original.replace(b"b" * 40, b"f" * 40),
                        original + b"Status: PASS\n", original.replace(b"Tester: Reviewer", b"Tester: ")):
            path.write_bytes(changed)
            with self.assertRaises(ValueError):
                self.run_mode("check")
        path.write_bytes(original)
        self.run_mode("check")

    def test_failed_skipped_incomplete_and_wrong_source_ci_are_rejected(self):
        path = self.evidence / standard.metadata.CI
        original = json.loads(path.read_bytes())
        for conclusion in ("failure", "cancelled", "skipped", ""):
            value = json.loads(json.dumps(original))
            value["jobs"][0]["conclusion"] = conclusion
            self.f.json(standard.metadata.CI, value)
            with self.assertRaisesRegex(ValueError, "full-release CI"):
                self.run_mode("check")
        for field, wrong in (("headSha", "f" * 40), ("event", "push"),
                             ("jobs", original["jobs"][:-1])):
            self.f.json(standard.metadata.CI, dict(original, **{field: wrong}))
            with self.assertRaisesRegex(ValueError, "full-release CI"):
                self.run_mode("check")

    def test_bad_packages_sbom_provenance_and_reproducibility_stay_blocking(self):
        for name in (standard.metadata.RUST, standard.metadata.NPM, "sbom-MANIFEST.txt",
                     "candidate/npm/PROVENANCE.json", "reproducible/release-b.rlib"):
            path = self.evidence / name
            original = path.read_bytes()
            path.write_bytes(b"{}")
            with self.assertRaises((ValueError, KeyError, TypeError)):
                self.run_mode("check")
            path.write_bytes(original)

    def test_claim_failure_cannot_be_overridden_by_checklist(self):
        with patch.object(standard.scoped, "prepare_claims", side_effect=ValueError("bad packet")):
            with self.assertRaisesRegex(ValueError, "bad packet"):
                self.run_mode("write")
        self.assertFalse((self.evidence / standard.INDEX).exists())

    def test_altered_inventory_and_links_are_rejected(self):
        self.run_mode("write")
        self.f.write("extra.log", b"extra")
        with self.assertRaisesRegex(ValueError, "stale or altered"):
            self.run_mode("verify")
        (self.evidence / "extra.log").unlink()
        for create in (lambda p: p.symlink_to("candidate/ci.json"),
                       lambda p: p.hardlink_to(self.evidence / "candidate/ci.json"),
                       lambda p: os.mkfifo(p)):
            path = self.evidence / "hostile"
            create(path)
            with self.assertRaisesRegex(ValueError, "linked or special"):
                self.run_mode("verify")
            path.unlink()

    def test_legacy_approval_variables_are_not_silently_reused(self):
        for name in standard.LEGACY_ENV:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "cannot mix"):
                self.run_mode("check", {name: "set"})

    def test_legacy_indexes_and_finalized_collections_cannot_be_mixed(self):
        for name in (standard.index.INDEX, "EQUIVALENCE-MANIFEST.txt"):
            self.f.write(name, b"legacy")
            with self.assertRaisesRegex(ValueError, "cannot mix"):
                self.run_mode("write")
            (self.evidence / name).unlink()
        self.run_mode("write")
        with self.assertRaisesRegex(ValueError, "finalized collection"):
            self.run_mode("template")

    def test_candidate_movement_before_publication_is_rejected(self):
        original = standard.candidate
        calls = 0
        def moving(root):
            nonlocal calls
            calls += 1
            if calls >= 4:
                return {"commit": "f" * 40, "tree": "f" * 40}
            return original(root)
        with patch.object(standard, "candidate", side_effect=moving):
            with self.assertRaisesRegex(ValueError, "source changed"):
                self.run_mode("write")
        self.assertFalse((self.evidence / standard.INDEX).exists())

    def test_partial_publication_rolls_back_without_overwriting(self):
        original = standard.index.publish_new
        def publish(path, raw):
            if path.name == "FINAL-MANIFEST.txt":
                raise OSError("simulated disk failure")
            original(path, raw)
        with patch.object(standard.index, "publish_new", side_effect=publish):
            with self.assertRaises(OSError):
                self.run_mode("write")
        self.assertFalse((self.evidence / standard.INDEX).exists())

    def partial_index(self):
        raw, _ = standard.render(self.root, self.evidence, self.env)
        self.f.write(standard.INDEX, raw)
        return raw

    def test_matching_partial_index_resumes_with_explicit_authorization(self):
        raw = self.partial_index()
        with self.assertRaisesRegex(ValueError, "explicit maintainer"):
            self.run_mode("write", {})
        self.assertEqual((self.evidence / standard.INDEX).read_bytes(), raw)
        self.run_mode("write")
        self.run_mode("verify", {})

    def test_stale_or_altered_partial_index_is_preserved(self):
        raw = self.partial_index()
        path = self.evidence / standard.INDEX
        path.write_bytes(raw + b" ")
        with self.assertRaisesRegex(ValueError, "partial index is stale or altered"):
            self.run_mode("write")
        self.assertEqual(path.read_bytes(), raw + b" ")
        path.write_bytes(raw)
        self.f.write("additional-evidence.log", b"new evidence")
        with self.assertRaisesRegex(ValueError, "partial index is stale or altered"):
            self.run_mode("write")
        self.assertEqual(path.read_bytes(), raw)
        self.assertFalse((self.evidence / standard.index.FINAL).exists())

    def test_failed_resume_preserves_existing_index(self):
        raw = self.partial_index()
        with patch.object(standard.index, "publish_new", side_effect=OSError("disk failure")):
            with self.assertRaises(OSError):
                self.run_mode("write")
        self.assertEqual((self.evidence / standard.INDEX).read_bytes(), raw)
        self.assertFalse((self.evidence / standard.index.FINAL).exists())
        self.run_mode("write")
        self.run_mode("verify")

    def test_resume_revalidates_evidence_and_source_without_removing_index(self):
        raw = self.partial_index()
        with patch.object(standard.scoped, "prepare_claims", side_effect=ValueError("bad packet")):
            with self.assertRaisesRegex(ValueError, "bad packet"):
                self.run_mode("write")
        original = standard.candidate
        calls = 0
        def moving(root):
            nonlocal calls
            calls += 1
            if calls >= 4:
                return {"commit": "f" * 40, "tree": "f" * 40}
            return original(root)
        with patch.object(standard, "candidate", side_effect=moving):
            with self.assertRaisesRegex(ValueError, "source changed"):
                self.run_mode("write")
        self.assertEqual((self.evidence / standard.INDEX).read_bytes(), raw)
        self.assertFalse((self.evidence / standard.index.FINAL).exists())

    def test_partial_resume_rejects_final_outputs_and_hostile_indexes(self):
        raw = self.partial_index()
        for name in (standard.index.FINAL, standard.index.FINAL + ".sig"):
            path = self.evidence / name
            for dangling in (False, True):
                if dangling:
                    path.symlink_to("missing")
                else:
                    path.write_bytes(b"existing output")
                with self.assertRaisesRegex(ValueError, "refusing to replace"):
                    self.run_mode("write")
                self.assertTrue(os.path.lexists(path))
                self.assertEqual((self.evidence / standard.INDEX).read_bytes(), raw)
                path.unlink()
        path = self.evidence / standard.INDEX
        path.unlink()
        for create in (lambda: path.symlink_to("missing"),
                       lambda: path.hardlink_to(self.evidence / "candidate/ci.json"),
                       lambda: os.mkfifo(path)):
            create()
            with self.assertRaisesRegex(ValueError, "linked or special"):
                self.run_mode("write")
            self.assertTrue(os.path.lexists(path))
            path.unlink()

    @unittest.skipUnless(hasattr(os, "fork"), "abrupt termination fixture requires fork")
    def test_sigkill_between_publications_can_resume(self):
        original = standard.index.publish_new
        def publish(path, raw):
            if path.name == standard.index.FINAL:
                os.kill(os.getpid(), signal.SIGKILL)
            original(path, raw)
        pid = os.fork()
        if pid == 0:
            with patch.object(standard.index, "publish_new", side_effect=publish):
                self.run_mode("write")
            os._exit(1)
        _, status = os.waitpid(pid, 0)
        self.assertTrue(os.WIFSIGNALED(status))
        self.assertEqual(os.WTERMSIG(status), signal.SIGKILL)
        self.assertTrue((self.evidence / standard.INDEX).exists())
        self.assertFalse((self.evidence / standard.index.FINAL).exists())
        self.run_mode("write")
        self.run_mode("verify")


class SourceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="base64-standard-source-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.write("src/lib.rs", "runtime")
        self.write("release-crates.toml", '[release]\nversion="2.1.0"\npolicy="synced-family"')
        self.base = self.commit()
        base_tree = self.git("rev-parse", "HEAD^{tree}")
        self.policy = {"sources": {"recapture": {"commit": self.base, "tree": base_tree}}}
        self.write(standard.scoped.campaign.POLICY_PATH, json.dumps(self.policy))
        self.write(standard.scoped.campaign.ATTESTATIONS_PATH, "{}")
        policy_commit = self.commit()
        mock = patch.object(standard.scoped, "POLICY_COMMIT", policy_commit)
        mock.start()
        self.addCleanup(mock.stop)

    def git(self, *args):
        result = subprocess.run(["git", *args], cwd=self.root, check=True,
                                capture_output=True, text=True)
        return result.stdout.strip()

    def write(self, path, content):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)

    def commit(self):
        self.git("add", ".")
        self.git("-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def assess(self):
        return standard.assessment(self.root, standard.candidate(self.root))

    def test_documentation_and_tooling_do_not_require_report_only_children(self):
        self.write("docs/process.md", "process")
        self.write("README.md", "documentation; package metadata must be refreshed")
        self.commit()
        self.write("scripts/test-gate.py", "test")
        self.commit()
        _, result = self.assess()
        self.assertIn("scripts/test-gate.py", result["paths"])
        self.assertIn("docs/process.md", result["paths"])

    def test_runtime_dependencies_build_workflow_and_unknown_inputs_fail_closed(self):
        for path in ("src/lib.rs", "Cargo.lock", "rust-toolchain.toml", "build.rs",
                     ".cargo/config.toml", ".github/workflows/ci.yml", "fuzz/src/lib.rs",
                     "packages/base64-ng-wasm-loader/src/index.js", "new-input"):
            with self.subTest(path=path):
                self.write(path, "changed")
                self.commit()
                with self.assertRaisesRegex(ValueError, "runtime/build/package"):
                    self.assess()
                self.git("revert", "--no-edit", "--no-gpg-sign", "HEAD")

    def test_modified_policy_and_dirty_sources_fail_closed(self):
        self.write(standard.scoped.campaign.POLICY_PATH, "{}")
        with self.assertRaisesRegex(ValueError, "dirty"):
            self.assess()
        self.commit()
        with self.assertRaisesRegex(ValueError, "retained campaign policy"):
            self.assess()

    def test_patch_scope_is_bound_to_reviewed_ancestor_not_version_label(self):
        self.write("release-crates.toml", '[release]\nversion="2.1.1"\npolicy="selective-patch"')
        anchor = self.commit()
        with patch.object(standard.standard_patch, "REVIEWED", anchor):
            self.write("scripts/test-standard-release.py", "test change")
            self.commit()
            policy, impact = self.assess()
            self.assertIsNone(policy)
            self.assertEqual(impact["baseline"]["commit"], anchor)
            self.assertEqual(impact["paths"], ["scripts/test-standard-release.py"])
            for path in ("src/lib.rs", "Cargo.lock", ".github/workflows/ci.yml",
                         "release-crates.toml", "rust-toolchain.toml", "packages/new.js"):
                with self.subTest(path=path):
                    self.write(path, (self.root / path).read_text() + "\n# edit"
                               if (self.root / path).exists() else "edit")
                    self.commit()
                    with self.assertRaisesRegex(ValueError, "maintenance scope"):
                        self.assess()
                    self.git("revert", "--no-edit", "--no-gpg-sign", "HEAD")


    def test_ci_correction_requires_both_exact_regular_files(self):
        self.write("release-crates.toml", '[release]\nversion="2.1.1"\npolicy="selective-patch"')
        anchor = self.commit()
        workflow, regression = ".github/workflows/ci.yml", "scripts/test-ci-release-mode.py"
        self.write(workflow, "corrected job")
        self.commit()
        self.write(regression, "regression coverage")
        pins = {path: self.git("hash-object", path) for path in (workflow, regression)}
        with patch.object(standard.standard_patch, "REVIEWED", anchor), \
                patch.object(standard.standard_patch, "CI_CORRECTION", pins):
            (self.root / regression).unlink()
            with self.assertRaisesRegex(ValueError, "maintenance scope"):
                self.assess()
            self.write(regression, "regression coverage")
            self.commit()
            self.assertEqual(self.assess()[1]["paths"], sorted(pins))
            self.write(workflow, "skip job")
            self.commit()
            with self.assertRaisesRegex(ValueError, "maintenance scope"):
                self.assess()


    def test_rvv_patch_has_its_own_baseline_and_no_publisher_exception(self):
        self.check_sync_baseline("2.1.3", "RVV_BASELINE")

    def test_toolchain_patch_has_its_own_baseline_and_no_publisher_exception(self):
        self.check_sync_baseline("2.1.4", "TOOLCHAIN_BASELINE")

    def check_sync_baseline(self, version, baseline):
        rules = standard.standard_patch
        doc = "docs/RELEASE_STANDARD.md"
        self.write(doc, "original")
        for path in rules.TRANSPORT_PATHS:
            self.write(path, "old")
        self.write("release-crates.toml", f'[release]\nversion="{version}"\npolicy="synced-family"')
        anchor = self.commit()
        self.write(doc, "closeout")
        clean = self.commit()
        with patch.object(rules, baseline, anchor):
            policy, impact = self.assess()
            self.assertIsNone(policy)
            self.assertEqual(impact["baseline"]["commit"], anchor)
            self.assertEqual(impact["paths"], [doc])
            for path in rules.TRANSPORT_PATHS:
                self.write(path, "publisher edit")
            fix = self.commit()
            with patch.object(rules, "SYNC_TRANSPORT_FIX", fix):
                with self.assertRaisesRegex(ValueError, "maintenance scope"):
                    self.assess()
            self.git("revert", "--no-edit", "--no-gpg-sign", "HEAD")
            self.assertEqual(self.git("rev-parse", "HEAD^{tree}"), self.git("rev-parse", clean + "^{tree}"))
            with self.assertRaisesRegex(ValueError, "maintenance scope"):
                self.assess()

    def test_synchronized_patch_scope(self):
        doc = "docs/RELEASE_STANDARD.md"
        rules = standard.standard_patch
        self.write(doc, "original")
        for path in rules.TRANSPORT_PATHS:
            self.write(path, "old")
        self.write("release-crates.toml", '[release]\nversion="2.1.2"\npolicy="synced-family"')
        anchor = self.commit()
        for path in rules.TRANSPORT_PATHS:
            self.write(path, "correction")
        fix = self.commit()
        self.write(doc, "closeout changes")
        clean = self.commit()
        with patch.object(rules, "SYNC_REVIEWED", anchor), patch.object(rules, "SYNC_TRANSPORT_FIX", fix):
            policy, impact = self.assess()
            self.assertIsNone(policy)
            self.assertEqual(impact, {"paths": sorted({doc} | rules.TRANSPORT_PATHS), "baseline": {
                "commit": anchor, "tree": self.git("rev-parse", anchor + "^{tree}")}})
            (self.root / doc).unlink()
            self.commit()
            with self.assertRaisesRegex(ValueError, "removed or mode"):
                self.assess()
            self.git("revert", "--no-edit", "--no-gpg-sign", "HEAD")
            with self.assertRaisesRegex(ValueError, "removed or mode"):
                self.assess()
            for path in ("scripts/crates_io_transport.py", "scripts/release_crates.py",
                         "release-crates.toml", ".github/workflows/ci.yml",
                         "Cargo.lock", "rust-toolchain.toml", "src/lib.rs"):
                with self.subTest(path=path):
                    self.git("switch", "--detach", clean)
                    if path == "release-crates.toml":
                        self.write(path, (self.root / path).read_text() + "\n# edit")
                    else:
                        self.write(path, "changed")
                    self.commit()
                    with self.assertRaisesRegex(ValueError, "maintenance scope"):
                        self.assess()
                    self.git("revert", "--no-edit", "--no-gpg-sign", "HEAD")
                    self.assertEqual(self.git("rev-parse", "HEAD^{tree}"), self.git("rev-parse", clean + "^{tree}"))
                    with self.assertRaisesRegex(ValueError, "maintenance scope"):
                        self.assess()
            self.git("switch", "--detach", clean)
            merge = self.git("commit-tree", "HEAD^{tree}", "-p", clean, "-p", anchor, "-m", "fixture merge")
            self.git("switch", "--detach", merge)
            with self.assertRaisesRegex(ValueError, "must be linear"):
                self.assess()
            self.git("switch", "--detach", anchor)
            with self.assertRaisesRegex(ValueError, "correction is missing"):
                self.assess()
            with patch.object(rules, "SYNC_TRANSPORT_FIX", clean):
                self.git("switch", "--detach", clean)
                with self.assertRaisesRegex(ValueError, "maintenance scope|inventory mismatch"):
                    self.assess()
            self.write("release-crates.toml", '[release]\nversion="2.1.2"\npolicy="selective-patch"')
            self.commit()
            with self.assertRaisesRegex(ValueError, "unsupported standard release"):
                self.assess()


class PatchTests(unittest.TestCase):
    version = "2.1.1"

    def fixture_plan(self):
        return (
            '[release]\nversion="2.1.1"\npolicy="selective-patch"\n'
            '[npm]\nname="@valkyoth/base64-ng-wasm-loader"\nversion="2.1.1"\npublish=true\n'
            '[crates.base64-ng]\nversion="2.1.1"\npublish=true\n'
            '[crates.base64-ng-bytes]\nversion="2.1.1"\npublish=true\n'
            '[crates.base64-ng-imap]\nversion="2.1.0"\npublish=false\n')

    def setUp(self):
        self.f = fixtures.IndexTests()
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        self.root, self.evidence = self.f.root, self.f.evidence
        (self.root / "release-crates.toml").write_text(self.fixture_plan())
        self.plan = standard.standard_patch.plan(self.root)
        shutil.rmtree(self.evidence / "scoped")
        shutil.rmtree(self.evidence / "candidate/rust")
        (self.evidence / standard.metadata.REVIEW).unlink()
        packages = {}
        for name, entry in self.plan["crates"].items():
            if entry["publish"]:
                archive = f"candidate/rust/{name}-{self.version}.crate"
                files = f"candidate/rust/{name}-files.txt"
                packages[name] = dict(version=self.version, archive=archive, inventory=files)
                self.f.write(archive, b"package")
                self.f.write(files, b"Cargo.toml\n")
        self.f.report(standard.metadata.RUST, packages=packages)
        self.f.report(standard.metadata.NPM, package=self.plan["npm"]["name"], version=self.version)
        provenance = "candidate/npm/PROVENANCE.json"
        self.f.json(provenance, dict(json.loads((self.evidence / provenance).read_bytes()), version=self.version))
        ci = json.loads((self.evidence / standard.metadata.CI).read_bytes())
        ci["jobs"] = [dict(name=name, status="completed", conclusion="success")
                      for name in standard.standard_patch.ci_jobs(self.plan["release"])]
        self.f.json(standard.metadata.CI, ci)
        self.impact = {"baseline": {"commit": "d" * 40, "tree": "c" * 40},
                       "paths": ["scripts/standard_release.py"]}
        scope = patch.object(standard.standard_patch, "impact", return_value=self.impact)
        scope.start()
        self.addCleanup(scope.stop)
        self.env = {standard.WRITE_ENV: self.f.candidate["commit"]}
        self.run_mode("template")
        self.checklist = json.loads((self.evidence / standard.CHECKLIST).read_bytes())
        self.f.write("candidate/security-review.md", (
            "Status: PASS\nReviewed-Commit: " + self.f.candidate["commit"] +
            "\nReviewed-Tree: " + self.f.candidate["tree"] + "\nTester: Test\nScope: Patch and finalizer\n").encode())

    def run_mode(self, mode):
        standard.run(self.root, self.evidence, self.env, mode)

    def approve_fixture(self):
        self.checklist.update(reviewer="Fixture", checks=dict.fromkeys(standard.standard_patch.CHECKS, "passed"))
        self.checklist["change_assessment"]["rationale"] = "Fixture: patch evidence only."
        self.f.json(standard.CHECKLIST, self.checklist)

    def test_no_reuse_or_implicit_approval(self):
        with self.assertRaisesRegex(ValueError, "checklist"):
            self.run_mode("write")
        self.approve_fixture()
        self.run_mode("write")
        self.run_mode("verify")
        value = json.loads((self.evidence / standard.INDEX).read_bytes())
        self.assertEqual(value["retained_claims"], {})
        self.assertIs(value["release_authorized"], False)

    def test_stale_artifacts_and_incomplete_ci_cannot_pass(self):
        self.approve_fixture()
        self.f.write("scoped/historical.tar.gz", b"old")
        with self.assertRaisesRegex(ValueError, "unexpected files"):
            self.run_mode("check")
        (self.evidence / "scoped/historical.tar.gz").unlink()
        (self.evidence / "scoped").rmdir()
        for path, mutate in (
                (standard.metadata.RUST, lambda r: r["packages"].pop("base64-ng-bytes")),
                (standard.metadata.RUST, lambda r: r["packages"].update({"base64-ng-imap": {}})),
                ("candidate/npm/PROVENANCE.json", lambda r: r.update(version="2.1.0")),
                (standard.metadata.CI, lambda r: r["jobs"].pop()),
                (standard.metadata.CI, lambda r: r.update(headSha="c" * 40)),
                (standard.metadata.CI, lambda r: r["jobs"][0].update(conclusion="skipped"))):
            with self.subTest(path=path):
                original = (self.evidence / path).read_bytes()
                data = json.loads(original)
                mutate(data)
                self.f.json(path, data)
                with self.assertRaises(ValueError):
                    self.run_mode("check")
                self.f.write(path, original)


class SynchronizedPatchTests(PatchTests):
    version = "2.1.2"
    job_count = 39
    newest_rust = "1.100.1"

    def fixture_plan(self):
        companions = "bytes derive imap mime multibase openpgp password pem sanitization serde subtle tokio".split()
        names = ["base64-ng", *("base64-ng-" + name for name in companions)]
        return (f'[release]\nversion="{self.version}"\npolicy="synced-family"\n'
                f'[npm]\nname="@valkyoth/base64-ng-wasm-loader"\nversion="{self.version}"\npublish=true\n'
                + "".join(f'[crates.{name}]\nversion="{self.version}"\npublish=true\n' for name in names))

    def test_older_ci_and_partial_family_rejected(self):
        self.approve_fixture()
        ci_file = self.evidence / standard.metadata.CI
        original = ci_file.read_bytes()
        ci = json.loads(original)
        self.assertEqual(len(ci["jobs"]), self.job_count)
        newest = f"Rust compatibility ({self.newest_rust})"
        ci["jobs"] = [job for job in ci["jobs"] if job["name"] != newest]
        self.assertEqual(len(ci["jobs"]), self.job_count - 1)
        self.f.json(standard.metadata.CI, ci)
        with self.assertRaisesRegex(ValueError, "complete job inventory"):
            self.run_mode("check")
        ci_file.write_bytes(original)
        (self.root / "release-crates.toml").write_text(
            self.fixture_plan().replace(f'[crates.base64-ng-imap]\nversion="{self.version}"\npublish=true',
                                        f'[crates.base64-ng-imap]\nversion="{self.version}"\npublish=false'))
        with self.assertRaisesRegex(ValueError, "synchronized maintenance family"):
            self.run_mode("check")


class RvvPatchTests(SynchronizedPatchTests):
    version = "2.1.3"


class ToolchainPatchTests(SynchronizedPatchTests):
    version = "2.1.4"
    job_count = 40
    newest_rust = "1.101.0"


if __name__ == "__main__":
    unittest.main()
