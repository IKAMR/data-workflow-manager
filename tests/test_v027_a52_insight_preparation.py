"""a52-fix1: ordinary job entry and optional XML metadata afterwork."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import unittest

from app import insight_preparation_v027_a52 as prep
from app import portable_insight_v027_a52 as access
from test_v027_a52_portable_insight import Fixture, dump, digest, inventory

ROOT = Path(__file__).resolve().parents[1]


class PreparationTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.f=Fixture(temp.name)
        self.ctx=self.f.open(with_source=True)
        self.journal=self.f.source/'loependeJournal.xml'
        self.public=self.f.source/'offentligJournal.xml'
        self.changes=self.f.source/'endringslogg.xml'
        self.journal.write_text('<loependeJournal xmlns="urn:test"><journalpost status="Åpen"><tittel>Ålesund</tittel><parter><navn>Ola</navn><navn>Ola</navn><navn>Kari</navn></parter></journalpost></loependeJournal>',encoding='utf-8')
        self.public.write_text('<offentligJournal><journalpost><tittel>ÅLESUND</tittel><tittel>Hamar</tittel></journalpost></offentligJournal>',encoding='utf-8')
        self.changes.write_text('<endringslogg><endring><nyVerdi>Oppdatert verdi</nyVerdi></endring></endringslogg>',encoding='utf-8')
        self.f.text.write_text('UNIK_DOKUMENTFULLTEKST',encoding='utf-8')

    def test_four_root_xmls_nested_and_repeated_values_no_document_text(self):
        f=self.f; before=inventory(f.root)
        index, metrics=prep.prepare_metadata(self.ctx)
        self.assertFalse(metrics['reused']); self.assertGreater(metrics['bytes'],0)
        self.assertEqual(metrics['rows'],sum(s['rows'] for s in index.sources))
        self.assertEqual({r['key'] for r in index.sources if r['state']=='observed'},set(prep.ROOTS))
        self.assertEqual(prep.search_metadata(index,text='ålesund',exact=True)['total'],2)
        self.assertEqual(prep.search_metadata(index,text='ola',field='navn')['total'],2)
        self.assertEqual(prep.search_metadata(index,text='åpen',field='status')['total'],1)
        self.assertEqual(prep.search_metadata(index,file='endringslogg.xml',text='oppdatert')['total'],1)
        self.assertEqual(prep.search_metadata(index,text='UNIK_DOKUMENTFULLTEKST')['total'],0)
        after=inventory(f.root)
        self.assertEqual(before,{k:after[k] for k in before})
        self.assertTrue(all(k.startswith('Work/'+prep.INDEX_DIR+'/') for k in after.keys()-before.keys()))

    def test_reuse_same_exact_metadata_sources(self):
        idx,_=prep.prepare_metadata(self.ctx); before=inventory(self.f.root)
        reused,m=prep.prepare_metadata(self.ctx)
        self.assertTrue(m['reused']); self.assertEqual(reused.database.digest,idx.database.digest)
        self.assertEqual(before,inventory(self.f.root))

    def test_changed_journal_preserves_old_generation(self):
        old,_=prep.prepare_metadata(self.ctx)
        self.journal.write_text('<loependeJournal><tittel>Ny tittel</tittel></loependeJournal>',encoding='utf-8')
        new,m=prep.prepare_metadata(self.ctx)
        self.assertFalse(m['reused']); self.assertNotEqual(new.manifest.relative,old.manifest.relative)
        self.assertEqual(prep.search_metadata(old,text='Ola')['total'],2)
        self.assertEqual(prep.search_metadata(new,text='Ola')['total'],0)
        self.assertEqual(prep.search_metadata(new,text='Ny tittel')['total'],1)
        self.assertEqual(len(prep.metadata_choices(self.ctx)),2)
        self.assertEqual(prep.metadata_xml_ref(old,'loependejournal.xml').expected,old.sources[1]['sha256'])
        self.assertNotEqual(prep.metadata_xml_ref(old,'loependejournal.xml').expected,digest(self.journal))

    def test_missing_optional_files_recorded_no_false_zero(self):
        self.journal.unlink(); self.public.unlink(); self.changes.unlink()
        index,_=prep.prepare_metadata(self.ctx)
        self.assertEqual(index.sources[0]['state'],'observed')
        self.assertTrue(all(s['state']=='missing' for s in index.sources[1:]))
        self.assertEqual(prep.search_metadata(index)['total'],1)

    def test_portable_search_after_move_no_writes(self):
        idx,_=prep.prepare_metadata(self.ctx)
        work=self.f.root/'New Work'; shutil.copytree(self.f.work,work)
        db=work/idx.database.relative; os.utime(db,(1000000000,1000000000))
        ctx=access.open_context(work,self.f.report_relative,self.f.manifest_relative)
        before=inventory(self.f.root)
        new=prep.open_metadata(ctx,idx.manifest.relative)
        self.assertEqual(prep.search_metadata(new,text='ålesund')['total'],2)
        with self.assertRaisesRegex(ValueError,'Ingen Source'): prep.metadata_xml_ref(new,'arkivstruktur.xml')
        with self.assertRaisesRegex(ValueError,'Source'): prep.prepare_metadata(ctx)
        self.assertEqual(before,inventory(self.f.root))

    def test_tampered_db_is_blocked(self):
        index,_=prep.prepare_metadata(self.ctx)
        db=self.f.work/index.database.relative
        with db.open('ab') as fp: fp.write(b'altered')
        with self.assertRaises(ValueError): prep.open_metadata(self.ctx,index.manifest.relative)
        with self.assertRaises(ValueError): prep.search_metadata(index)

    def test_foreign_report_or_source_binding_is_blocked(self):
        index,_=prep.prepare_metadata(self.ctx)
        manifest=self.f.work/index.manifest.relative
        doc=json.loads(manifest.read_text(encoding='utf-8')); doc['job_uid']='foreign'; dump(manifest,doc)
        self.assertEqual(prep.metadata_choices(self.ctx),())
        with self.assertRaises(ValueError): prep.open_metadata(self.ctx,index.manifest.relative)

    def test_malformed_xml_never_publishes_new_generation(self):
        old,_=prep.prepare_metadata(self.ctx)
        self.journal.write_text('<loependeJournal><tittel>broken',encoding='utf-8')
        before=inventory(self.f.root)
        with self.assertRaises(ValueError): prep.prepare_metadata(self.ctx)
        self.assertEqual(before,inventory(self.f.root))
        self.assertEqual(prep.search_metadata(old,text='Ola')['total'],2)

    def test_dtd_rejected(self):
        self.journal.write_text('<!DOCTYPE loependeJournal [<!ENTITY example "tekst">]><loependeJournal><tittel>&example;</tittel></loependeJournal>',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'DTD'): prep.prepare_metadata(self.ctx)
        self.assertEqual(prep.metadata_choices(self.ctx),())

    def test_cancellation_leaves_no_complete_metadata_generation(self):
        stop=[False]
        def progress(text):
            if 'Indekserer loependeJournal' in text: stop[0]=True
        before=inventory(self.f.root)
        with self.assertRaisesRegex(ValueError,'avbrutt'): prep.prepare_metadata(self.ctx,cancelled=lambda:stop[0],progress=progress)
        self.assertEqual(before,inventory(self.f.root))
        self.assertEqual(prep.metadata_choices(self.ctx),())

    def test_exact_full_value_search_not_preview(self):
        self.journal.write_text('<loependeJournal><tittel>'+('x'*5000)+'unik slutt</tittel></loependeJournal>',encoding='utf-8')
        index,_=prep.prepare_metadata(self.ctx); found=prep.search_metadata(index,text='unik slutt')
        self.assertEqual(found['total'],1)
        self.assertEqual(len(found['rows'][0]['value']),4000)
        self.assertGreater(found['rows'][0]['value_length'],4000)

    def test_paged_values_and_normalized_paths(self):
        self.journal.write_text('<loependeJournal>'+''.join(f'<journalpost><tittel>sak {n}</tittel></journalpost>' for n in range(235))+'</loependeJournal>',encoding='utf-8')
        index,_=prep.prepare_metadata(self.ctx)
        page=prep.search_metadata(index,file='loependejournal.xml',page=2)
        self.assertEqual((page['total'],page['pages'],len(page['rows'])),(235,3,35))
        with sqlite3.connect((self.f.work/index.database.relative).as_uri()+'?mode=ro',uri=True) as conn:
            paths=conn.execute('SELECT count(*) FROM metadata_paths').fetchone()[0]
        conn.close(); self.assertLess(paths,20)

    def test_ordinary_open_uses_exact_registered_source_and_never_builds(self):
        f=self.f; selection=prep.JobSelection(f.work,'JOB-001','uid-1')
        before=inventory(f.root)
        snap=SimpleNamespace(work=f.work,job_id='JOB-001',job_uid='uid-1',report=f.doc,report_path=f.report)
        with patch.object(prep,'snapshot_for_job',return_value=(snap,f.report_relative,self.ctx.report,self.ctx.job)), \
             patch.object(prep,'_source_stamp',return_value=(f.xml,self.ctx.source)):
            result=prep.prepare_job(selection)
        self.assertEqual(result.context.source_root,f.source)
        self.assertTrue(result.object_metrics['reused']); self.assertEqual(before,inventory(f.root))

    def test_ordinary_missing_index_prompts_build_without_writes(self):
        f=self.f; f.manifest.unlink(); f.db.unlink(); before=inventory(f.root)
        selection=prep.JobSelection(f.work,'JOB-001','uid-1'); snap=SimpleNamespace(work=f.work,job_id='JOB-001',job_uid='uid-1',report=f.doc,report_path=f.report)
        with patch.object(prep,'snapshot_for_job',return_value=(snap,f.report_relative,self.ctx.report,self.ctx.job)), \
             patch.object(prep,'_source_stamp',return_value=(f.xml,self.ctx.source)):
            result=prep.prepare_job(selection)
        self.assertIsNone(result.context); self.assertTrue(result.can_build); self.assertEqual(before,inventory(f.root))

    def test_disconnected_source_never_attempts_afterwork_build(self):
        f=self.f; selection=prep.JobSelection(f.work,'JOB-001','uid-1'); before=inventory(f.root)
        snap=SimpleNamespace(work=f.work,job_id='JOB-001',job_uid='uid-1',report=f.doc,report_path=f.report)
        with patch.object(prep,'snapshot_for_job',return_value=(snap,f.report_relative,self.ctx.report,self.ctx.job)), \
             patch.object(prep,'_source_stamp',return_value=(None,None)):
            result=prep.prepare_job(selection)
            self.assertIsNone(result.context.source)
            with self.assertRaisesRegex(ValueError,'Source'): prep.prepare_job(selection,build=True,metadata=True)
        self.assertEqual(before,inventory(f.root))

    def test_alternative_source_cannot_be_used_for_operational_writes(self):
        f=self.f; alternative=f.root/'alternative'; shutil.copytree(f.source,alternative)
        ctx=access.bind_source(f.open(),alternative/'arkivstruktur.xml')
        snap=SimpleNamespace(work=f.work,job_id='JOB-001',job_uid='uid-1',report=f.doc,report_path=f.report)
        before=inventory(f.root)
        with patch.object(prep,'snapshot_for_job',return_value=(snap,f.report_relative,self.ctx.report,self.ctx.job)), \
             patch.object(prep,'_source_stamp',return_value=(f.xml,self.ctx.source)):
            with self.assertRaisesRegex(ValueError,'registrerte Source'): prep.prepare_current_metadata(prep.JobSelection(f.work),ctx)
        self.assertEqual(before,inventory(f.root))

    def test_real_ordinary_job_prepare_when_full_checkout_available(self):
        for path in ('app/noark_object_browser_v027_a5.py','app/analysis_workspace_v027_a2.py','app/ks_xml_evidence_v023_a19.py'):
            if not (ROOT/path).is_file(): self.skipTest('Complete repository unavailable')
        f=self.f
        f.xml.write_text('<arkiv><systemID>a</systemID><arkivdel><systemID>p</systemID><mappe><systemID>m</systemID><tittel>Testmappe</tittel><registrering><systemID>r</systemID></registrering></mappe></arkivdel></arkiv>',encoding='utf-8')
        f.doc['delivery_validation']['source_sha256']=digest(f.xml); dump(f.report,f.doc)
        before=inventory(f.root)
        result=prep.prepare_job(prep.JobSelection(f.work,'JOB-001','uid-1'),build=True,metadata=True)
        self.assertFalse(result.object_metrics['reused']); self.assertEqual(result.context.source_root,f.source)
        self.assertEqual(access.search_page(result.context,access.Search(text='Testmappe'))['total'],1)
        self.assertGreater(result.metadata_metrics['rows'],0)
        after=inventory(f.root); self.assertEqual(before,{k:after[k] for k in before})
        again=prep.prepare_job(prep.JobSelection(f.work),build=True,metadata=True)
        self.assertTrue(again.object_metrics['reused']); self.assertTrue(again.metadata_metrics['reused'])
        self.assertEqual(after,inventory(f.root))


if __name__=='__main__': unittest.main()
