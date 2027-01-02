"""Synthetic a3 mappeimport, evidence and Qt ownership regressions."""
from pathlib import Path
import hashlib
import json
import os
import tarfile
import tempfile
import unittest
from uuid import uuid4

from noark5_workflow.operations.dias_plan import PackagePlan, REPO, swm_suggestions
from noark5_workflow.operations.dias_evidence import evidence_suggestions
from noark5_workflow.operations.dias_package import create_standalone_package


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.plan = PackagePlan()

    def file(self, path, data=b"synthetic"):
        path = self.root / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_three_separate_roots_keep_nested_files_empty_folders_and_source(self):
        a = self.file("incoming/a.siard", b"original")
        b = self.file("incoming/b.siard", b"archive")
        self.file("incoming/lob/level/file.bin")
        (a.parent / "empty").mkdir()
        self.file("operations/logs/2027/report.txt")
        self.file("description/sub/system.pdf")
        self.plan.add_file(a, "content/a.siard")
        self.plan.set_role("content/a.siard", "Originaluttrekk")
        self.plan.import_roots({"content": a.parent,
             "administrative_metadata": self.root / "operations",
             "descriptive_metadata": self.root / "description"})
        expected = {"content/a.siard", "content/b.siard", "content/lob/level/file.bin",
                    "administrative_metadata/logs/2027/report.txt", "descriptive_metadata/sub/system.pdf"}
        self.assertEqual({k for k,e in self.plan.entries.items() if not e.directory}, expected)
        self.assertEqual(self.plan.entries["content/a.siard"].role, "Originaluttrekk")
        self.plan.set_role("content/b.siard", "Arkivversjon")
        self.plan.save(self.root / "draft.json", {}, "")
        plan, _, _ = PackagePlan.load(self.root / "draft.json")
        self.assertEqual(plan.entries, self.plan.entries)
        meta = {k: "Synthetic" for k in ("label", "system", "system_version",
            "submission_agreement", "owner_org", "archivist_org", "submitter_org",
            "submitter_person", "producer_org", "producer_person", "producer_software", "creator", "preserver")}
        meta.update(archivist_type="SIARD", period_start="2000-01-01", period_end="2001-12-31")
        result = create_standalone_package(None, self.root / "output", meta, plan=plan)
        ip = result["verification"]["ip_uuid"]
        with tarfile.open(Path(result["aic_path"]) / ip / "content" / (ip + ".tar")) as t:
            for name in expected:
                self.assertEqual(t.extractfile(ip + "/" + name).read(), Path(plan.entries[name].source).read_bytes())
            self.assertTrue(t.getmember(ip + "/content/empty").isdir())
            self.assertNotIn(ip + "/content/incoming", t.getnames())
        self.assertEqual(a.read_bytes(), b"original")
        self.assertEqual(b.read_bytes(), b"archive")
        with self.assertRaises(ValueError):
            self.plan.freeze(a.parent / "bad")

    def test_mixed_paths_and_atomic_collision(self):
        c = self.file("content/a.csv")
        a = self.file("administrative_metadata/nested/log.txt")
        d = self.file("descriptive_metadata/something.txt")
        extra = self.file("extra/a.json")
        self.plan.import_paths([c.parent, a.parent.parent, d.parent, extra], "content")
        self.assertIn("content/a.csv", self.plan.entries)
        self.assertIn("administrative_metadata/nested/log.txt", self.plan.entries)
        self.assertIn("descriptive_metadata/something.txt", self.plan.entries)
        self.assertIn("content/a.json", self.plan.entries)
        before = self.plan.clone()
        wrong = self.file("other/a.csv", b"changed")
        new = self.file("other/new.csv")
        with self.assertRaises(ValueError):
            self.plan.import_paths([new, wrong], "content")
        self.assertEqual(before.entries, self.plan.entries)
        self.assertEqual(before.guards, self.plan.guards)
        with self.assertRaises(ValueError):
            self.plan.import_roots({"content": c.parent, "administrative_metadata": self.root})
        self.assertEqual(before.entries, self.plan.entries)

    def test_sip_root_and_explicit_reserved_omission(self):
        self.file("sip/content/1.xml")
        prev = self.file("sip/administrative_metadata/premis.xml", b"old")
        self.file("sip/descriptive_metadata/x.txt")
        with self.assertRaises(ValueError):
            self.plan.import_paths([self.root / "sip"])
        self.assertEqual(len(self.plan.entries), 4)
        omitted = self.plan.import_sip(self.root / "sip", skip_generated=True)
        self.assertEqual(omitted, ["administrative_metadata/premis.xml"])
        self.assertEqual(prev.read_bytes(), b"old")
        self.assertNotIn("administrative_metadata/premis.xml", self.plan.entries)

    def test_aic_and_ip_wrapper_never_nested_as_payload(self):
        aic, ip = str(uuid4()), str(uuid4())
        tar = self.file(f"{aic}/{ip}/content/{ip}.tar")
        self.file(f"{aic}/{ip}/log.xml")
        info = self.file(f"{aic}/info.xml")
        for p in [info.parent, tar.parent.parent, tar.parent, tar]:
            with self.assertRaises(ValueError, msg=str(p)):
                self.plan.import_paths([p], "content")
            self.assertEqual(len(self.plan.entries), 4)
        other = self.file("other/normal.tar")
        self.plan.import_paths([other], "content")
        self.assertIn("content/normal.tar", self.plan.entries)

    def test_link_inside_directory_aborts_entire_import(self):
        real = self.file("actual.txt")
        c = self.file("content/a.txt")
        try:
            (c.parent / "link").symlink_to(real)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks not available")
        with self.assertRaises(ValueError):
            self.plan.import_paths([c.parent])
        self.assertEqual(len(self.plan.entries), 4)

    def test_dbptk_and_swm_classification(self):
        db = self.file("swm/validation.txt", b"### DBPTK - Validation Report ###\nDBPTK Version: test")
        self.file("swm/description.txt")
        self.file("swm/depotrapporter/nested/report.pdf")
        self.file("swm/archive_konvertert.siard")
        self.file("swm/archive_premis.xml")
        self.file("swm/archive.sha256")
        flat = {p.name: d for p,d in swm_suggestions(db.parent)}
        tidy = {p.name: d for p,d in swm_suggestions(db.parent, organized=True)}
        self.assertEqual(flat["validation.txt"], REPO + "/dbptk/validation.txt")
        self.assertEqual(tidy["description.txt"], "descriptive_metadata/description.txt")
        self.assertEqual(tidy["report.pdf"], REPO + "/swm/depotrapporter/nested/report.pdf")
        self.assertEqual(tidy["archive_premis.xml"], REPO + "/swm/archive_premis.xml")
        self.assertEqual(flat["archive.sha256"], "administrative_metadata/archive.sha256")
        self.assertEqual(tidy["archive_konvertert.siard"], "content/archive_konvertert.siard")

    def test_legacy_draft_without_roles(self):
        self.plan.add_file(self.file("source/original.siard"), "content/original.siard")
        path = self.root / "draft.json"
        self.plan.save(path, {}, "")
        data = json.loads(path.read_text())
        for entry in data["entries"]:
            entry.pop("role")
        path.write_text(json.dumps(data))
        plan, _, _ = PackagePlan.load(path)
        self.assertEqual(plan.entries["content/original.siard"].role, "")
        with self.assertRaises(ValueError):
            plan.set_role("content", "Arkivversjon")

    def test_receipt_snapshot_and_transfer_are_explicit_and_preserved(self):
        def row(n, kind, **data):
            return {"event_id": str(n), "kind": kind,
                    "data": {"receipt_number": "E-SYNTHETIC", **data}}
        rows = [row(1, "ingest.receipt.created"), row(2, "ingest.external.reported", external_operation="antivirus"),
                row(3, "ingest.extraction.created", extraction_id="SYNTHETIC")]
        raw = ("\n".join(map(json.dumps, rows)) + "\n").encode()
        log = self.file("extraction/repository_operations/ingest.events.jsonl", raw)
        self.file("extraction/repository_operations/depot-log.txt", b"preserved")
        attempts = self.root / "extraction/custom_work/transfers"
        attempt = "attempt-123"
        self.file("extraction/custom_work/transfers/" + attempt + "/sammendrag.json",
                  json.dumps({"attempt_id":"123", "transfer_id":"transfer-1", "status":"verified"}).encode())
        self.file("extraction/custom_work/transfers/" + attempt + "/kopilogg.jsonl", b"original log")
        self.file("extraction/wf/logs/other-job-sensitive.txt")
        pairs, notes, stamps = evidence_suggestions(self.root / "extraction")
        self.assertEqual(len(pairs), 4)
        self.assertIn("Ekstern opplysning: antivirus", " ".join(notes))
        self.assertNotIn("other-job-sensitive", " ".join(str(p) for p,d in pairs))
        self.assertEqual(len(self.plan.entries), 4)  # never implicit
        self.assertEqual(len(stamps), 4)
        self.plan.add_files(pairs, origin="DWM-evidens (valgt)")
        self.assertEqual(Path(self.plan.entries[REPO + "/dwm/ingest/ingest.events.jsonl"].source).read_bytes(), raw)
        self.assertEqual(log.read_bytes(), raw)
        # A raw receipt ledger spanning multiple extractions cannot be offered.
        log.write_bytes(raw + (json.dumps(row(4, "ingest.extraction.created", extraction_id="OTHER")) + "\n").encode())
        with self.assertRaisesRegex(ValueError, "avgrenset"):
            evidence_suggestions(self.root / "extraction")

    def test_transfer_manifest_mismatch_not_silenced(self):
        manifest = self.file("transfer/manifest.jsonl", b"manifest")
        self.file("transfer/attempt-123/kopilogg.jsonl")
        summary = {"attempt_id":"123", "transfer_id":"test", "status":"verified",
                   "manifest_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest()}
        self.file("transfer/attempt-123/sammendrag.json", json.dumps(summary).encode())
        pairs, _, _ = evidence_suggestions(manifest.parent)
        self.assertIn(REPO + "/dwm/transfer/test/manifest.jsonl", [d for p,d in pairs])
        manifest.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Manifestavvik"):
            evidence_suggestions(manifest.parent)


class QtTests(unittest.TestCase):
    def test_shadowed_qt_window_method_and_package_tree(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from PySide6.QtCore import Qt, QTimer, QMimeData, QUrl, QPointF
            from PySide6.QtWidgets import QApplication, QWidget, QDialog, QMessageBox
        except ImportError:
            self.skipTest("Native Qt dependency unavailable")
        from gui_qt.dialog_ownership_v032_a21 import install_dialog_ownership
        from gui_qt.window_layout_v030_a17 import exec_owned
        from gui_qt.dias_package_v033_a1 import DiasPackageDialog
        app = QApplication.instance() or QApplication([])
        ownership = install_dialog_ownership(app)
        parent = QWidget()
        parent.show()
        caller = QWidget(parent)
        caller.window = parent  # exact class of collision observed in production
        caller.show()
        child = QDialog(caller)
        try:
            app.processEvents()
            self.assertIs(ownership.choose_owner(child), parent)
            QTimer.singleShot(10, child.accept)
            self.assertEqual(exec_owned(child), QDialog.DialogCode.Accepted)
            dialog = DiasPackageDialog(caller)
            try:
                self.assertTrue(dialog.windowFlags() & Qt.WindowType.WindowMaximizeButtonHint)
                self.assertTrue(dialog.tree.acceptDrops())
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp) / "content"
                    (root / "nested").mkdir(parents=True)
                    (root / "nested" / "a.txt").write_text("data")
                    mime = QMimeData()
                    mime.setUrls([QUrl.fromLocalFile(str(root))])
                    class Event:
                        def mimeData(self):
                            return mime
                        def position(self):
                            return QPointF(0, 0)
                        def setDropAction(self, action):
                            self.action = action
                        def accept(self):
                            self.accepted = True
                    event = Event()
                    self.assertEqual([Path(value) for value in dialog.tree._paths(event)], [root])
                    from unittest.mock import patch
                    with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
                        dialog.tree.dropEvent(event)
                    self.assertTrue(event.accepted)
                    self.assertEqual(event.action, Qt.DropAction.CopyAction)
                    self.assertIn("content/nested/a.txt", dialog.plan.entries)
                    dialog._expand_all()
                    content = next(dialog.tree.topLevelItem(i) for i in range(dialog.tree.topLevelItemCount())
                                   if dialog.tree.topLevelItem(i).text(0) == "content/")
                    self.assertEqual(content.child(0).child(0).text(0), "a.txt")
                    dialog.tree.collapseAll()
                    self.assertFalse(content.isExpanded())
            finally:
                dialog.close()
                dialog.deleteLater()
        finally:
            child.close()
            parent.close()
            parent.deleteLater()
            app.processEvents()


if __name__ == "__main__":
    unittest.main()
