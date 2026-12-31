"""Synthetic EPP regressions; no private demo data in Git."""
import ast
import hashlib
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from lxml import etree as E

from noark5_workflow.core.context import OperationContext
from noark5_workflow.operations.dias_epp import NS, SCHEMA_HASHES, validate_epp_package
from noark5_workflow.operations.dias_mets import read_meta_from_mets
from noark5_workflow.operations.dias_package import (
    DiasPackageOperation, create_standalone_package,
)
from noark5_workflow.sources.noark5_extraction import Noark5Extraction


class EppPackageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.content = self.root / "input" / "content"
        self.adm = self.content.parent / "administrative_metadata"
        self.desc = self.content.parent / "descriptive_metadata"
        self.out = self.root / "out"
        for p in [self.content, self.adm / "repository_operations", self.desc,
                  self.content / "external_lobs" / "tom"]:
            p.mkdir(parents=True, exist_ok=True)
        (self.content / "db.siard").write_bytes(b"synthetic SIARD bytes, not claimed valid SIARD")
        (self.content / "external_lobs" / "a & å.txt").write_bytes(b"lob")
        (self.adm / "repository_operations" / "report.txt").write_bytes(b"report")
        (self.desc / "description.txt").write_bytes(b"description")
        self.meta = {k: "Syntetisk & <test>" for k in (
            "label", "system", "system_version", "submission_agreement",
            "owner_org", "archivist_org", "submitter_org", "submitter_person",
            "producer_org", "producer_person", "producer_software", "creator", "preserver")}
        self.meta.update(archivist_type="SIARD", period_start="2000-01-01", period_end="2001-12-31")
        self.identity = {"_current_user_identity": {"user_id": "test-id", "username": "test-user",
                                                    "name": "test user", "email": "test@example.invalid"}}

    def create(self, **kwargs):
        return create_standalone_package(self.content, self.out, self.meta,
                    administrative_root=self.adm, descriptive_root=self.desc,
                    settings=self.identity, **kwargs)

    def snapshot(self):
        return {p.relative_to(self.content.parent).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in self.content.parent.rglob("*") if p.is_file()}

    def test_et_producer_profile_and_all_payload_unchanged(self):
        before = self.snapshot()
        result = self.create()
        self.assertEqual(before, self.snapshot())
        aic = Path(result["aic_path"])
        v = result["verification"]
        ip = v["ip_uuid"]
        self.assertFalse(v["epp_ingest_verified"])
        self.assertEqual(v["tar_files"], len(before) + 5)
        self.assertEqual(v["mets_files"], len(before) + 4)
        self.assertEqual(v["premis_files"], len(before) + 3)
        self.assertEqual(v, validate_epp_package(aic))
        info = E.parse(str(aic / "info.xml"))
        self.assertEqual(info.xpath("string(//m:FLocat/@x:href)", namespaces=NS), "file:" + ip + ".tar")
        self.assertEqual(len(info.xpath("//m:agent", namespaces=NS)), 12)
        self.assertEqual(read_meta_from_mets(aic / "info.xml")["label"], self.meta["label"])
        log = E.parse(str(aic / ip / "log.xml"))
        self.assertEqual(log.xpath("string(//p:objectIdentifierValue)", namespaces=NS), ip)
        self.assertEqual(log.xpath("string(//p:significantProperties[p:significantPropertiesType='aic_object']/p:significantPropertiesValue)", namespaces=NS), aic.name)
        self.assertEqual(log.xpath("string(//p:linkingAgentIdentifierValue)", namespaces=NS), "test-user")
        self.assertEqual(log.xpath("string(//p:eventType)", namespaces=NS), "20000")
        with tarfile.open(aic / ip / "content" / (ip+".tar"), "r:") as tar:
            names = tar.getnames()
            self.assertEqual(len(names), len(set(names)))
            self.assertIn(ip + "/content/external_lobs/tom", names)
            for k, sha in before.items():
                self.assertEqual(hashlib.sha256(tar.extractfile(ip + "/" + k).read()).hexdigest(), sha)
            for rel in ("mets.xsd", "administrative_metadata/DIAS_PREMIS.xsd"):
                self.assertEqual(hashlib.sha256(tar.extractfile(ip+"/"+rel).read()).hexdigest(),
                                 SCHEMA_HASHES[Path(rel).name])

    def test_independent_fresh_uuids_and_no_source_writes(self):
        before = self.snapshot()
        first, second = self.create(), self.create()
        self.assertNotEqual(first["verification"]["ip_uuid"], second["verification"]["ip_uuid"])
        self.assertNotEqual(first["aic_path"], second["aic_path"])
        self.assertEqual(before, self.snapshot())

    def test_reserved_schema_and_premis_not_overwritten(self):
        for name in ("DIAS_PREMIS.xsd", "premis.xml"):
            with self.subTest(name=name):
                path = self.adm / name
                path.write_bytes(b"old source")
                with self.assertRaisesRegex(ValueError, "kolliderer"):
                    self.create()
                self.assertEqual(path.read_bytes(), b"old source")
                path.unlink()
        self.assertFalse(self.out.exists())

    def test_nested_output_rejected_before_mkdir(self):
        self.out = self.adm / "out"
        with self.assertRaisesRegex(ValueError, "kildemappe"):
            self.create()
        self.assertFalse(self.out.exists())

    def test_cancel_and_corruption_publish_nothing(self):
        with self.assertRaisesRegex(RuntimeError, "avbrutt"):
            self.create(cancelled=lambda: True)
        with patch("noark5_workflow.operations.dias_epp.validate_epp_package",
                   side_effect=ValueError("injected validation failure")):
            with self.assertRaisesRegex(ValueError, "injected"):
                self.create()
        self.assertEqual(list(self.out.iterdir()), [])

    def test_source_change_between_hash_and_tar_is_rejected(self):
        changed = False
        def progress(fraction, message):
            nonlocal changed
            if fraction >= 0.30 and not changed:
                changed = True
                (self.content / "db.siard").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "METS-sjekksum"):
            self.create(progress=progress)
        self.assertTrue(changed)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_post_pack_tampering_rejected(self):
        result = self.create()
        aic = Path(result["aic_path"])
        ip = result["verification"]["ip_uuid"]
        log = aic / ip / "log.xml"
        log.write_bytes(log.read_bytes().replace(aic.name.encode(), ip.encode()))
        with self.assertRaisesRegex(ValueError, "AIC/SIP"):
            validate_epp_package(aic)

    def test_period_and_missing_metadata_rejected(self):
        self.meta["period_end"] = "1999-12-31"
        with self.assertRaisesRegex(ValueError, "før start"):
            self.create()
        self.meta["period_end"] = "2001-12-31"
        self.meta["producer_software"] = ""
        with self.assertRaisesRegex(ValueError, "producer_software"):
            self.create()

    def test_source_alias_link_is_rejected(self):
        try:
            (self.content / "link.txt").symlink_to(self.adm / "repository_operations" / "report.txt")
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable")
        with self.assertRaisesRegex(ValueError, "lenke"):
            self.create()

    def test_existing_noark_job_uses_same_engine(self):
        (self.content / "arkivstruktur.xml").write_bytes(b"<arkiv/>")
        op = DiasPackageOperation()
        op.configure({**self.meta, "archivist_type": "NOARK-5", "output_dir": str(self.out)})
        ctx = OperationContext(extraction_root=self.content, source=Noark5Extraction.detect(self.content),
                               settings=self.identity)
        self.assertTrue(op.can_run(ctx)[0])
        result = op.run(ctx)
        self.assertTrue(result.ok, result.message)
        self.assertEqual(result.data["verification"], validate_epp_package(result.data["aic_path"]))


class EppGuiRoutingTests(unittest.TestCase):
    def test_standalone_routed_before_active_job_requirement(self):
        root = Path(__file__).resolve().parents[1]
        text = (root / "gui_qt/reporting_preservation_v020_a4.py").read_text(encoding="utf8")
        self.assertIn("('reporting', 'preservation', 'standalone')", text)
        self.assertLess(text.index("if action == 'standalone':"), text.index("if not self._snapshot"))
        gui = (root / "gui_qt/dias_package_v033_a1.py").read_text(encoding="utf8")
        self.assertNotIn("_active_id", gui)
        self.assertNotIn("job_details(", gui)
        ast.parse(gui)


if __name__ == "__main__":
    unittest.main()
