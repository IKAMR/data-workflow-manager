"""Regression: explicit document scope, volatile directory stamps and fresh estimates."""
from __future__ import annotations

from collections import Counter
from pathlib import Path, PureWindowsPath
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from app import document_index_v027_a53 as docs
from app import run_planning_v027_a58 as plan
from app import resource_survey_v027_a59 as survey
from app.index_policy_v027_a54 import Limits
from app.run_profiles_v022_a8 import builtin_profiles
from noark5_workflow.core.atomic_publish_v030_a26 import publish_atomic


class DocumentInventoryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / 'source'
        self.root.mkdir()
        self.work = self.root.parent / 'work'; self.work.mkdir()
        self.folder = self.root / 'DOKUMENT'; self.folder.mkdir()
        self.sub = self.folder / 'nested'; self.sub.mkdir()
        self.empty = self.folder / 'empty'; self.empty.mkdir()
        self.file = self.folder / 'a.txt'; self.file.write_bytes(b'alpha')
        (self.sub / 'b.txt').write_bytes(b'beta')
        (self.root / 'arkivstruktur.xml').write_bytes(b'<arkiv/>')
        (self.root / 'outside.txt').write_bytes(b'outside document scope')
        ids = plan.index_choices(builtin_profiles()[0].operation_ids, metadata=True, documents=True)
        self.target = plan.Target('JOB-001', 'synthetic-id', 'Synthetic', str(self.root),
                                  str(self.work), 'Klar', 0, 0., ids)
        self.scope = survey.Scope(None, (self.target,), 0, None, survey.CONDITIONAL)
        self.raw_signature = docs.access._signature

    def noisy(self, path, field=1, change=None):
        """Deterministic stat discrepancy; independent no-follow identity is real."""
        if path != self.folder:
            return self.raw_signature(path)
        self.hits += 1
        if self.hits == 2 and change:
            change()
        sig = list(self.raw_signature(path))
        if self.hits > 1:
            sig[field] += self.hits
        return tuple(sig)

    def test_stable_observed_inventory_matches_actual_index_plan(self):
        plain, folder, digest = docs.scan_inventory(self.root)
        proof = []; notices = []; measurements = []
        seen = []
        original_scandir = os.scandir
        def scan(path):
            seen.append(Path(path)); return original_scandir(path)
        # Explicitly model the stable-stat path even on a volatile volume.
        stamps = {p:self.raw_signature(p) for p in (self.folder, self.sub, self.empty)}
        def stable(path):
            return stamps[path] if path in stamps else self.raw_signature(path)
        with patch.object(docs.os, 'scandir', side_effect=scan), \
             patch.object(docs.access, '_signature', side_effect=stable):
            observed = docs.scan_inventory(self.root, observe=lambda *row: proof.append(row),
                                            measure=lambda *row: measurements.append(row), notice=notices.append)
        self.assertEqual(observed, (plain, folder, digest))
        self.assertEqual({e.relative for e in plain}, {'DOKUMENT/a.txt', 'DOKUMENT/nested/b.txt'})
        self.assertEqual(measurements[-1], (2, 9, 4))
        self.assertFalse(notices)
        self.assertEqual(Counter(seen)[self.folder], 1)
        self.assertEqual(Counter(seen)[self.sub], 1)
        self.assertEqual(Counter(seen)[self.empty], 1)
        self.assertIn(('DOKUMENT/empty', stamps[self.empty]), proof)
        self.assertEqual(plain[0].signature, self.raw_signature(self.file))

    def test_noisy_directory_stat_is_rechecked_not_counted_twice(self):
        self.hits = 0; proof = []; notes = []; measurements = []
        plain = docs.scan_inventory(self.root)
        with patch.object(docs.access, '_signature', side_effect=self.noisy):
            observed = docs.scan_inventory(self.root, observe=lambda *row: proof.append(row),
                                            measure=lambda *row: measurements.append(row), notice=notes.append)
        self.assertEqual(observed, plain)
        self.assertEqual(measurements[-1], (2, 9, 4))
        self.assertIn(('DOKUMENT', None), proof)
        self.assertEqual(len(notes), 1)
        self.assertIn('mtime', notes[0]); self.assertIn('ikke gjenbrukes', notes[0])

    def test_raw_volume_and_file_id_variation_requires_independent_identity(self):
        for field, label in ((0, 'størrelse'), (2, 'volum-ID'), (3, 'fil-ID'), (4, 'ctime')):
            with self.subTest(field=field):
                self.hits = 0; notes = []
                with patch.object(docs.access, '_signature', side_effect=lambda path: self.noisy(path, field)):
                    entries, _, _ = docs.scan_inventory(self.root, observe=lambda *_: None, notice=notes.append)
                self.assertEqual(len(entries), 2)
                self.assertIn(label, notes[0])

    def test_manual_noisy_inventory_is_fresh_only_and_metadata_still_reusable(self):
        self.hits = 0
        with patch.object(docs.access, '_signature', side_effect=self.noisy):
            result = survey.survey(self.scope, (self.target,), manual=True)
        record = result.records[0]
        self.assertTrue(record.metadata_complete and record.documents_complete)
        self.assertEqual((record.inventory.files, record.inventory.file_bytes), (2, 9))
        self.assertIn('Ferskt anslag', record.inventory.document_notice)
        self.assertIn('Ferskt anslag', plan.format_inventory(record.inventory))
        self.assertEqual(survey.missing_phases((self.target,), {self.target.job_id:self.target.operations},
                                               {self.target.job_id:record.inventory}), ())
        self.assertIsNone(survey.reusable(self.scope, (self.target,), result.manual))
        cached = survey.reusable(self.scope, (self.target,), result.manual, require_documents=False)
        self.assertIsNotNone(cached); self.assertTrue(cached[0].metadata_complete)
        self.assertFalse(cached[0].documents_complete); self.assertFalse(cached[0].inventory.document_notice)
        self.assertFalse(tuple(self.work.iterdir()))

    def test_real_addition_during_recheck_blocks(self):
        self.hits = 0
        def add(): (self.folder / 'new.txt').write_bytes(b'new')
        with patch.object(docs.access, '_signature', side_effect=lambda path: self.noisy(path, change=add)):
            row = survey.survey(self.scope, (self.target,)).records[0]
        self.assertTrue(row.metadata_complete); self.assertFalse(row.documents_complete)
        self.assertIn('Dokumentinventar endret', row.inventory.document_error)
        self.assertEqual(row.inventory.file_bytes, 0)

    def test_real_removal_during_recheck_blocks(self):
        self.hits = 0
        with patch.object(docs.access, '_signature', side_effect=lambda path: self.noisy(path, change=self.file.unlink)):
            with self.assertRaisesRegex(docs.IndexError, 'Dokumentinventar endret'):
                docs.scan_inventory(self.root, observe=lambda *_: None)

    def test_file_edit_same_name_and_size_during_recheck_blocks(self):
        self.hits = 0
        def change():
            before = self.file.stat()
            self.file.write_bytes(b'omega')
            os.utime(self.file, ns=(before.st_atime_ns, before.st_mtime_ns + 2_000_000_000))
        with patch.object(docs.access, '_signature', side_effect=lambda path: self.noisy(path, change=change)):
            with self.assertRaisesRegex(docs.IndexError, 'Dokumentinventar endret'):
                docs.scan_inventory(self.root, observe=lambda *_: None)

    def test_directory_replacement_blocks_even_with_same_names(self):
        self.hits = 0
        def replace_dir():
            # Windows scanners/AV can briefly lock the test directory.
            # Retry only transient rename errors; never bypass the mutation.
            publish_atomic(self.folder, self.root.parent / 'retired', replace_existing=False)
            self.folder.mkdir(); self.file.write_bytes(b'alpha')
            self.sub.mkdir(); (self.sub / 'b.txt').write_bytes(b'beta'); self.empty.mkdir()
        with patch.object(docs.access, '_signature', side_effect=lambda path: self.noisy(path, change=replace_dir)):
            with self.assertRaisesRegex(docs.IndexError, 'fysiske identitet'):
                docs.scan_inventory(self.root, observe=lambda *_: None)

    def test_unknown_directory_identity_cannot_authorize_noisy_estimate(self):
        self.hits = 0
        original = docs._directory_identity
        def no_id(path):
            dev, ino = original(path)
            return (dev, 0) if path == self.folder else (dev, ino)
        with patch.object(docs, '_directory_identity', side_effect=no_id), \
             patch.object(docs.access, '_signature', side_effect=self.noisy):
            with self.assertRaisesRegex(docs.IndexError, 'identitet er endret eller ukjent'):
                docs.scan_inventory(self.root, observe=lambda *_: None)

    def test_cancel_in_recheck_stops_without_completed_document_phase(self):
        self.hits = 0; stopped = [False]
        def progress(message):
            if 'ustabil mappesignatur' in message: stopped[0] = True
        with patch.object(docs.access, '_signature', side_effect=self.noisy):
            with self.assertRaises(docs.Paused):
                docs.scan_inventory(self.root, observe=lambda *_: None, progress=progress,
                                    cancelled=lambda: stopped[0])

    def test_entry_and_depth_limits_not_relaxed(self):
        with patch.object(docs, 'MAX_ENTRIES', 3):
            with self.assertRaisesRegex(docs.IndexError, 'oppføringsgrense'):
                docs.scan_inventory(self.root, observe=lambda *_: None)
        child = self.sub / 'deeper'; child.mkdir(); (child / 'c.txt').write_bytes(b'outside depth')
        entries, _, _ = docs.scan_inventory(self.root, limits=Limits(depth=1), observe=lambda *_: None)
        self.assertTrue(any(e.relative.endswith('/deeper') and e.blocked for e in entries))
        self.assertFalse(any(e.relative.endswith('/c.txt') for e in entries))

    def test_real_link_is_excluded_and_no_signature_read_of_target(self):
        outside = self.root.parent / 'outside'; outside.mkdir(); (outside / 'foreign.txt').write_bytes(b'outside')
        link = self.folder / 'link'
        try:
            link.symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest('Creating symlinks not permitted')
        reads = []
        def stamp(path): reads.append(path); return self.raw_signature(path)
        with patch.object(docs.access, '_signature', side_effect=stamp):
            entries, _, _ = docs.scan_inventory(self.root, observe=lambda *_: None)
        self.assertTrue(any(e.relative == 'DOKUMENT/link' and e.blocked for e in entries))
        self.assertFalse(any('foreign.txt' in e.relative for e in entries))
        self.assertFalse(any(link in p.parents or outside in p.parents for p in reads))
        with self.assertRaisesRegex(docs.IndexError, 'Lenke/junction'):
            docs._inventory_directory(self.root, link)

    def test_unrelated_resolved_path_rejected_even_same_basename(self):
        outside = self.root.parent / 'foreign'; outside.mkdir(); foreign = outside / self.folder.name; foreign.mkdir()
        original = type(self.root).resolve
        def resolved(path, *args, **kwargs):
            return foreign if path == self.folder else original(path, *args, **kwargs)
        with patch.object(type(self.root), 'resolve', resolved):
            with self.assertRaisesRegex(docs.IndexError, 'utenfor valgt Source'):
                docs._inventory_directory(self.root, self.folder)

    def test_windows_alias_requires_same_root_and_each_component(self):
        root = PureWindowsPath(r'I:\source')
        directory = root / 'DOKUMENT' / 'nested'
        alias = PureWindowsPath(r'\\server\share\source')
        resolved = alias / 'DOKUMENT' / 'nested'
        ids = {root:(1,10), root/'DOKUMENT':(1,20), directory:(1,30),
               alias:(1,10), alias/'DOKUMENT':(1,20), resolved:(1,30)}
        with patch.object(PureWindowsPath, 'resolve', create=True, return_value=resolved), \
             patch.object(docs, '_directory_identity', side_effect=ids.__getitem__):
            self.assertEqual(docs._inventory_directory(root, directory), (1,30))
            ids[alias/'DOKUMENT'] = (1,99)
            with self.assertRaisesRegex(docs.IndexError, 'entydig til Source'):
                docs._inventory_directory(root, directory)
            ids[alias] = (1,0)
            with self.assertRaisesRegex(docs.IndexError, 'utenfor valgt Source'):
                docs._inventory_directory(root, directory)

    def test_folder_discovery_alias_is_anchored_without_relaxing_root(self):
        alias = self.root.parent / 'alternate-name' / self.folder.name
        valid = [(self.root, alias.parent), (self.folder, alias)]
        with patch.object(docs, 'document_root', return_value=alias), \
             patch.object(docs, '_same_directory', side_effect=lambda a,b: (a,b) in valid):
            entries, folder, _ = docs.scan_inventory(self.root)
        self.assertEqual(folder, self.folder)
        self.assertEqual(len(entries), 2)
        with patch.object(docs, 'document_root', return_value=alias), \
             patch.object(docs, '_same_directory', return_value=False):
            with self.assertRaisesRegex(docs.IndexError, 'kunne ikke knyttes'):
                docs.scan_inventory(self.root)

    @unittest.skipUnless(os.name == 'nt', 'Native Windows junction test')
    def test_native_windows_junction_is_never_scanned(self):
        outside = self.root.parent / 'foreign'; outside.mkdir(); (outside / 'foreign.txt').write_bytes(b'outside')
        link = self.folder / 'junction'
        result = subprocess.run(['cmd.exe', '/c', 'mklink', '/J', str(link), str(outside)], capture_output=True)
        if result.returncode != 0:
            self.skipTest('Cannot create junction on test volume')
        try:
            with self.assertRaises(docs.IndexError):
                docs._inventory_directory(self.root, link)
            # Python versions with Path.is_junction exclude it at enumeration.
            if hasattr(link, 'is_junction'):
                entries, _, _ = docs.scan_inventory(self.root, observe=lambda *_: None)
                self.assertTrue(any(e.relative == 'DOKUMENT/junction' and e.blocked for e in entries))
                self.assertFalse(any('foreign.txt' in e.relative for e in entries))
        finally:
            os.rmdir(link)


if __name__ == '__main__':
    unittest.main()
