from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from dataclasses import replace
from datetime import datetime, timezone, timedelta
import hashlib
import json

from app.ingest_controller_v020_a3 import IngestRequest, prepare_ingest, create_ingest
from app.grouped_ingest import create_grouped_ingest
from app.ingest_evidence_v030_a26 import append, context
from noark5_workflow.sinks.event_store import read_event_store

ROOT=Path(__file__).resolve().parents[1]


class IngestEvidenceTests(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.disk=Path(tmp.name)
        self.group=self.disk/'arkiv-karantene-01';self.group.mkdir()
        self.request=IngestRequest('receipt',str(ROOT/'config/receiving_folder_profiles.json'),
            'ikamr_karantene',str(self.disk),self.group.name,'9999','E-9999-2026-0001','Syntetisk')
        self.plan=prepare_ingest(self.request);create_grouped_ingest(self.plan)
        self.file=self.plan.root/'delivery.bin';self.file.write_bytes(b'synthetic bytes')
        self.sha=hashlib.sha256(self.file.read_bytes()).hexdigest()
    def records(self):
        return read_event_store(self.plan.audit_path)
    def test_match_mismatch_are_recorded_actual_hash(self):
        ok=append(self.request,self.file,expected=self.sha)
        fail=append(self.request,self.file,expected='0'*64)
        self.assertEqual([ok['success'],fail['success']],[True,False])
        self.assertEqual(ok['data']['sha256'],self.sha)
        self.assertFalse(ok['data']['quarantine_release'])
        self.assertEqual(self.file.read_bytes(),b'synthetic bytes')
        self.assertEqual(len(self.records()),3)
    def test_external_operation_is_statement_not_pass(self):
        date=(datetime.now(timezone.utc)-timedelta(days=1)).isoformat()
        row=append(self.request,self.file,operation='antivirus',performed_at=date,
                   engine='Syntetisk verktøy',note='Syntetisk rapport',outcome='reported_ok')
        self.assertEqual(row['kind'],'ingest.external.reported')
        self.assertEqual(row['data']['performed_at'],date)
        self.assertIsNone(row['data']['checksum_match'])
        self.assertIn('ikke verifisert av DWM',(self.plan.root/'depot-log.txt').read_text(encoding='utf-8'))
    def test_no_unknown_dates_or_outside_evidence(self):
        with self.assertRaises(ValueError):
            append(self.request,self.file,operation='unpack',performed_at='2000-01-01',
                engine='Test',note='Test',outcome='unknown')
        outside=self.disk/'foreign';outside.write_bytes(b'foreign')
        with self.assertRaises(ValueError):append(self.request,outside,expected=self.sha)
        with self.assertRaises(ValueError):append(self.request,self.plan.audit_path,expected=self.sha)
        self.assertEqual(len(self.records()),1)
    def test_cancel_before_append(self):
        with self.assertRaises(Exception):append(self.request,self.file,expected=self.sha,cancelled=lambda:True)
        self.assertEqual(len(self.records()),1)
    def test_portable_evidence_in_new_extraction(self):
        row=append(self.request,self.file,expected=self.sha)
        plan=prepare_ingest(replace(self.request,mode='extraction',extraction_id='9999_001',unpack_date='2026-12-01'))
        create_grouped_ingest(plan)
        entries=read_event_store(plan.root/'repository_operations'/'ingest.events.jsonl')
        self.assertIn(row['event_id'],[entry['event_id'] for entry in entries])
        self.assertEqual(sum(entry['event_id']==row['event_id'] for entry in entries),1)
