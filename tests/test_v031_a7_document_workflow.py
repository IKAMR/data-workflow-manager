import hashlib
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app import document_workflow_v031_a7 as model
from app.validation_workspace_v030_a1 import Session
from app.format_assessment_v0111_a2 import FORMAT_SOURCE_NASJONALARKIVET
from app.document_scope_v027_a29 import REFERENCE_MODEL
from noark5_workflow.reporting.qa_format_profile_v031_a5 import apply_profile
from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index
from noark5_workflow.reporting.qa_review_v021_a13 import finding_key


class DocumentWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.work=Path(self.tmp.name).resolve()
        self.report=self.work/'report.json';self.report.write_text('{}')
        self.sha=hashlib.sha256(self.report.read_bytes()).hexdigest()
        self.session=Session(SimpleNamespace(work=self.work,report={'summary':{'document_description_count':5,'document_object_count':4}}),
                             'report.json',self.sha,'5.0',[('p1','First'),('p2','Second')],0,{})
        (self.work/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':'test'}))

    def test_profile_table_uses_active_index_and_shared_review_key(self):
        rel='external_evidence/arkade5/IM/normalized/pronom_statistics.json'
        p=self.work/rel;p.parent.mkdir(parents=True)
        p.write_text(json.dumps({'evidence_type':'arkade5_pronom_format_statistics','csv':{'rows':[
            {'Format-ID':'fmt/16','Antall':'12','RAF-220301':'Ikke gyldig','Filtype':'PDF','Formatversjon':'1.2'},
            {'Format-ID':'fmt/999999','Antall':'3','RAF-220301':'Gyldig','Filtype':'Synthetic'},
            {'Format-ID':'FMT/999999','Antall':'4','RAF-220301':'Ikke gyldig','Filtype':'Synthetic'},
            {'Format-ID':'UNKNOWN','Antall':'2','RAF-220301':'Ikke gyldig'}]}}))
        raw=p.read_bytes()
        snap={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1','work_identity':{'job_uid':'test'},
              'dwm_report_source':'report.json','arkade':{'source':'external_evidence/arkade5/IM/normalized/results.json'},
              'evidence_manifest':[{'kind':'external','path':rel,'sha256':hashlib.sha256(raw).hexdigest()},
                  {'kind':'dwm_depot','path':'report.json','sha256':self.sha}],
              'findings':[],'full_finding_count':0,'findings_complete':True}
        projected=apply_profile(self.work,snap,FORMAT_SOURCE_NASJONALARKIVET)
        self.session.qa_index=build_paged_index(self.work,projected)
        rows={r['puid']:r for r in model.format_table(self.session)}
        self.assertEqual(sum(r['count'] for r in rows.values()),21)
        self.assertEqual(rows['fmt/16']['profile_status'],'accepted')
        self.assertEqual(rows['fmt/16']['review_status'],'not_required')
        self.assertFalse(rows['fmt/16']['key'])
        self.assertEqual(rows['fmt/16']['name'],'PDF')
        self.assertEqual(rows['fmt/16']['version'],'1.2')
        self.assertEqual(rows['fmt/999999']['count'],7)
        self.assertEqual(rows['fmt/999999']['review_status'],'')
        self.assertEqual(rows['unknown']['profile_status'],'unidentified')
        target=next(r for r in projected['findings'] if r['test_id'].endswith(':fmt/999999'))
        self.assertEqual(rows['fmt/999999']['key'],finding_key(target))
        self.assertTrue(rows['fmt/999999']['group'])
        with patch.object(model,'load_review_events',return_value={finding_key(target):{'status':'context_documented'}}):
            rows={r['puid']:r for r in model.format_table(self.session)}
        self.assertEqual(rows['fmt/999999']['review_status'],'context_documented')
        self.assertEqual(p.read_bytes(),raw)
        p.write_bytes(raw+b' ')
        with self.assertRaises(ValueError):model.format_table(self.session)

    def test_absent_or_historical_profile_never_uses_current_policy(self):
        with self.assertRaises(ValueError):model.format_table(self.session)
        self.session.qa_index={'format_assessment':{'source':'arkade_raf220301','available':True}}
        with self.assertRaises(ValueError):model.format_table(self.session)

    def test_reference_counts_scoped_and_unavailable_distinct(self):
        db=self.work/'ref.sqlite'
        with closing(sqlite3.connect(db)) as conn:
            conn.execute('CREATE TABLE reference_diagnostics (part_id TEXT, category TEXT)')
            conn.executemany('INSERT INTO reference_diagnostics VALUES (?,?)',
                             [('p1','absolute'),('p1','missing_file'),('p1','missing_file'),('p2','shared')])
            conn.commit()
        meta={'reference_model':REFERENCE_MODEL,'reconciliation':{'state':'work_sha256_verified'}}
        with patch('app.noark5_document_workbench_v027_a6.find_document_index',return_value=meta), \
             patch('app.document_index_v027_a29.reference_database',return_value=db):
            counts=model.reference_summary(self.session,'p1')[2]
            self.assertEqual(counts['absolute'],1)
            self.assertEqual(counts['missing_file'],2)
            self.assertEqual(counts['shared'],0)
            self.assertEqual(model.reference_summary(self.session,'')[2]['shared'],1)
            with self.assertRaises(ValueError):model.reference_summary(self.session,'other')
        with patch('app.noark5_document_workbench_v027_a6.find_document_index',return_value=None):
            self.assertIsNone(model.reference_summary(self.session,'p1'))
        self.assertIn('manglende',model.reference_note({'counts':None}))
        self.assertIn('1 absolutte',model.reference_note({'counts':counts}))

    def test_coverage_distinguishes_empty_filter_and_absence(self):
        self.assertIn('Mangler',model.coverage_summary(self.session))
        self.assertIn('Ingen lagrede KS-funn',model.coverage_summary(self.session,dict(scope_total=0,total=0)))
        self.assertIn('Lagrede funn finnes',model.coverage_summary(self.session,dict(scope_total=2,total=0)))
        self.assertIn('ikke dokumentert',model.coverage_summary(self.session))
        self.session.inventory={'files':20}
        self.assertIn('20',model.chain_summary(self.session,''))
        self.assertIn('Dokumentbeskrivelser: 5',model.chain_summary(self.session,''))
        self.assertIn('Dokumentobjekter: 4',model.chain_summary(self.session,''))
        # Part counts never reuse whole-extraction inventory.
        self.session.snapshot.report={'summary':{},'archive_parts':[{'id':'p1'}]}
        with patch.object(model.validation,'count_rows',return_value=[]):
            self.assertNotIn('20',model.chain_summary(self.session,'p1'))
