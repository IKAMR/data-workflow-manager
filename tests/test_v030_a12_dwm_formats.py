"""DWM supplementary classifications are separate, versioned and source-bound."""
import json
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
import unittest

from app.dwm_format_registry_v030_a12 import (
    EXAMPLE, LEDGER, append_definition, classify, latest_definitions,
    read_registry, rule_matches, view_unknown,
)
from app.noark5_document_workbench_v027_a6 import build_document_index
from app.noark5_format_overview_v027_a7 import copy_with_history, copy_totals
import test_v027_a6_document_workbench as fixture


class DwmFormatTests(unittest.TestCase):
    def setUp(self):
        self.write_run = fixture.DocumentTest.write_run.__get__(self)
        fixture.DocumentTest.setUp(self)
        self.rel = 'DOKUMENT/sub/mail.html'
        self.payload = b'<FONT>Fra: someone<BR>Dato: 2020<BR>Til: someone<BR>Tittel: hello<BR><html><body>Mail</body></html>'
        self.rows[3] = (self.rel, self.payload, [], '')
        self.write_run()
        self.meta = build_document_index(self.snapshot)
        self.registry = [EXAMPLE]
        self.ledger = self.work / 'noark5_evidence' / LEDGER

    def test_default_rule_and_version(self):
        self.assertTrue(rule_matches(EXAMPLE, self.rel, self.payload))
        self.assertFalse(rule_matches(EXAMPLE, self.rel, b'<html><body>no header</body></html>'))
        self.assertFalse(rule_matches(EXAMPLE, 'mail.txt', self.payload))
        self.assertFalse(rule_matches({**EXAMPLE, 'markers': []}, self.rel, self.payload))
        values = append_definition(self.registry, {**EXAMPLE, 'name': 'New'})
        self.assertEqual(latest_definitions(values)[0]['version'], 2)
        self.assertEqual(values[0]['name'], EXAMPLE['name'])

    def test_rule_keeps_original_evidence_and_files_unchanged(self):
        raw = self.run_dir / 'siegfried_files.jsonl'
        index = self.work / self.meta['index_relative_path']
        before = (raw.read_bytes(), index.read_bytes(), (self.source / self.rel).read_bytes())
        self.assertEqual(view_unknown(self.snapshot, self.meta)['groups'], {'': 1})
        out = classify(self.snapshot, self.meta, registry=self.registry, actor='tester')
        self.assertEqual(out['assigned'], 1)
        row = view_unknown(self.snapshot, self.meta, group='tmp/001')['rows'][0]
        self.assertEqual(row['reference_puid'], 'fmt/96')
        self.assertEqual(row['source_sha'], sha256(self.payload).hexdigest())
        self.assertEqual(row['method'], 'rule')
        self.assertEqual(before, (raw.read_bytes(), index.read_bytes(), (self.source / self.rel).read_bytes()))
        self.assertEqual(self.meta['by_puid']['__unidentified__'], 1)
        with closing(sqlite3.connect(self.ledger)) as conn:
            self.assertEqual(conn.execute('SELECT original_puid, version, actor FROM assignments').fetchall(),
                             [('__unidentified__', 1, 'tester')])

    def test_manual_classification_preserved_on_rule_run_and_versions_retained(self):
        classify(self.snapshot, self.meta, registry=self.registry, selected=[self.rel],
                 format_id='tmp/001', actor='tester', note='Inspectert i nettleser')
        revised = append_definition(self.registry, {**EXAMPLE, 'name': 'Ny'})
        out = classify(self.snapshot, self.meta, registry=revised, actor='tester')
        self.assertEqual(out['already'], 1)
        self.assertEqual(view_unknown(self.snapshot, self.meta)['rows'][0]['version'], 1)
        classify(self.snapshot, self.meta, registry=revised, selected=[self.rel],
                 format_id='tmp/001', actor='tester', note='Ny vurdering')
        self.assertEqual(view_unknown(self.snapshot, self.meta)['rows'][0]['version'], 2)
        with closing(sqlite3.connect(self.ledger)) as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM assignments').fetchone()[0], 2)

    def test_conflict_and_identified_file_rejected(self):
        duplicate = {**EXAMPLE, 'id': 'tmp/002'}
        out = classify(self.snapshot, self.meta, registry=[EXAMPLE, duplicate], actor='tester')
        self.assertEqual(out['conflict'], 1)
        self.assertEqual(view_unknown(self.snapshot, self.meta)['groups'], {'': 1})
        with self.assertRaises(ValueError):
            classify(self.snapshot, self.meta, registry=self.registry,
                     selected=[self.rel, 'DOKUMENT/sub/a.pdf'], format_id='tmp/001',
                     note='manual', actor='tester')
        self.assertEqual(view_unknown(self.snapshot, self.meta)['groups'], {'': 1})

    def test_changed_source_rejected_and_rollback(self):
        (self.source / self.rel).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            classify(self.snapshot, self.meta, registry=self.registry, actor='tester')
        self.assertEqual(view_unknown(self.snapshot, self.meta)['groups'], {'': 1})

    def test_cancel_rolls_back(self):
        with self.assertRaises(ValueError):
            classify(self.snapshot, self.meta, registry=self.registry, actor='tester', cancelled=lambda: True)
        self.assertEqual(view_unknown(self.snapshot, self.meta)['groups'], {'': 1})

    def test_group_export_keeps_original_puid_and_separate_classification(self):
        # A second unidentified file remains outside the local HTML group.
        self.rows.append(('DOKUMENT/sub/other.bin', b'unknown', [], ''))
        self.run_dir = self.run_dir.parent / '20261126T000000Z-1234567890'
        self.run_dir.mkdir()
        self.write_run()
        self.meta = build_document_index(self.snapshot)
        classify(self.snapshot, self.meta, registry=self.registry, actor='tester')
        out = copy_with_history(self.snapshot, self.meta, selected_puids=('__unidentified__',),
            destination=self.output, dwm_format_id='tmp/001', dwm_expected_count=1)
        self.assertEqual(out['history_state'], 'recorded')
        self.assertEqual(out['files_copied'], 1)
        row = json.loads(Path(out['manifest']).read_text(encoding='utf-8'))
        self.assertEqual(row['puid'], '__unidentified__')
        self.assertEqual(row['dwm_classification']['reference_puid'], 'fmt/96')
        self.assertEqual(row['dwm_classification']['format_id'], 'tmp/001')
        self.assertEqual(row['output_relative'], 'tmp_001/mail.html')
        self.assertEqual(copy_totals(self.snapshot, self.meta)['__unidentified__']['copies'], 1)

    def test_group_export_rejects_stale_selection(self):
        classify(self.snapshot, self.meta, registry=self.registry, actor='tester')
        with self.assertRaises(ValueError):
            copy_with_history(self.snapshot, self.meta, selected_puids=('__unidentified__',),
               destination=self.output, dwm_format_id='tmp/001', dwm_expected_count=2)
        self.assertFalse(list(self.output.iterdir()))

    def test_manual_all_unknown_and_shared_format(self):
        out = classify(self.snapshot, self.meta, registry=[{**EXAMPLE, 'id':'fil/001'}],
                       selected='*', format_id='fil/001', actor='tester', note='All unknown')
        self.assertEqual(out['assigned'], 1)
        self.assertEqual(view_unknown(self.snapshot, self.meta)['groups'], {'fil/001':1})


class SharedFormatRegistryTests(unittest.TestCase):
    def test_local_ids_are_allocated_versioned_and_scoped(self):
        from tempfile import TemporaryDirectory
        from app.file_format_catalog_v030_a12 import save_local, local_definitions, proposal
        from app.dwm_format_registry_v030_a12 import group_key
        with TemporaryDirectory() as directory:
            db = Path(directory) / 'local.sqlite'
            a = save_local(EXAMPLE, path=db)
            b = save_local(EXAMPLE, path=db)
            c = save_local({**a, 'name': 'Updated'}, existing=True, path=db)
            self.assertEqual((a['id'], b['id'], c['id'], c['version']), ('tmp/001','tmp/002','tmp/001',2))
            self.assertEqual(a['registry_uid'], c['registry_uid'])
            self.assertEqual(len(local_definitions(db)), 3)
            self.assertEqual(proposal(c)['origin']['registry_uid'], a['registry_uid'])
            self.assertEqual(proposal(c)['origin']['version'], 2)
            self.assertNotIn('files', proposal(c))
            other = save_local(EXAMPLE, path=Path(directory) / 'other.sqlite')
            self.assertNotEqual(group_key({'format_id': a['id'], 'registry_uid': a['registry_uid']}),
                                group_key({'format_id': other['id'], 'registry_uid': other['registry_uid']}))

    def test_common_namespace_cannot_be_locally_edited(self):
        from tempfile import TemporaryDirectory
        from app.file_format_catalog_v030_a12 import save_local, proposal
        from app.dwm_format_registry_v030_a12 import definition
        with TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                save_local({**EXAMPLE,'id':'fil/001'}, existing=True, path=Path(directory)/'local.sqlite')
        with self.assertRaises(ValueError):
            proposal({**EXAMPLE, 'id':'fil/001'})
        self.assertEqual(definition({**EXAMPLE, 'id':'fil/001'})['id'], 'fil/001')
        with self.assertRaises(ValueError):
            definition({**EXAMPLE, 'id':'dwm/001'})

    def test_digest_checked_master_bundle_and_legacy_compatibility(self):
        from tempfile import TemporaryDirectory
        from app.dakm_consumer import build_bundle
        from app.dakm_consumer.contract import digest, empty_assessments
        from app.file_format_catalog_v030_a12 import common_definitions
        from app.knowledge_v027_a27 import CACHE
        ref = {'reference':'pronom.format.fmt/96', 'dataset':'pronom',
               'name':'HTML', 'version':'', 'category':'Tekst', 'mime':'text/html',
               'sources':['test'], 'available_versions':[], 'definitions':{'general':{}}}
        catalog = {'schema_version':1, 'references':[ref], 'sources':{'test':{'sha256':'0'*64}},
                   'source_revisions':{'pronom':'0'*40,'dwm':'0'*40,'noark_reference':'0'*40}}
        catalog['revision'] = digest(catalog)
        bundle = build_bundle(catalog, empty_assessments())
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'bundle.json'
            cfg = {'knowledge_bundle_path':str(path)}
            path.write_text(json.dumps(bundle))
            self.assertEqual(common_definitions(cfg), [])
            bundle['file_formats'] = {'schema_version':1, 'definitions':[
                {**EXAMPLE,'id':'fil/001','standard_text_ref':ref['reference']}]}
            bundle['bundle_revision'] = digest({k:v for k,v in bundle.items() if k!='bundle_revision'})
            path.write_text(json.dumps(bundle))
            self.assertEqual(common_definitions(cfg)[0]['id'], 'fil/001')
            bundle['file_formats']['definitions'][0]['id'] = 'tmp/001'
            path.write_text(json.dumps(bundle))
            # Simulate a same-size rewrite with indistinguishable filesystem metadata.
            info = path.stat()
            CACHE._key = (path.resolve(), info.st_size, info.st_mtime_ns,
                          info.st_ctime_ns, info.st_ino)
            with self.assertRaises(ValueError):
                common_definitions(cfg)
            bundle['bundle_revision'] = digest({k:v for k,v in bundle.items() if k!='bundle_revision'})
            path.write_text(json.dumps(bundle))
            with self.assertRaises(ValueError):
                common_definitions(cfg)
