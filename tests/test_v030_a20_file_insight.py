"""A20 read-only viewer and index coverage use real A52/A53 SQLite fixtures."""
from contextlib import closing
import csv
from hashlib import sha256
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from app import document_coverage_v030_a20 as cov
from app import document_index_v027_a53 as ix
from app import file_insight_v030_a20 as files
from app import insight_search_v027_a54 as search
from app import portable_insight_v027_a52 as access
from app.document_scope_v027_a29 import reference_key
from test_v027_a52_portable_insight import Fixture, inventory, digest


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.f=Fixture(self.temp.name)
        self.ctx=self.f.open(with_source=True)

    def extract(self,ctx,entry,cancel,heartbeat):
        value=(ctx.source_root/entry.relative).read_bytes()
        return ('empty' if entry.relative.endswith('tekst.txt') else 'indexed',
                '' if entry.relative.endswith('tekst.txt') else 'syntetisk treff',
                sha256(value).hexdigest(),'test')

    def finished(self):
        p=ix.make_plan(self.ctx)
        return p,ix.run(p,extract=self.extract)

    def test_unknown_and_blocked_counts(self):
        not_started=ix.status(ix.make_plan(self.ctx))
        self.assertFalse(cov.summarize(not_started)['known'])
        self.assertIsNone(cov.summarize(not_started)['omitted'])
        p,s=self.finished()
        combined=cov.combine([s,not_started,None])
        self.assertEqual(combined['known_jobs'],1)
        self.assertEqual(combined['unknown_jobs'],2)
        self.assertEqual(combined['total'],s['total'])
        blocked={**s,'counts':{**s['counts'],'blocked':1}}
        self.assertIsNone(cov.summarize(blocked)['physical'])
        self.assertIsNone(cov.combine([None])['indexed'])

    def test_empty_file_open_and_changed_bytes_rejected(self):
        p,s=self.finished()
        row=ix.file_page(p,state='empty')['rows'][0]
        base=inventory(self.f.root)
        copy=cov.prepare_copy(p,row['id'])
        try:
            self.assertEqual(copy.path.read_bytes(),self.f.text.read_bytes())
            self.assertFalse(copy.path.is_relative_to(self.f.root))
        finally: copy.close()
        self.assertEqual(base,inventory(self.f.root))
        self.f.text.write_bytes(b'x'*self.f.text.stat().st_size)
        with self.assertRaises(ValueError): cov.prepare_copy(p,row['id'])

    def test_retry_atomic_and_resume_retains_good_rows(self):
        p,s=self.finished();ids=[r['id'] for r in ix.file_page(p,state='empty')['rows']]
        before=inventory(self.f.source)
        indexed=ix.file_page(p,state='indexed')['rows']
        with self.assertRaises(ValueError): cov.queue_retry(p,[*ids,indexed[0]['id']])
        self.assertEqual(ix.status(p)['state'],'finished')
        self.assertFalse(cov.retry_history(p,ids[0]))
        self.assertEqual(cov.queue_retry(p,ids),1)
        self.assertEqual(ix.status(p,deep=True)['pending'],1)
        self.assertEqual(cov.retry_history(p,ids[0])[0][1],'empty')
        calls=[]
        def retry(ctx,e,c,h):
            calls.append(e.relative);return 'indexed','ny tekst',digest(ctx.source_root/e.relative),'ok'
        self.assertEqual(ix.run(p,extract=retry)['state'],'finished')
        self.assertEqual(len(calls),1)
        self.assertEqual(ix.search(p,'ny tekst')['total'],1)
        self.assertEqual(inventory(self.f.source),before)
        self.assertEqual(ix.file_page(p,state='indexed')['total'],s['indexed']+1)

    def test_csv_all_pages_and_cancel_exclusive_no_source(self):
        for i in range(ix.PAGE+3):
            (self.f.documents/f'{i:04}.txt').write_text('syntetisk',encoding='utf-8')
        p,s=self.finished()
        target=self.f.root/'dekning.csv'
        count=cov.export(p,target,state='indexed')
        self.assertGreater(count,ix.PAGE)
        with target.open(encoding='utf-8-sig',newline='') as file: rows=list(csv.DictReader(file,delimiter=';'))
        self.assertEqual(len(rows),count);self.assertEqual(set(rows[0]),set(cov.FIELDS))
        self.assertTrue(all(row['status']=='indexed' for row in rows))
        self.assertNotIn('syntetisk treff',target.read_text(encoding='utf-8'))
        with self.assertRaises(FileExistsError): cov.export(p,target)
        with self.assertRaises(ValueError): cov.export(p,self.f.source/'denied.csv')
        with self.assertRaises(ValueError): cov.export(p,self.f.work/'denied.csv')
        cancel=self.f.root/'cancel.csv'
        with self.assertRaises((ValueError,sqlite3.Error)): cov.export(p,cancel,cancelled=lambda:True)
        self.assertFalse(cancel.exists())
        for value in ('=1',' +1','@val','-calc','\tdata','\n=1'):
            self.assertTrue(cov.csv_cell(value).startswith("'"))

    def test_combined_export_keeps_unknown_job(self):
        p,s=self.finished()
        target=self.f.root/'combined.csv'
        n,unknown=cov.export_many(((self.ctx.job_id,p,s,''),('offline',None,None,'frakoblet')),target,state='empty')
        self.assertEqual((n,unknown),(1,1))
        with target.open(encoding='utf-8-sig',newline='') as handle:
            rows=list(csv.DictReader(handle,delimiter=';'))
        self.assertEqual(rows[-1]['job_id'],'offline')
        self.assertEqual(rows[-1]['status'],'unknown')
        self.assertEqual(rows[-1]['relative'],'')
        self.assertEqual(rows[-1]['size'],'')

    def test_filtered_search_has_exact_paging_and_unlinked_excluded(self):
        # A52 fixture does not populate document_refs by default.
        with closing(sqlite3.connect(self.f.db)) as conn,conn:
            conn.execute('INSERT INTO document_refs VALUES(?,?)',(self.f.good,reference_key('DOKUMENTER/sub/test.pdf')))
        self.f.rehash_manifest();self.ctx=self.f.open(with_source=True)
        p,s=self.finished()
        basis=search.SearchBasis(self.ctx,None,p,{key:{'state':'available','label':'syntetisk'} for key in search.SOURCES})
        result=search.search_source(basis,search.DOCUMENTS,'syntetisk',part=2)
        self.assertEqual(result['total'],1)
        self.assertEqual(result['rows'][0]['relative'],'DOKUMENTER/sub/test.pdf')
        self.assertEqual(search.search_source(basis,search.DOCUMENTS,'syntetisk',part=self.f.part_b)['total'],0)
        self.assertIsNone(search.search_source(basis,search.SOURCES[1],'syntetisk',part=2)['total'])
        obj=search.search_source(basis,search.OBJECTS,'mappe',kind='mappe',part=self.f.part_b)
        self.assertTrue(all(r['kind']=='mappe' and r['part_id']==self.f.part_b for r in obj['rows']))

    def test_observed_result_copy_and_unsafe_type(self):
        path=self.f.work/'report.pdf'; path.write_bytes(self.f.pdf.read_bytes())
        c=files.copy_artifact(self.f.work,path.name)
        try:
            self.assertFalse(c.attested);self.assertEqual(c.digest,digest(path))
        finally:c.close()
        c=files.copy_artifact(self.f.work,path.name,digest(path))
        try:self.assertTrue(c.attested)
        finally:c.close()
        with self.assertRaises(ValueError): files.copy_artifact(self.f.work,path.name,'0'*64)
        program=self.f.work/'bad.exe';program.write_bytes(b'MZ')
        with self.assertRaises(ValueError): files.copy_artifact(self.f.work,program.name)
        with self.assertRaises(ValueError): files.viewer_command(program,self.f.root/'cache'/'sample.pdf',(self.f.work,))

    def test_office_copy_checks_container_and_blocks_macro(self):
        from zipfile import ZipFile
        path=self.f.work/'test.docx'
        with ZipFile(path,'w') as z:
            z.writestr('[Content_Types].xml','<Types/>')
            z.writestr('word/document.xml','<document/>')
        c=files.copy_artifact(self.f.work,path.name,digest(path))
        try: self.assertEqual(c.path.read_bytes(),path.read_bytes())
        finally: c.close()
        with ZipFile(path,'a') as z: z.writestr('word/vbaProject.bin',b'macro fixture')
        with self.assertRaisesRegex(ValueError,'makroprosjekt'):
            files.copy_artifact(self.f.work,path.name)


class QtCoverageTests(unittest.TestCase):
    def test_selection_and_retry_are_explicit(self):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            self.skipTest('PySide6 ikke installert')
        import os
        if os.name!='nt' and not os.environ.get('DISPLAY') and not os.environ.get('QT_QPA_PLATFORM'):
            os.environ['QT_QPA_PLATFORM']='offscreen'
        from gui_qt.document_index_v027_a53 import CoverageDialog
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as temp:
            f=Fixture(temp);p=ix.make_plan(f.open(with_source=True))
            def fake(ctx,e,c,h):
                return 'empty','',digest(ctx.source_root/e.relative),'syntetisk'
            ix.run(p,extract=fake)
            # Worker orchestration is tested separately. Exercise actual table
            # selection and button state with a synchronous read here.
            with patch('gui_qt.document_index_v027_a53._run',side_effect=lambda parent,title,task:task(lambda:False,lambda *_:None)):
                dlg=CoverageDialog(p)
                try:
                    dlg._load()
                    self.assertFalse(dlg.open_file.isEnabled())
                    index=next(i for i,r in enumerate(dlg.rows) if r['status']=='empty')
                    dlg.table.selectRow(index);app.processEvents()
                    self.assertTrue(dlg.open_file.isEnabled())
                    self.assertTrue(dlg.retry.isEnabled())
                    dlg.table.clearSelection();app.processEvents()
                    self.assertFalse(dlg.retry.isEnabled())
                    dlg.read_only=True;dlg.table.selectRow(index);app.processEvents()
                    self.assertFalse(dlg.retry.isEnabled())
                finally:dlg.close()


if __name__=='__main__':unittest.main()
