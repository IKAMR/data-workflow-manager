"""Regression: independent official assignment, projection and approved promotion."""
import json
from contextlib import closing
from pathlib import Path
import sqlite3
import unittest

import test_v030_a12_dwm_formats as fixture
from app.dwm_format_registry_v030_a12 import EXAMPLE, classify, view_unknown, UNKNOWN
from app.format_projection_v030_a13 import official_catalog, master_approvals, promote, supplemented_overview
from app.noark5_format_overview_v027_a7 import copy_with_history
from app.dakm_consumer import build_bundle
from app.dakm_consumer.contract import digest, empty_assessments


class ProjectionTests(unittest.TestCase):
    setUp = fixture.DwmFormatTests.setUp

    def bundle(self, origins=()):
        ref = {'reference':'pronom.format.fmt/96', 'dataset':'pronom',
               'name':'HTML', 'version':'', 'category':'Tekst', 'mime':'text/html',
               'sources':['test'], 'available_versions':[], 'definitions':{'general':{}}}
        catalog = {'schema_version':1, 'references':[ref], 'sources':{'test':{'sha256':'0'*64}},
                   'source_revisions':{'pronom':'0'*40,'dwm':'0'*40,'noark_reference':'0'*40}}
        catalog['revision'] = digest(catalog)
        bundle = build_bundle(catalog, empty_assessments())
        bundle['file_formats'] = {'schema_version':1,'definitions':[{**EXAMPLE,'id':'fil/001'}],
            'approvals':[{'origin':o,'target':{'id':'fil/001','version':1}} for o in origins]}
        bundle['bundle_revision'] = digest({k:v for k,v in bundle.items() if k!='bundle_revision'})
        path = self.root / 'bundle.json'
        path.write_text(json.dumps(bundle), encoding='utf-8')
        return {'knowledge_bundle_path':str(path)}

    def test_official_assignment_and_existing_puid_count(self):
        before = supplemented_overview(self.snapshot, self.meta)
        catalog = official_catalog(self.snapshot, self.meta, {})
        self.assertIn('fmt/14',catalog)
        self.assertIn('x-fmt/263',catalog)
        for ident in ('fmt/14','x-fmt/263'):
            classify(self.snapshot,self.meta,registry=[],selected=[self.rel],
                format_id=ident,note='Inspectert',actor='tester')
            rows = {r['id']:r for r in supplemented_overview(self.snapshot,self.meta)}
            self.assertEqual(rows[ident]['incoming'],1)
            self.assertEqual(rows[ident]['effective'],rows[ident]['original']+1)
            self.assertEqual(rows[UNKNOWN]['effective'],0)
            self.assertEqual(sum(r['effective'] for r in rows.values()),sum(r['original'] for r in before))
            self.assertEqual(view_unknown(self.snapshot,self.meta)['rows'][0]['method'],'manual_pronom')
        with self.assertRaises(ValueError):
            classify(self.snapshot,self.meta,registry=[],selected=[self.rel],
                format_id='fmt/999999999',note='Inspectert',actor='tester')
        out = copy_with_history(self.snapshot,self.meta,selected_puids=(UNKNOWN,),destination=self.output,
            dwm_format_id='x-fmt/263',dwm_expected_count=1)
        row = json.loads(Path(out['manifest']).read_text(encoding='utf-8'))
        self.assertEqual(row['puid'],UNKNOWN)
        self.assertEqual(row['dwm_classification']['format_id'],'x-fmt/263')

    def test_master_exact_origin_and_history(self):
        cfg = self.bundle()
        self.assertIn('fmt/96', official_catalog(self.snapshot,self.meta,cfg))
        uid = 'a'*8+'-aaaa-aaaa-aaaa-'+'a'*12
        value = {**EXAMPLE,'registry_uid':uid}
        classify(self.snapshot,self.meta,registry=[value],selected=[self.rel],
            format_id='tmp/001',note='Inspectert',actor='tester')
        origin = {k:value[k] for k in ('registry_uid','id','version')}
        wrong = {**origin,'version':2}
        self.assertEqual(promote(self.snapshot,self.meta,config=self.bundle([wrong]),actor='tester')['assigned'],0)
        cfg = self.bundle([origin])
        self.assertEqual(promote(self.snapshot,self.meta,config=cfg,actor='tester')['assigned'],1)
        self.assertEqual(promote(self.snapshot,self.meta,config=cfg,actor='tester')['assigned'],0)
        current = view_unknown(self.snapshot,self.meta)['rows'][0]
        self.assertEqual(current['format_id'],'fil/001')
        self.assertEqual(current['master_origin'],origin)
        self.assertTrue(current['catalog_revision'])
        with closing(sqlite3.connect(self.ledger)) as conn:
            self.assertEqual(conn.execute('SELECT format_id, method FROM assignments ORDER BY id').fetchall(),
                             [('tmp/001','manual'),('fil/001','master_approved')])
        with self.assertRaises(ValueError):
            master_approvals(self.bundle([origin,origin]))
