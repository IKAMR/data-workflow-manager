"""Regression tests for publishable reports and reference document metadata."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess
import sys
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from tests.run_tests import redact_local_user_paths

ROOT = Path(__file__).resolve().parents[1]


class PublicationPrivacyTests(unittest.TestCase):
    def test_local_paths_raw_escaped_spaced_and_posix(self):
        pairs = [
            (r'C:\Users\Example.Person\Temp\file.txt',
             r'C:\Users\<bruker>\Temp\file.txt'),
            (r"'C:\\\\Users\\\\EXAMPL~1.BRU\\\\Temp'", r"'C:\\\\Users\\\\<bruker>\\\\Temp'"),
            (r'C:\Brukere\Eksempel Person\Mappe\a.xml',
             r'C:\Brukere\<bruker>\Mappe\a.xml'),
            ('D:/Users/Åse.Eksempel/AppData/f.txt',
             'D:/Users/<bruker>/AppData/f.txt'),
            ('/home/example-user/work/data.xml', '/home/<bruker>/work/data.xml'),
            ('/Users/example-user', '/Users/<bruker>'),
        ]
        for before, after in pairs:
            with self.subTest(before=before):
                self.assertEqual(redact_local_user_paths(before), after)
                self.assertEqual(redact_local_user_paths(after), after)

    def test_preserve_non_home_paths_stats_test_status_and_errors(self):
        before = (
            "Ran 4 tests in 0.1s\nFAILED (failures=1, skipped=1)\n"
            "AssertionError: 8160 != 8161\n"
            "I:/arkiv-noark5/1500/uttrekk\n"
            "test_case ... skipped 'Missing permission'\n"
        )
        self.assertEqual(redact_local_user_paths(before), before)

    def test_report_sanitization_not_console_or_counts(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            test_dir = root / 'tests'
            test_dir.mkdir()
            for rel in ('version.py', 'tests/run_tests.py'):
                shutil.copyfile(ROOT / rel, root / rel)
            fixture = (
                "import unittest\n"
                "class Fixture(unittest.TestCase):\n"
                "    @unittest.skip(r'C:\\Users\\Example.Person\\Temp')\n"
                "    def test_skip(self): pass\n"
                "    def test_fail(self): self.fail(r'C:\\Users\\EXAMPL~1.BRU\\Temp')\n"
                "    def test_pass(self): pass\n"
            )
            (test_dir / 'test_fixture.py').write_text(fixture, encoding='utf-8')
            result = subprocess.run([sys.executable, str(test_dir / 'run_tests.py')],
                                    cwd=root, capture_output=True, text=True,
                                    encoding='utf-8', errors='replace', timeout=30,
                                    env={**os.environ, 'PYTHONUTF8': '1'})
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn('Example.Person', result.stdout)
            self.assertIn('EXAMPL~1.BRU', result.stdout)
            reports = root / 'docs/test-results'
            report = next(reports.glob('*.md')).read_text(encoding='utf-8')
            for account in ('Example.Person', 'EXAMPL~1.BRU'):
                self.assertNotIn(account, report)
            self.assertIn('<bruker>', report)
            self.assertIn('FAILED (failures=1, skipped=1)', report)
            self.assertIn('test_pass', report)
            self.assertEqual((reports / '.last-test-summary.txt').read_text(),
                             'TOTAL=3\nPASSED=1\nFAILED=1\nERRORS=0\nSKIPPED=1\n')

    def test_reference_documents_keep_structure_not_private_metadata(self):
        base = ROOT / 'docs/reference-material'
        with ZipFile(base / 'approval/godkjenningsbrev-utkast.docx') as archive:
            self.assertIsNone(archive.testzip())
            part = ET.fromstring(archive.read('customXml/item1.xml'))
            for tag in ('sdm_sdfid', 'Sdm_att', 'sakid', 'jpid', 'filUnique',
                        'filChecksumFørFlett', 'templateURI', 'Sas_ArkivSakID',
                        'Gid_GidKode'):
                fields = list(part.iter(tag))
                self.assertTrue(fields, tag)
                self.assertTrue(all(not (field.text or '').strip() for field in fields), tag)
            for row in part.findall('./body/TblVedlegg/table/row'):
                self.assertFalse((row.findall('cell')[1].text or '').strip())
            self.assertEqual(part.findtext('./body/Sbr_Navn'), 'Saksbehandler')
            self.assertIn('TEST_002', part.findtext('./body/Sdo_Tittel'))
            document = ET.fromstring(archive.read('word/document.xml'))
            self.assertTrue(any(e.tag.endswith('}dataBinding') for e in document.iter()))
        with ZipFile(base / 'checklists/sjekkliste.docx') as archive:
            self.assertIsNone(archive.testzip())
            rels = ET.fromstring(archive.read('word/_rels/document.xml.rels'))
            targets = [rel.get('Target') for rel in rels if rel.get('TargetMode') == 'External']
            self.assertIn('https://lovdata.no/dokument/NL/lov/2025-06-20-96', targets)
            self.assertFalse(any(t.lower().startswith('file:') for t in targets))


if __name__ == '__main__':
    unittest.main()
