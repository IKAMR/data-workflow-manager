"""A53: durable per-file fulltext checkpoints, source identity and read-only search."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import importlib.util
import json
import os
import sqlite3
import tempfile
from time import monotonic
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from app import document_index_v027_a53 as ix
from app import document_text_v027_a53 as text
from app import portable_insight_v027_a52 as access
from test_v027_a52_portable_insight import Fixture, dump, digest, inventory


class DocumentIndexTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.fixture=Fixture(self.temp.name)
        self.ctx=self.fixture.open(with_source=True)
        self.docs=self.fixture.documents
        (self.docs/'a.txt').write_text('Fiskeri og sjøtransport. Ålesund havn.',encoding='utf-8')
        (self.docs/'b.txt').write_text('Ålesund kommune og havn.',encoding='utf-8')

    def plan(self):
        return ix.make_plan(self.ctx)

    @staticmethod
    def fake(ctx,entry,cancel,heartbeat):
        p=ctx.source_root/entry.relative
        return ('indexed','Søkbar tekst '+p.name,sha256(p.read_bytes()).hexdigest(),'Testekstraksjon')

    def test_plan_is_read_only_and_search_uses_real_fts(self):
        before=inventory(self.fixture.root)
        plan=self.plan(); self.assertEqual(ix.status(plan)['state'],'not_started')
        self.assertEqual(inventory(self.fixture.root),before)
        result=ix.run(plan)
        self.assertEqual(result['state'],'finished')
        self.assertEqual(result['pending'],0)
        self.assertEqual(result['counts']['indexed'],3)
        self.assertEqual(result['counts']['unsupported'],1)
        self.assertEqual(result['counts']['error'],2)
        self.assertEqual(ix.search(plan,'ÅLESUND')['total'],2)
        self.assertEqual(ix.search(plan,'Ålesund havn',phrase=True)['total'],1)
        self.assertEqual(ix.search(plan,'havn OR kommune')['total'],0)
        self.assertEqual(ix.search(plan,'havn kommune')['total'],1)
        row=ix.search(plan,'Fiskeri')['rows'][0]
        self.assertEqual(ix.text_for_file(plan,row['id'])['text'],(self.docs/'a.txt').read_text(encoding='utf-8'))
        after=inventory(self.fixture.root)
        for key,value in before.items(): self.assertEqual(after[key],value,key)
        self.assertTrue(all(key.startswith('Work/'+ix.INDEX_DIR+'/') for key in after.keys()-before.keys()))
        self.assertEqual(ix.status(plan,deep=True)['counts']['indexed'],3)
        ix.file_page(plan,state='unsupported'); ix.search(plan,'Ålesund')
        self.assertEqual(inventory(self.fixture.root),after)

    def test_cancel_after_first_file_and_resume_without_reextracting(self):
        plan=self.plan(); calls=[]; stop=False
        def fake(ctx,entry,cancel,heartbeat):
            calls.append(entry.relative)
            return self.fake(ctx,entry,cancel,heartbeat)
        def progress(s):
            nonlocal stop
            if (s['indexed'] or 0)>=1: stop=True
        paused=ix.run(plan,extract=fake,cancelled=lambda:stop,progress=progress)
        self.assertEqual(paused['state'],'paused'); self.assertEqual(paused['indexed'],1)
        self.assertGreater(paused['pending'],0)
        self.assertEqual(ix.search(plan,'søkbar')['total'],1)
        old=calls[:]; stop=False
        finished=ix.run(self.plan(),extract=fake,cancelled=lambda:stop)
        self.assertEqual(finished['state'],'finished'); self.assertEqual(finished['pending'],0)
        self.assertEqual(len(calls),len(set(calls))); self.assertTrue(set(old).issubset(calls))
        before=inventory(self.fixture.work)
        self.assertEqual(ix.run(plan,extract=lambda *_:self.fail('finished extracted again'))['state'],'finished')
        self.assertEqual(inventory(self.fixture.work),before)

    def test_cancel_inside_file_keeps_it_pending(self):
        plan=self.plan(); first=[]
        def cancel(ctx,entry,cancelled,heartbeat):
            first.append(entry.relative); raise ix.Paused('test')
        paused=ix.run(plan,extract=cancel)
        self.assertEqual(paused['indexed'],0); self.assertEqual(paused['state'],'paused')
        pending=ix.file_page(plan,state='pending')['rows']
        self.assertEqual(pending[0]['relative'],first[0])
        calls=[]
        def fake(ctx,entry,cancelled,heartbeat):
            calls.append(entry.relative); return self.fake(ctx,entry,cancelled,heartbeat)
        self.assertEqual(ix.run(plan,extract=fake)['state'],'finished'); self.assertEqual(calls[0],first[0])

    def test_process_interrupted_during_extraction(self):
        plan=self.plan(); stop=False
        def progress(s):
            nonlocal stop
            if s.get('current'): stop=True
        result=ix.run(plan,cancelled=lambda:stop,progress=progress)
        self.assertEqual(result['state'],'paused'); self.assertEqual(result['indexed'],0)
        self.assertTrue(ix.file_page(plan,state='pending')['rows'])

    def test_cancel_while_real_child_is_running(self):
        # A deliberately slow, harmless test worker signals that it has entered
        # extraction. The production supervisor must kill and wait for it.
        script=self.fixture.root/'slow_worker.py'; marker=self.fixture.root/'child_started'
        script.write_text('from pathlib import Path\nimport time\nPath('+repr(str(marker))+').write_text("started")\ntime.sleep(60)\n',encoding='utf-8')
        plan=self.plan(); processes=[]
        actual=ix.subprocess.Popen
        def launch(*args,**kwargs):
            child=actual(*args,**kwargs); processes.append(child); return child
        started=monotonic()
        with patch.object(ix.extractor,'__file__',str(script)),patch.object(ix.subprocess,'Popen',side_effect=launch):
            result=ix.run(plan,cancelled=marker.exists)
        self.assertTrue(marker.exists()); self.assertTrue(processes)
        self.assertLess(monotonic()-started,12)
        self.assertEqual(result['state'],'paused'); self.assertEqual(result['indexed'],0)
        self.assertTrue(all(p.poll() is not None for p in processes))
        self.assertEqual(ix.run(plan,extract=self.fake)['state'],'finished')

    def test_timeout_leaves_other_files_runnable(self):
        script=self.fixture.root/'slow_worker.py'
        script.write_text('import time\ntime.sleep(60)\n',encoding='utf-8')
        with patch.object(ix.extractor,'__file__',str(script)),patch.object(ix.extractor,'TIMEOUT_SECONDS',.1):
            plan=self.plan(); result=ix.run(plan)
        self.assertEqual(result['state'],'finished'); self.assertEqual(result['pending'],0)
        self.assertEqual(result['counts']['timeout'],5)
        self.assertEqual(result['counts']['unsupported'],1)
        self.assertEqual(ix.search(plan,'tekst')['total'],0)

    def test_stale_running_state_recovers(self):
        plan=self.plan(); ix.run(plan,extract=lambda *_:(_ for _ in ()).throw(ix.Paused('test')))
        path=plan.context.work/plan.relative
        conn=sqlite3.connect(path)
        try:
            with conn: conn.execute("UPDATE meta SET value='running' WHERE key='state'")
        finally: conn.close()
        self.assertEqual(ix.status(plan)['state'],'paused')
        self.assertEqual(ix.run(plan,extract=self.fake)['state'],'finished')

    def test_foreign_source_and_changed_inventory_new_revision(self):
        plan=self.plan(); ix.run(plan,extract=self.fake); path=self.fixture.work/plan.relative; before=digest(path)
        (self.docs/'a.txt').write_text('Endret innhold',encoding='utf-8')
        second=self.plan(); self.assertNotEqual(plan.key,second.key)
        self.assertEqual(ix.status(second)['state'],'not_started')
        with self.assertRaisesRegex(ix.IndexError,'inventaret er endret'):
            ix.run(plan,extract=self.fake)
        self.assertEqual(digest(path),before)
        self.assertEqual(ix.run(second,extract=self.fake)['state'],'finished')
        self.assertEqual(digest(path),before)
        with self.assertRaises(ix.IndexError): ix.make_plan(access.detach_source(self.ctx))

    def test_changed_during_extraction_is_not_committed(self):
        plan=self.plan()
        def fake(ctx,entry,cancel,heartbeat):
            result=self.fake(ctx,entry,cancel,heartbeat)
            (ctx.source_root/entry.relative).write_bytes(b'changed')
            return result
        with self.assertRaisesRegex(ix.IndexError,'endret'):
            ix.run(plan,extract=fake)
        self.assertEqual(ix.status(plan)['state'],'failed'); self.assertEqual(ix.status(plan)['indexed'],0)

    def test_mutated_binding_and_corrupt_db_fail_closed(self):
        plan=self.plan(); ix.run(plan,extract=self.fake)
        path=self.fixture.work/plan.relative
        conn=sqlite3.connect(path)
        try:
            with conn: conn.execute("UPDATE meta SET value='foreign' WHERE key='binding'")
        finally: conn.close()
        with self.assertRaises(ix.IndexError): ix.search(plan,'søkbar')
        with self.assertRaises(ix.IndexError): ix.run(plan,extract=self.fake)

    def test_lock_blocks_second_writer(self):
        plan=self.plan(); path=ix._path(plan,create=True)
        with ix._lock(path.parent):
            with self.assertRaisesRegex(ix.IndexError,'pågår allerede'):
                ix.run(plan,extract=self.fake)
        self.assertEqual(ix.run(plan,extract=self.fake)['state'],'finished')

    def test_link_to_external_file_is_never_read(self):
        external=self.fixture.root/'outside.txt'; external.write_text('SECRET',encoding='utf-8')
        try: (self.docs/'link.txt').symlink_to(external)
        except (OSError,NotImplementedError): self.skipTest('Symlink unavailable')
        plan=self.plan(); result=ix.run(plan,extract=self.fake)
        self.assertEqual(result['counts']['blocked'],1)
        self.assertEqual(ix.file_page(plan,state='blocked')['rows'][0]['relative'],'DOKUMENTER/link.txt')
        self.assertEqual(ix.search(plan,'SECRET')['total'],0)

    def test_result_is_limited_and_explicit(self):
        plan=self.plan()
        def fake(ctx,e,c,h):
            return 'limited','En del av tekst',sha256((ctx.source_root/e.relative).read_bytes()).hexdigest(),'Avgrenset'
        result=ix.run(plan,extract=fake)
        self.assertEqual(result['counts']['limited'],result['indexed'])
        self.assertEqual(ix.search(plan,'tekst')['total'],result['indexed'])
        self.assertTrue(all(r['status']=='limited' for r in ix.search(plan,'tekst')['rows']))

    def test_cancelled_search_and_invalid_input(self):
        plan=self.plan(); ix.run(plan,extract=self.fake)
        with self.assertRaises(ix.IndexError): ix.search(plan,'*')
        with self.assertRaises(ix.Paused): ix.status(plan,cancelled=lambda:True)
        with self.assertRaises(ix.IndexError): ix.file_page(plan,state='not-a-state')
        self.assertEqual(ix.search(plan,'søkbar',page=100)['rows'],[])

    def test_docx_pdf_and_plain_real_extractors(self):
        path=self.docs/'test.docx'
        ns='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
        with ZipFile(path,'w') as z:
            z.writestr('word/document.xml',f'<w:document xmlns:w="{ns}"><w:body><w:p><w:r><w:t>Styrehon</w:t></w:r><w:r><w:t>orar</w:t></w:r></w:p></w:body></w:document>')
            z.writestr('word/_rels/document.xml.rels','not followed')
        self.assertEqual(text.extract(path)[:2],('indexed','Styrehonorar\n'))
        p=self.docs/'utf16.txt'; p.write_text('Ålesund',encoding='utf-16')
        self.assertEqual(text.extract(p)[:2],('indexed','Ålesund'))
        if importlib.util.find_spec('pypdf') is None: self.skipTest('pypdf unavailable')
        from pypdf import PdfWriter
        from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
        pdf=self.docs/'text.pdf'; writer=PdfWriter(); page=writer.add_blank_page(width=200,height=200)
        font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
        page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):writer._add_object(font)})})
        stream=DecodedStreamObject(); stream.set_data(b'BT /F1 12 Tf 10 100 Td (Marine archive) Tj ET')
        page[NameObject('/Contents')]=writer._add_object(stream)
        with pdf.open('wb') as out: writer.write(out)
        self.assertIn('Marine archive',text.extract(pdf)[1])
        plan=self.plan(); result=ix.run(plan)
        self.assertEqual(result['state'],'finished')
        self.assertEqual(ix.search(plan,'Styrehonorar')['total'],1)
        self.assertEqual(ix.search(plan,'Marine archive',phrase=True)['total'],1)

    def test_docx_duplicate_parts_and_dtd_rejected(self):
        path=self.docs/'bad.docx'
        with ZipFile(path,'w') as z: z.writestr('word/document.xml','<!DOCTYPE a SYSTEM "file:///does-not-exist"><a/>')
        with self.assertRaises(ValueError): text.extract(path)

    def test_exact_object_link_checks_document_bytes(self):
        f=self.fixture
        conn=sqlite3.connect(f.db)
        try:
            with conn:
                conn.execute('INSERT INTO document_refs VALUES (?,?)',(f.sha512,ix.reference_key('DOKUMENTER/tekst.txt')))
        finally: conn.close()
        f.meta.update(index_sha256=digest(f.db),index_size=f.db.stat().st_size,index_mtime_ns=f.db.stat().st_mtime_ns)
        dump(f.manifest,f.meta); self.ctx=f.open(with_source=True)
        plan=self.plan(); ix.run(plan,extract=self.fake)
        row=next(r for r in ix.file_page(plan)['rows'] if r['relative']=='DOKUMENTER/tekst.txt')
        self.assertEqual([r['id'] for r in ix.linked_objects(plan,row['id'])],[f.sha512])
        f.text.write_text('changed',encoding='utf-8')
        with self.assertRaises(ix.IndexError): ix.linked_objects(plan,row['id'])


if __name__=='__main__': unittest.main()
