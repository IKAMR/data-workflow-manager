"""Synthetic plan/payload regressions. No private archive data."""
from pathlib import Path
import json
import hashlib
import tarfile
import tempfile
import unittest
import zipfile

from noark5_workflow.operations.dias_plan import PackagePlan, GENERATED, REPO, swm_suggestions, siard_period
from noark5_workflow.operations.dias_package import create_standalone_package
from noark5_workflow.operations.dias_epp import (
    inspect_external_package, validate_epp_package, NS,
)
from lxml import etree as E


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.output = self.root / "out"
        self.payload = self.source / "a.siard"
        self.payload.write_bytes(b"synthetic")
        self.meta = {k: "Synthetic" for k in (
            "label", "system", "system_version", "submission_agreement", "owner_org",
            "archivist_org", "submitter_org", "submitter_person", "producer_org",
            "producer_person", "producer_software", "creator", "preserver")}
        self.meta.update(archivist_type="SIARD", period_start="2000-01-01", period_end="2001-12-31")
        self.plan = PackagePlan()

    def create(self, **kwargs):
        return create_standalone_package(None, self.output, self.meta, plan=self.plan, **kwargs)

    def test_individual_and_tree_exact_payload(self):
        nested = self.source / "lob"
        (nested / "empty").mkdir(parents=True)
        (nested / "å & file.txt").write_bytes(b"LOB")
        docs = self.source / "logs"
        docs.mkdir()
        (docs / "report.txt").write_bytes(b"report")
        self.plan.add_file(self.payload, "content/a.siard")
        self.plan.add_folder(nested, "content")
        self.plan.add_folder(docs, REPO, contents=True)
        self.plan.mkdir("descriptive_metadata/manual")
        self.plan.move(REPO + "/report.txt", REPO + "/validation/report.txt")
        self.plan.remove("descriptive_metadata/manual")
        self.plan.mkdir("descriptive_metadata/empty")
        frozen = {e.dest: Path(e.source).read_bytes()
                  for e in self.plan.entries.values() if not e.directory}
        result = self.create()
        v = result["verification"]
        ip = v["ip_uuid"]
        path = Path(result["aic_path"]) / ip / "content" / (ip + ".tar")
        self.assertEqual(v["tar_files"], len(frozen) + len(GENERATED))
        self.assertEqual(result["plan_id"], self.plan.id)
        self.assertEqual(result["plan_payload_count"], len(frozen))
        with tarfile.open(path) as archive:
            rel_files = {m.name[len(ip)+1:] for m in archive if m.isfile()}
            self.assertEqual(rel_files, set(frozen) | set(GENERATED))
            for rel, data in frozen.items():
                self.assertEqual(archive.extractfile(ip + "/" + rel).read(), data)
            for rel in ("content/lob/empty", "descriptive_metadata/empty"):
                self.assertTrue(archive.getmember(ip + "/" + rel).isdir())
        self.assertEqual((docs / "report.txt").read_bytes(), b"report")
        self.assertEqual(validate_epp_package(result["aic_path"]), v)
        self.assertEqual(inspect_external_package(result["aic_path"])["profile_warnings"], [])

    def test_remove_imported_child_and_new_file_not_silently_added(self):
        self.plan.add_folder(self.source, "content", contents=True)
        new = self.source / "new.txt"
        new.write_bytes(b"not chosen")
        self.plan.remove("content/a.siard")
        self.plan.add_file(new, "content/chosen.txt")
        (self.source / "later.txt").write_bytes(b"not chosen either")
        v = self.create()["verification"]
        self.assertEqual(v["tar_files"], 6)
        self.assertTrue(self.payload.exists())

    def test_case_collisions_and_reserved_paths_transactional(self):
        self.plan.add_file(self.payload, "content/a.siard")
        before = dict(self.plan.entries)
        with self.assertRaises(ValueError):
            self.plan.add_files([(self.payload,"content/ok"),(self.payload,"content/A.siard")])
        self.assertEqual(before, self.plan.entries)
        for dest in ("content/a.siard/child", "content/../oops",
                     "administrative_metadata/PREMIS.XML", "administrative_metadata/premis.xml/child"):
            with self.assertRaises(ValueError, msg=dest):
                self.plan.add_file(self.payload, dest)
        self.assertEqual(before, self.plan.entries)

    def test_change_missing_and_explicit_acceptance(self):
        self.plan.add_file(self.payload, "content/a.siard")
        self.payload.write_bytes(b"updated")
        self.assertIn("content/a.siard", self.plan.issues())
        with self.assertRaisesRegex(ValueError, "endret"):
            self.create()
        self.assertFalse(self.output.exists())
        self.plan.accept_current("content/a.siard")
        self.assertFalse(self.plan.issues())
        self.payload.unlink()
        self.assertIn("content/a.siard", self.plan.issues())
        with self.assertRaises(OSError):
            self.create()

    def test_draft_roundtrip_and_guard(self):
        self.plan.binding = "synthetic-job-uid"
        self.plan.add_file(self.payload, "content/a.siard")
        target = self.root / "draft.json"
        self.plan.save(target, self.meta, str(self.output))
        with self.assertRaises(FileExistsError):
            self.plan.save(target, self.meta, str(self.output))
        with self.assertRaises(ValueError):
            self.plan.save(self.source / "bad.json", self.meta, str(self.output))
        plan, meta, output = PackagePlan.load(target)
        self.assertEqual(self.plan.entries, plan.entries)
        self.assertEqual(self.plan.id, plan.id)
        self.assertEqual(plan.binding, self.plan.binding)
        self.assertEqual(meta, self.meta)
        self.assertEqual(output, str(self.output))
        with self.assertRaises(ValueError):
            plan.freeze(self.source / "bad")
        self.payload.write_bytes(b"changed")
        self.assertTrue(plan.issues())
        data = json.loads(target.read_text())
        data["entries"].append(dict(dest="content/../bad", source="", directory=True, origin="x", stamp=[]))
        target.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            PackagePlan.load(target)

    def test_import_sip_transaction(self):
        sip = self.source / "sip"
        (sip / "content").mkdir(parents=True)
        (sip / "administrative_metadata").mkdir()
        (sip / "content" / "a").write_bytes(b"a")
        (sip / "administrative_metadata" / "premis.xml").write_bytes(b"old")
        before = dict(self.plan.entries)
        with self.assertRaises(ValueError):
            self.plan.import_sip(sip)
        self.assertEqual(before, self.plan.entries)
        (sip / "administrative_metadata" / "premis.xml").rename(sip / "administrative_metadata" / "processing-premis.xml")
        self.plan.import_sip(sip)
        self.assertIn("administrative_metadata/processing-premis.xml", self.plan.entries)
        self.assertEqual(self.create()["verification"]["tar_files"], 7)

    def test_link_ancestor_rejected(self):
        link = self.root / "alias"
        try:
            link.symlink_to(self.source, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable")
        with self.assertRaises(ValueError):
            self.plan.add_file(link / "a.siard", "content/a.siard")

    def test_cancel_empty_and_mixed_plan_blocked(self):
        with self.assertRaisesRegex(ValueError,"ingen filer"):
            self.create()
        self.plan.add_file(self.payload, "content/a.siard")
        with self.assertRaisesRegex(RuntimeError,"avbrutt"):
            self.create(cancelled=lambda: True)
        with self.assertRaises(ValueError):
            create_standalone_package(self.source, self.output, self.meta, plan=self.plan)
        self.assertFalse(self.output.exists())

    def test_swm_suggestions_and_period(self):
        with zipfile.ZipFile(self.payload, "w") as z:
            z.writestr("header/metadata.xml",
                       "<siardArchive><dataOriginTimespan>18.08.2008 - 31.12.2014</dataOriginTimespan></siardArchive>")
        (self.source / "a_konvertert.siard").write_bytes(b"data")
        (self.source / "a_premis.xml").write_bytes(b"prov")
        (self.source / "a.sha256").write_bytes(b"hash")
        (self.source / "unrelated.exe").write_bytes(b"ignore")
        reports = self.source / "depotrapporter"
        reports.mkdir()
        (reports / "report.pdf").write_bytes(b"report")
        suggestions = dict((p.name, d) for p, d in swm_suggestions(self.source))
        self.assertEqual(suggestions["a.siard"], "content/a.siard")
        self.assertEqual(suggestions["a_konvertert.siard"], "content/a_konvertert.siard")
        self.assertEqual(suggestions["a_premis.xml"], REPO + "/a_premis.xml")
        self.assertEqual(suggestions["report.pdf"], REPO + "/report.pdf")
        self.assertNotIn("unrelated.exe", suggestions)
        self.assertEqual(siard_period(self.payload), ("2008-08-18", "2014-12-31"))
        self.assertEqual(len(self.plan.entries), 4)  # suggestions never included implicitly

    def test_external_warnings_not_production_relaxation(self):
        self.plan.add_file(self.payload, "content/a.siard")
        result = self.create()["verification"]
        aic = self.output / result["aic_uuid"]
        log = aic / result["ip_uuid"] / "log.xml"
        root = E.parse(str(log))
        for node in root.xpath("//p:linkingAgentIdentifier", namespaces=NS):
            node.getparent().remove(node)
        root.write(str(log), encoding="UTF-8", xml_declaration=True)
        with self.assertRaisesRegex(ValueError, "loggaktør"):
            validate_epp_package(aic)
        external = inspect_external_package(aic)
        self.assertEqual(external["tar_files"], 6)
        self.assertIn("Ytre EPP-logg mangler linkingAgentIdentifier.", external["profile_warnings"])
        self.assertFalse(external["epp_ingest_verified"])
        # Integrity errors are still errors for external profiles.
        tar = aic / result["ip_uuid"] / "content" / (result["ip_uuid"] + ".tar")
        with tar.open("ab") as f:
            f.write(b"tamper")
        with self.assertRaisesRegex(ValueError, "METS-sjekksum"):
            inspect_external_package(aic)


class DocumentationContractTests(unittest.TestCase):
    def test_canonical_log_contract_not_alpha_note(self):
        root = Path(__file__).resolve().parents[1]
        log = (root / "docs" / "LOGGING-PROVENANCE.md").read_text(encoding="utf-8")
        self.assertIn("flerjobblogg", log)
        self.assertIn("TXT og JSON/JSONL", log)
        self.assertIn("EPP-ingest", log)
        readme = (root / "docs" / "README.md").read_text(encoding="utf-8")
        self.assertIn("(LOGGING-PROVENANCE.md)", readme)


class QtPlanTests(unittest.TestCase):
    def test_qt_tree_and_independence_when_available(self):
        import os
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from PySide6.QtWidgets import QApplication, QWidget
        except ImportError:
            self.skipTest("Native Qt dependency unavailable")
        from gui_qt.dias_package_v033_a1 import DiasPackageDialog
        app = QApplication.instance() or QApplication([])
        parent = QWidget()
        dialog = DiasPackageDialog(parent)
        try:
            self.assertEqual(dialog.plan.binding, "")
            self.assertEqual(dialog.tree.topLevelItemCount(), 6) # 3 dirs, 3 generated files
            content = next(dialog.tree.topLevelItem(i) for i in range(dialog.tree.topLevelItemCount())
                           if dialog.tree.topLevelItem(i).text(0) == "content/")
            with tempfile.TemporaryDirectory() as tmp:
                file = Path(tmp) / "a.txt"
                file.write_bytes(b"test")
                dialog.plan.add_file(file, "content/a.txt")
                dialog._rebuild()
                content = next(dialog.tree.topLevelItem(i) for i in range(dialog.tree.topLevelItemCount())
                               if dialog.tree.topLevelItem(i).text(0) == "content/")
                dialog._expand(content)
                self.assertEqual(content.child(0).text(0), "a.txt")
                dialog.plan.remove("content/a.txt")
                dialog._rebuild()
                self.assertTrue(file.exists())
        finally:
            dialog.close()
            dialog.deleteLater()
            parent.deleteLater()
            app.processEvents()


if __name__ == "__main__":
    unittest.main()
