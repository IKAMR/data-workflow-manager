"""Report cleanup must not discard a verified result or mask real failures."""
from io import BytesIO
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory, mkdtemp
from unittest import TestCase
from unittest.mock import Mock, patch
from zipfile import ZipFile

from noark5_workflow.reporting import report_cleanup_v032_a23 as cleanup
from noark5_workflow.reporting import report_odt_v032_a8 as odt
from noark5_workflow.reporting import report_process_v030_a23 as process
from test_v030_a26_atomic_publish import windows_error
import test_v032_a20_content_reports as unified


class CleanupFixture:
    def setup_cleanup(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.journal = self.root / 'journal'
        self.journal.mkdir()
        for p in (patch.object(cleanup, '_ledger', return_value=self.journal),
                  patch.object(cleanup, 'schedule_cleanup_retry'),
                  patch.object(cleanup, 'sleep'),
                  patch.object(cleanup, '_PENDING', {})):
            p.start()
            self.addCleanup(p.stop)

    def private(self, prefix='dwm-odt-'):
        return Path(mkdtemp(prefix=prefix, dir=self.root))

    def locked(self, predicate, code=145):
        original = shutil.rmtree
        def fail(path, *args, **kwargs):
            if predicate(Path(path)):
                raise windows_error(code)
            return original(path, *args, **kwargs)
        return patch.object(cleanup.shutil, 'rmtree', side_effect=fail)

    @staticmethod
    def writer(args, **kwargs):
        out = Path(args[args.index('--outdir') + 1]) / 'report.odt'
        with ZipFile(out, 'w') as z:
            z.writestr('mimetype', 'application/vnd.oasis.opendocument.text')
            z.writestr('content.xml', '<document/>')
        proc = Mock(returncode=0)
        proc.poll.return_value = 0
        return proc


class CleanupTests(CleanupFixture, TestCase):
    def setUp(self):
        self.setup_cleanup()

    def test_retry_windows_errors(self):
        for code in (5, 32, 33, 145):
            with self.subTest(code=code):
                path = self.private()
                original = shutil.rmtree
                attempts = []
                def remove(p):
                    attempts.append(p)
                    if len(attempts) == 1:
                        raise windows_error(code)
                    original(p)
                with patch.object(cleanup.shutil, 'rmtree', side_effect=remove):
                    self.assertTrue(cleanup.dispose_private_tree(path))
                self.assertEqual(len(attempts), 2)
                self.assertFalse(path.exists())

    def test_persistent_lock_journal_and_restart(self):
        path = self.private()
        unrelated = self.private()
        with self.locked(lambda p: p == path):
            self.assertFalse(cleanup.dispose_private_tree(path))
            self.assertTrue(path.exists())
            self.assertEqual(len(list(self.journal.glob('*.json'))), 1)
        cleanup._PENDING.clear()
        self.assertEqual(cleanup.retry_pending_cleanup(), 0)
        self.assertFalse(path.exists())
        self.assertTrue(unrelated.exists())
        self.assertFalse(list(self.journal.glob('*.json')))

    def test_replaced_directory_and_unrelated_report_preserved(self):
        path = self.private()
        with self.locked(lambda p: p == path):
            self.assertFalse(cleanup.dispose_private_tree(path))
        path.rename(self.root / 'old')
        path.mkdir()
        (path / 'keep').write_bytes(b'new')
        report = self.root / 'report'
        report.mkdir()
        self.assertFalse(cleanup.dispose_private_tree(report))
        cleanup._PENDING.clear()
        self.assertEqual(cleanup.retry_pending_cleanup(), 0)
        self.assertEqual((path / 'keep').read_bytes(), b'new')
        self.assertTrue(report.exists())

    def test_valid_odt_survives_persistent_cleanup_failure(self):
        with patch.object(odt, 'libreoffice_executable', return_value='fake-writer'), \
             patch.object(odt.subprocess, 'Popen', side_effect=self.writer), \
             patch.object(odt.time, 'sleep'), \
             self.locked(lambda p: p.name.startswith('dwm-odt-')):
            data = odt.odt_bytes(b'docx', private_parent=self.root)
        with ZipFile(BytesIO(data)) as z:
            self.assertIsNone(z.testzip())
            self.assertIn('content.xml', z.namelist())
        self.assertEqual(len(list(self.journal.glob('*.json'))), 1)
        self.assertEqual(cleanup.retry_pending_cleanup(), 0)

    def test_converter_failure_not_masked_by_cleanup(self):
        proc = Mock(returncode=7)
        proc.poll.return_value = 7
        with patch.object(odt, 'libreoffice_executable', return_value='fake-writer'), \
             patch.object(odt.subprocess, 'Popen', return_value=proc), \
             self.locked(lambda p: p.name.startswith('dwm-odt-')):
            with self.assertRaisesRegex(RuntimeError, 'ikke generere ODT'):
                odt.odt_bytes(b'docx', private_parent=self.root)
        self.assertEqual(cleanup.retry_pending_cleanup(), 0)


class PublicationTests(CleanupFixture, TestCase):
    def setUp(self):
        unified.UnifiedTests.setUp(self)
        self.setup_cleanup()

    note = unified.UnifiedTests.note
    prepare = unified.UnifiedTests.prepare

    def test_exact_preview_and_publication_survive_locked_private_trees(self):
        with patch.object(odt, 'libreoffice_executable', return_value='fake-writer'), \
             patch.object(odt.subprocess, 'Popen', side_effect=self.writer), \
             patch.object(odt.time, 'sleep'), \
             self.locked(lambda p: p.name.startswith(('dwm-odt-', '.dwm-a23-private-'))):
            p = self.prepare(formats=('odt',))
            self.assertTrue(p.cleanup_pending)
            p.verify()
            before = {s: (p.folder/s).read_bytes() for s in p.files}
            target = p.publish()
            self.assertTrue(p.published)
            self.assertTrue(p.cleanup_pending)
            self.assertTrue(p.stage.exists())
            self.assertEqual(before, {s: (target/s).read_bytes() for s in p.files})
        cleanup._PENDING.clear()
        self.assertEqual(cleanup.retry_pending_cleanup(), 0)
        self.assertFalse(p.stage.exists())
        self.assertEqual(before, {s: (target/s).read_bytes() for s in p.files})

    def test_generation_failure_not_masked_by_stage_cleanup(self):
        with patch.object(process.professional, 'export_professional_reports',
                          side_effect=ValueError('synthetic original')), \
             self.locked(lambda p: p.name.startswith('.dwm-a23-private-')):
            with self.assertRaisesRegex(ValueError, 'synthetic original'):
                self.prepare()
        self.assertEqual(cleanup.retry_pending_cleanup(), 0)
        self.assertFalse(self.f.target.exists())
