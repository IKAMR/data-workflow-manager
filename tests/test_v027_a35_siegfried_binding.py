"""A35 regression: DWM execution ID is not the Siegfried evidence ID."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.siegfried_binding_v027_a35 import (
    A140, SiegfriedBindingError, resolve_binding, verify_canonical_binding,
)


class A35SiegfriedBindingTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.dwm = '20261126T120529Z-1d5839dd'
        self.sf = '20261126T120529Z-552e7b7014'
        self.uid = '00000000-0000-4000-8000-000000000001'
        self.jid = 'JOB-001'
        self.source = 'I:/test/content'
        self.folder = 'external_evidence/siegfried/' + self.sf + '/'
        self.put('job.json', {'job_uid': self.uid, 'job': {'job_uid': self.uid,
                 'job_id': self.jid, 'source_extraction': self.source}})
        self.log_path = 'run_logs/' + self.jid + '/' + self.dwm + '.json'
        self.put(self.log_path, {'run_id': self.dwm, 'job_uid': self.uid,
                 'job_id': self.jid, 'run_kind': 'subjob', 'operation_id': A140,
                 'status': 'finished'})
        self.row = {'run_id': self.dwm, 'job_id': self.jid, 'job_uid': self.uid,
                    'source_root': self.source, 'operation_id': A140, 'ok': True,
                    'data': {'evidence_type': 'dwm_siegfried_pronom_identification',
                             'run_id': self.sf, 'files_total': 2}}
        self.put_raw(self.row)
        inv = b'{"path":"DOKUMENTER/a.pdf"}\n{"path":"DOKUMENTER/b.pdf"}\n'
        self.write(self.folder + 'file_inventory.jsonl', inv)
        self.manifest = {'file_type': 'dwm-siegfried-run', 'job_id': self.jid,
                         'job_uid': self.uid, 'source_root': self.source,
                         'run_id': self.sf, 'files_total': 2, 'source_scope': 'DOKUMENTER',
                         'inventory_sha256': sha256(inv).hexdigest()}
        self.stat = {'run_id': self.sf, 'files_total': 2, 'source_scope': 'DOKUMENTER'}
        self.put(self.folder + 'manifest.json', self.manifest)
        self.put(self.folder + 'pronom_statistics.json', self.stat)

    def write(self, rel, content):
        path = self.work / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def put(self, rel, doc):
        return self.write(rel, json.dumps(doc).encode('utf-8'))

    def put_raw(self, *rows):
        self.write('wf/results/raw-results.jsonl',
                   b''.join(json.dumps(row).encode('utf-8') + b'\n' for row in rows))

    def canonical(self):
        manifest = self.folder + 'manifest.json'
        stats = self.folder + 'pronom_statistics.json'
        return {'manifest': manifest, 'file': stats,
                'manifest_sha256': sha256((self.work / manifest).read_bytes()).hexdigest(),
                'sha256': sha256((self.work / stats).read_bytes()).hexdigest()}

    def test_distinct_ids_and_document_inventory_are_verified(self):
        result = resolve_binding(self.work, self.dwm, verify_inventory=True)
        self.assertEqual((result.dwm_run_id, result.evidence_run_id, result.files_total),
                         (self.dwm, self.sf, 2))
        self.assertEqual(verify_canonical_binding(self.work, self.dwm, self.canonical()), result)

    def test_old_broad_scope_is_not_reused(self):
        self.manifest['source_scope'] = 'Hele uttrekksmappen (DOKUMENT finnes ikke)'
        self.stat['source_scope'] = self.manifest['source_scope']
        self.put(self.folder + 'manifest.json', self.manifest)
        self.put(self.folder + 'pronom_statistics.json', self.stat)
        with self.assertRaisesRegex(SiegfriedBindingError, 'Ny A140'):
            resolve_binding(self.work, self.dwm)

    def test_unknown_scope_is_not_reused(self):
        self.manifest.pop('source_scope')
        self.put(self.folder + 'manifest.json', self.manifest)
        with self.assertRaises(SiegfriedBindingError):
            resolve_binding(self.work, self.dwm)

    def test_same_timestamp_does_not_prove_binding(self):
        self.put_raw(dict(self.row, run_id='20261126T120529Z-aaaaaaaa'))
        with self.assertRaisesRegex(SiegfriedBindingError, 'entydig'):
            resolve_binding(self.work, self.dwm)

    def test_conflicting_raw_result_is_rejected(self):
        another = dict(self.row, data=dict(self.row['data'], run_id='20261126T120529Z-aaaaaaaaaa'))
        self.put_raw(self.row, another)
        with self.assertRaisesRegex(SiegfriedBindingError, 'entydig'):
            resolve_binding(self.work, self.dwm)

    def test_foreign_source_is_rejected(self):
        self.put_raw(dict(self.row, source_root='I:/other'))
        with self.assertRaises(SiegfriedBindingError):
            resolve_binding(self.work, self.dwm)

    def test_wrong_canonical_reference_is_rejected_even_with_own_hash(self):
        source = self.canonical()
        other = self.put('other.json', self.stat)
        source['file'] = 'other.json'
        source['sha256'] = sha256(other.read_bytes()).hexdigest()
        with self.assertRaises(SiegfriedBindingError):
            verify_canonical_binding(self.work, self.dwm, source)

    def test_changed_canonical_hash_is_rejected(self):
        source = self.canonical()
        self.put(self.folder + 'pronom_statistics.json', dict(self.stat, changed=True))
        with self.assertRaisesRegex(SiegfriedBindingError, 'SHA-256'):
            verify_canonical_binding(self.work, self.dwm, source)

    def test_hash_valid_inventory_with_non_document_file_is_rejected(self):
        inv = b'{"path":"DOKUMENTER/a.pdf"}\n{"path":"arkivstruktur.xml"}\n'
        self.write(self.folder + 'file_inventory.jsonl', inv)
        self.manifest['inventory_sha256'] = sha256(inv).hexdigest()
        self.put(self.folder + 'manifest.json', self.manifest)
        with self.assertRaises(ValueError):
            resolve_binding(self.work, self.dwm, verify_inventory=True)

    def test_inventory_hash_and_count_are_checked(self):
        self.write(self.folder + 'file_inventory.jsonl', b'{"path":"DOKUMENTER/a.pdf"}\n')
        with self.assertRaisesRegex(SiegfriedBindingError, 'SHA-256'):
            resolve_binding(self.work, self.dwm, verify_inventory=True)

    def test_unfinished_dwm_run_is_not_reused(self):
        log = json.loads((self.work / self.log_path).read_text())
        self.put(self.log_path, dict(log, status='failed'))
        with self.assertRaises(SiegfriedBindingError):
            resolve_binding(self.work, self.dwm)


if __name__ == '__main__':
    unittest.main()
