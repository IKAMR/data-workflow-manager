"""A52: read the exact existing A37 projection, without a writable job.

The isolated fixture mirrors the published SQLite schema. A separate real A37
builder integration test guards compatibility in the complete repository.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
from hashlib import sha256, sha512
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app import portable_insight_v027_a52 as access
from noark5_workflow.analysis.depot_annotations import record_depot_annotation
from noark5_workflow.core.identity import UserIdentity

ROOT = Path(__file__).resolve().parents[1]


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inventory(root):
    return {p.relative_to(root).as_posix(): digest(p) for p in root.rglob('*') if p.is_file() and not p.is_symlink()}


class Fixture:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.work = self.root/'Work'; self.source = self.root/'Source'
        self.work.mkdir(); self.source.mkdir()
        self.xml = self.source/'arkivstruktur.xml'
        self.xml.write_text('<arkiv><systemID>a</systemID></arkiv>', encoding='utf-8')
        self.documents = self.source/'DOKUMENTER'; self.documents.mkdir()
        self.pdf = self.documents/'sub'/'test.pdf'; self.pdf.parent.mkdir()
        self.pdf.write_bytes(b'%PDF-1.4\nfixture\n%%EOF\n')
        self.text = self.documents/'tekst.txt'; self.text.write_bytes('Dokumenttekst Ø'.encode('utf-8'))
        self.bad = self.documents/'bad.pdf'; self.bad.write_bytes(b'not a pdf')
        self.exe = self.documents/'program.exe'; self.exe.write_bytes(b'MZnot executable fixture')
        self.report_relative = access.REPORT_DIR+'/JOB-001__r1/depot_validation_report.json'
        self.report = self.work/self.report_relative
        self.manifest_relative = access.INDEX_DIR+'/'+'a'*32+'.json'
        self.manifest = self.work/self.manifest_relative; self.db = self.manifest.with_suffix('.sqlite')
        self.doc = {'report_type':'noark5_depot_validation','run_id':'r1','archive_parts':[],
                    'delivery_validation':{'complete':True,'source_sha256':digest(self.xml),'version':'5.0'}}
        self.job = {'file_type':'dwm-work-job','job_uid':'uid-1','job':{'job_id':'JOB-001','name':'Testarkiv','source_extraction':str(self.source)}}
        dump(self.work/'job.json', self.job); dump(self.report,self.doc)
        dump(self.report.with_name('artifact_manifest.json'),{'job_uid':'uid-1','job_id':'JOB-001','run_id':'r1'})
        self.rows=[]
        def add(parent, part, kind, native, title='', status='', fields=None, *, legacy=0, ref_count=0):
            ident=len(self.rows)+1
            fields=dict(fields or {})
            if native: fields.setdefault('systemID',native)
            if title: fields.setdefault('tittel',title)
            blob=' '.join((native,title,kind,*fields.keys(),*map(str,fields.values()))).casefold()
            fields['_dwm_projection']={'legacy_id':legacy,'reference_count':ref_count,'fields_truncated':False}
            self.rows.append((ident,parent,ident if kind=='arkivdel' else part,kind,kind,'',native,title,status,ident*2,json.dumps(fields,ensure_ascii=False),blob))
            return ident
        def doc_fields(path, ref, *, algorithm='SHA-256', checksum=None):
            return {'referanseDokumentfil':ref,'sjekksum':checksum or digest(path),
                    'sjekksumAlgoritme':algorithm,'filstoerrelse':str(path.stat().st_size),
                    'variantformat':'Arkivformat','versjonsnummer':'1'}
        add(0,0,'arkiv','a','Arkiv',legacy=1)
        self.part_a=add(1,0,'arkivdel','pA','Lik tittel',legacy=2)
        add(2,2,'klassifikasjonssystem','sys','Klassifikasjon')
        add(3,2,'klasse','k','Klasse')
        self.folder_a=add(4,2,'mappe','dup','Ålesund sak','Avsluttet',{'mappeID':'2024/001'})
        self.registration=add(5,2,'registrering','r1','Journalpost','Arkivert',{'registreringsID':'J-001','journalpostnummer':'10','journalstatus':'Arkivert'})
        self.description=add(6,2,'dokumentbeskrivelse','d1','Hoveddokument',fields={'dokumentstatus':'Dokumentet er ferdigstilt'})
        self.good=add(7,2,'dokumentobjekt','o1','DOKUMENTER/sub/test.pdf',fields=doc_fields(self.pdf,'DOKUMENTER/sub/test.pdf'),ref_count=1)
        self.repeat=add(7,2,'dokumentobjekt','o2','DOKUMENTER/sub/test.pdf',fields=doc_fields(self.pdf,'./dokumenter/sub/test.pdf'),ref_count=1)
        self.traversal=add(7,2,'dokumentobjekt','o3',fields=doc_fields(self.pdf,'DOKUMENTER/../test.pdf'),ref_count=1)
        self.weak=add(7,2,'dokumentobjekt','o4',fields=doc_fields(self.pdf,'DOKUMENTER/sub/test.pdf',algorithm='MD5',checksum='0'*32),ref_count=1)
        self.multiple=add(7,2,'dokumentobjekt','o5',fields=doc_fields(self.pdf,'DOKUMENTER/sub/test.pdf'),ref_count=2)
        self.part_b=add(1,0,'arkivdel','pB','Lik tittel',legacy=3)
        self.folder_b=add(self.part_b,self.part_b,'mappe','dup','Ålesund sak','Avsluttet',{'mappeID':'2024/002'},legacy=4)
        r=add(self.folder_b,self.part_b,'registrering','r2','Annen journalpost','Journalført',{'journalstatus':'Journalført'},legacy=5)
        d=add(r,self.part_b,'dokumentbeskrivelse','d2','Vedlegg')
        self.sha512=add(d,self.part_b,'dokumentobjekt','o6','DOKUMENTER/tekst.txt',fields=doc_fields(self.text,'DOKUMENTER/tekst.txt',algorithm='SHA-512',checksum=sha512(self.text.read_bytes()).hexdigest()),ref_count=1)
        self.missing=add(d,self.part_b,'dokumentobjekt','o7',fields=doc_fields(self.text,'DOKUMENTER/mangler.txt'),ref_count=1)
        self.executable=add(d,self.part_b,'dokumentobjekt','o8',fields=doc_fields(self.exe,'DOKUMENTER/program.exe'),ref_count=1)
        self.header=add(d,self.part_b,'dokumentobjekt','o9',fields=doc_fields(self.bad,'DOKUMENTER/bad.pdf'),ref_count=1)
        self.reserved=add(d,self.part_b,'dokumentobjekt','o10',fields=doc_fields(self.pdf,'DOKUMENTER/CON .pdf'),ref_count=1)
        self.manifest.parent.mkdir(parents=True)
        with sqlite3.connect(self.db) as conn:
            conn.execute('CREATE TABLE objects (id INTEGER PRIMARY KEY, parent_id INTEGER NOT NULL, part_id INTEGER NOT NULL, kind TEXT NOT NULL, xml_tag TEXT NOT NULL, xsi_type TEXT NOT NULL, native_id TEXT NOT NULL, title TEXT NOT NULL, status TEXT NOT NULL, line INTEGER NOT NULL, fields TEXT NOT NULL, search_blob TEXT NOT NULL)')
            conn.execute('CREATE INDEX objects_by_parent ON objects(parent_id,id)')
            conn.execute('CREATE INDEX objects_by_part ON objects(part_id,id)')
            conn.execute('CREATE INDEX objects_by_kind ON objects(kind,id)')
            conn.execute('CREATE TABLE document_refs (object_id INTEGER PRIMARY KEY, ref_key TEXT NOT NULL)')
            conn.executemany('INSERT INTO objects VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',self.rows)
        # sqlite3 context manager commits but does not necessarily close. Ensure
        # the fixture database is closed before copying on Windows.
        conn.close()
        self.meta={'model_id':access.MODEL,'projection':access.PROJECTION,'complete':True,'job_uid':'uid-1',
                   'report_sha256':digest(self.report),'source_sha256':digest(self.xml),
                   'expected_source_sha256':digest(self.xml),'source_binding':'work_sha256_verified',
                   'source_path':str(self.xml),'source_signature':[0,0,0,0],
                   'index_relative_path':self.db.relative_to(self.work).as_posix(),
                   'index_size':self.db.stat().st_size,'index_mtime_ns':self.db.stat().st_mtime_ns,
                   'index_sha256':digest(self.db),'row_count':len(self.rows),'counts_by_kind':dict(Counter(r[3] for r in self.rows)),
                   'automatic_approval':False}
        dump(self.manifest,self.meta)

    def open(self, with_source=False, **kwargs):
        ctx=access.open_context(self.work,self.report_relative,self.manifest_relative,**kwargs)
        return access.bind_source(ctx,self.xml) if with_source else ctx

    def rehash_manifest(self):
        self.meta.update(index_sha256=digest(self.db),index_size=self.db.stat().st_size,report_sha256=digest(self.report))
        dump(self.manifest,self.meta)


class PortableTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.f=Fixture(temp.name)

    def test_open_metadata_only_never_follows_old_source(self):
        f=self.f; before=inventory(f.root); ctx=f.open()
        self.assertIsNone(ctx.source); self.assertIsNone(ctx.source_root)
        self.assertIn('Ingen Source',ctx.source_status)
        self.assertEqual(access.search_page(ctx)['total'],len(f.rows))
        self.assertFalse(access.document_info(ctx,f.good)['available'])
        with self.assertRaisesRegex(access.AccessError,'Ingen XML'): ctx.xml_ref()
        with self.assertRaisesRegex(access.AccessError,'ingen fallback'): access.prepare_document(ctx,f.good)
        self.assertEqual(before,inventory(f.root))

    def test_moved_copy_different_timestamps_and_no_joblist(self):
        f=self.f; work=f.root/'Moved Work'; source=f.root/'Moved Source'
        shutil.copytree(f.work,work); shutil.copytree(f.source,source)
        db=work/f.db.relative_to(f.work); xml=source/f.xml.name
        os.utime(db,(1000000000,1000000000)); os.utime(xml,(1000000001,1000000001))
        before=inventory(f.root)
        ctx=access.open_context(work,f.report_relative,f.manifest_relative)
        self.assertEqual(ctx.index.digest,f.meta['index_sha256'])
        ctx=access.bind_source(ctx,xml); self.assertEqual(ctx.source_root,source.resolve())
        self.assertEqual(access.search_page(ctx)['total'],len(f.rows))
        copy=access.prepare_document(ctx,f.good)
        try:
            self.assertEqual(copy.path.read_bytes(),f.pdf.read_bytes()); self.assertFalse(copy.path.is_relative_to(work)); self.assertFalse(copy.path.is_relative_to(source))
            folder=copy.path.parent
        finally: copy.close()
        self.assertFalse(folder.exists()); self.assertEqual(before,inventory(f.root))

    def test_global_casefold_exact_and_field_specific(self):
        f=self.f; ctx=f.open()
        self.assertEqual(access.search_page(ctx,access.Search(text='ÅLESUND'))['total'],2)
        self.assertEqual(access.search_page(ctx,access.Search(text='2024/001',field='case',exact=True))['rows'][0]['id'],f.folder_a)
        self.assertEqual(access.search_page(ctx,access.Search(text='J-001',field='registration',exact=True))['total'],1)
        self.assertEqual(access.search_page(ctx,access.Search(text='10',field='journalpost',exact=True))['total'],1)
        self.assertEqual(access.search_page(ctx,access.Search(text='ferdigstilt',field='status'))['rows'][0]['id'],f.description)
        self.assertGreaterEqual(access.search_page(ctx,access.Search(text='test.pdf',field='file'))['total'],4)
        self.assertEqual(access.search_page(ctx,access.Search(text="' OR 1=1 --"))['total'],0)
        with self.assertRaises(access.AccessError): access.search_page(ctx,access.Search(exact=True))

    def test_children_subtree_and_exact_archive_part(self):
        f=self.f; ctx=f.open()
        self.assertEqual(len(access.parts(ctx)),2)
        self.assertEqual(access.search_page(ctx,access.Search(scope='children',anchor=f.part_a))['total'],1)
        self.assertEqual(access.search_page(ctx,access.Search(scope='descendants',anchor=f.part_a,kind='mappe'))['rows'][0]['id'],f.folder_a)
        self.assertEqual(access.search_page(ctx,access.Search(part=f.part_b,kind='mappe'))['rows'][0]['id'],f.folder_b)
        self.assertEqual(access.search_page(ctx,access.Search(scope='descendants',anchor=f.part_a,part=f.part_b))['total'],0)
        with self.assertRaises(access.AccessError): access.search_page(ctx,access.Search(part=f.folder_a))

    def test_sort_paging_and_exact_location(self):
        f=self.f; ctx=f.open(); spec=access.Search(size=2,sort='title')
        all_ids=[]
        first=access.search_page(ctx,spec)
        for i in range(first['pages']):
            result=access.search_page(ctx,replace(spec,page=i)); all_ids.extend(x['id'] for x in result['rows'])
        self.assertEqual(len(all_ids),len(set(all_ids))); self.assertEqual(set(all_ids),{r[0] for r in f.rows})
        spec=access.locate(ctx,f.multiple,size=2); self.assertIn(f.multiple,{r['id'] for r in access.search_page(ctx,spec)['rows']})
        row=access.object_detail(ctx,f.folder_b); self.assertFalse(row['id_is_unique']); self.assertEqual(row['ancestors'][-1]['id'],f.part_b)
        empty=access.search_page(ctx,access.Search(text='not found',page=99)); self.assertEqual((empty['total'],empty['page'],empty['pages']),(0,0,0))

    def test_bad_filters_cancel_and_no_sqlite_writes(self):
        f=self.f; before=inventory(f.root); ctx=f.open()
        for spec in (access.Search(size=251),access.Search(scope='bad'),access.Search(sort='id;DROP TABLE objects'),access.Search(anchor=True),access.Search(text='x'*241)):
            with self.subTest(spec=spec), self.assertRaises(access.AccessError): access.search_page(ctx,spec)
        with self.assertRaisesRegex(access.AccessError,'avbrutt'): access.search_page(ctx,cancelled=lambda:True)
        with access._connection(ctx) as conn:
            with self.assertRaises(sqlite3.Error): conn.execute('DELETE FROM objects')
        self.assertEqual(before,inventory(f.root))

    def test_reject_foreign_job_and_report_revision(self):
        f=self.f; f.meta['job_uid']='another-job'; dump(f.manifest,f.meta)
        with self.assertRaises(access.AccessError): f.open()
        f.meta['job_uid']='uid-1'; dump(f.manifest,f.meta)
        f.doc['run_id']='new-revision'; dump(f.report,f.doc)
        with self.assertRaises(access.AccessError): f.open()

    def test_changed_index_and_sidecars(self):
        f=self.f; ctx=f.open(); side=f.db.with_name(f.db.name+'-wal'); side.write_bytes(b'')
        with self.assertRaisesRegex(access.AccessError,'sidefiler'): access.search_page(ctx)
        with self.assertRaises(access.AccessError): f.open()
        side.unlink()
        with f.db.open('ab') as out: out.write(b'changed')
        with self.assertRaises(access.AccessError): f.open()
        with self.assertRaises(access.AccessError): access.search_page(ctx)

    def test_bad_sqlite_even_if_digest_redeclared(self):
        f=self.f; f.db.write_bytes(b'invalid sqlite'); f.rehash_manifest()
        with self.assertRaises(access.AccessError): f.open()

    def test_missing_manifest_incomplete_and_old_projection(self):
        f=self.f; f.meta['complete']=False; dump(f.manifest,f.meta)
        with self.assertRaises(access.AccessError): f.open()
        f.meta['complete']=True; f.meta.pop('projection'); dump(f.manifest,f.meta)
        with self.assertRaises(access.AccessError): f.open()
        f.manifest.unlink()
        with self.assertRaises(access.AccessError): f.open()
        self.assertFalse(f.manifest.exists())

    def test_path_binding_and_relative_selection(self):
        f=self.f
        self.assertEqual(access.relative_selection(f.work.resolve(),f.report),f.report_relative)
        with self.assertRaises(access.AccessError): access.relative_selection(f.work,f.xml)
        with self.assertRaises(access.AccessError): access.open_context(f.work,'../Source/arkivstruktur.xml',f.manifest_relative)
        with self.assertRaises(access.AccessError): access.open_context(f.work,f.report_relative,'../foreign.json')
        # Actual Windows aliases (8.3 if present) normalize to the selected root.
        if os.name=='nt':
            import ctypes
            output=ctypes.create_unicode_buffer(32768)
            if ctypes.windll.kernel32.GetShortPathNameW(str(f.work),output,len(output)):
                short=Path(output.value)
                self.assertEqual(access.relative_selection(f.work,short/f.report_relative),f.report_relative)

    def test_wrong_xml_source_and_detach(self):
        f=self.f; ctx=f.open(); other=f.root/'Other'; other.mkdir(); xml=other/f.xml.name; xml.write_bytes(b'<arkiv/>')
        with self.assertRaisesRegex(access.AccessError,'annen SHA'): access.bind_source(ctx,xml)
        ctx=access.bind_source(ctx,f.xml); self.assertTrue(access.document_info(ctx,f.good)['can_open'])
        detached=access.detach_source(ctx); self.assertFalse(access.document_info(detached,f.good)['can_open'])
        f.xml.write_bytes(b'<arkiv changed="true"/>')
        with self.assertRaises(access.AccessError): access.prepare_document(ctx,f.good)
        with self.assertRaises(access.AccessError): ctx.xml_ref()

    def test_unattested_historical_index_can_only_read_metadata_and_xml(self):
        f=self.f; f.doc['delivery_validation']['complete']=False; dump(f.report,f.doc)
        f.meta['source_binding']='current_source_only'; f.meta['expected_source_sha256']=None; f.rehash_manifest()
        ctx=f.open(with_source=True); self.assertFalse(ctx.source_attested)
        self.assertEqual(ctx.xml_ref().expected,digest(f.xml))
        self.assertFalse(access.document_info(ctx,f.good)['can_open'])
        with self.assertRaisesRegex(access.AccessError,'Historisk XML-binding'): access.prepare_document(ctx,f.good)

    def test_repeated_reference_is_not_ambiguous_per_object(self):
        f=self.f; ctx=f.open(with_source=True); before=inventory(f.root)
        for ident in (f.good,f.repeat,f.sha512):
            self.assertTrue(access.document_info(ctx,ident)['can_open'])
            copy=access.prepare_document(ctx,ident)
            try:
                self.assertEqual(copy.path.read_bytes(),f.text.read_bytes() if ident==f.sha512 else f.pdf.read_bytes())
            finally: copy.close()
        self.assertEqual(before,inventory(f.root))

    def test_document_unavailable_unsafe_unsupported_or_weak(self):
        f=self.f; ctx=f.open(with_source=True)
        for ident in (f.traversal,f.weak,f.multiple,f.missing,f.executable,f.reserved):
            with self.subTest(ident=ident):
                self.assertFalse(access.document_info(ctx,ident)['can_open'])
                with self.assertRaises((ValueError,OSError)): access.prepare_document(ctx,ident)
        with self.assertRaisesRegex(access.AccessError,'Filheader'): access.prepare_document(ctx,f.header)
        (f.source/'DOKUMENT').mkdir()
        self.assertFalse(access.document_info(ctx,f.good)['can_open'])
        with self.assertRaises(ValueError): access.prepare_document(ctx,f.good)

    def test_changed_document_same_size_and_size_mismatch(self):
        f=self.f; ctx=f.open(with_source=True); old=f.pdf.read_bytes()
        f.pdf.write_bytes(old.replace(b'fixture',b'changed'))
        with self.assertRaisesRegex(access.AccessError,'sjekksum'): access.prepare_document(ctx,f.good)
        f.pdf.write_bytes(old+b'extra')
        self.assertFalse(access.document_info(ctx,f.good)['can_open'])
        with self.assertRaisesRegex(access.AccessError,'Filstørrelse'): access.prepare_document(ctx,f.good)

    def test_symlink_rejected_even_to_correct_bytes(self):
        f=self.f; ctx=f.open(with_source=True); outside=f.root/'outside.pdf'; outside.write_bytes(f.pdf.read_bytes()); f.pdf.unlink()
        try: f.pdf.symlink_to(outside)
        except OSError: self.skipTest('Symbolic links are unavailable on this host')
        self.assertFalse(access.document_info(ctx,f.good)['can_open'])
        with self.assertRaises(ValueError): access.prepare_document(ctx,f.good)
        self.assertEqual(outside.read_bytes(),b'%PDF-1.4\nfixture\n%%EOF\n')

    def test_exact_direct_history_preserves_other_records(self):
        f=self.f; user=UserIdentity('u','reviewer','Reviewer','')
        target='analysis-a37:'+json.dumps([digest(f.xml),f.good,'dokumentobjekt'],separators=(',',':'))
        rec=record_depot_annotation(f.report,annotation_type='note',text='Direkte',user=user,view_id='analysis',target_type='noark5_object',target_id=target)
        legacy='analysis-a5:'+json.dumps([digest(f.xml),4,'mappe'],separators=(',',':'))
        old=record_depot_annotation(f.report,annotation_type='question',text='Eldre',user=user,view_id='analysis',target_type='noark5_object',target_id=legacy)
        before=inventory(f.root); ctx=f.open()
        self.assertEqual(access.object_history(ctx,{'id':f.good})[0],(rec,))
        self.assertEqual(access.object_history(ctx,{'id':f.folder_b})[0],(old,))
        self.assertEqual(access.object_history(ctx,{'id':f.repeat})[0],())
        self.assertEqual(before,inventory(f.root))

    def test_temp_location_not_in_preserved_roots(self):
        f=self.f; ctx=f.open(with_source=True)
        with patch.object(access.tempfile,'gettempdir',return_value=str(f.work)):
            with self.assertRaisesRegex(access.AccessError,'midlertidig mappe'): access.prepare_document(ctx,f.good)
            with self.assertRaises(access.AccessError): ctx.report_ref()

    def test_matching_manifest_choices_do_not_choose_latest(self):
        f=self.f; other=f.manifest.with_name('b'*32+'.json')
        alternate={**f.meta,'index_relative_path':other.with_suffix('.sqlite').relative_to(f.work).as_posix()}
        shutil.copy2(f.db,other.with_suffix('.sqlite')); dump(other,alternate)
        foreign=f.manifest.with_name('c'*32+'.json'); dump(foreign,{**alternate,'job_uid':'foreign','index_relative_path':foreign.with_suffix('.sqlite').relative_to(f.work).as_posix()})
        old=f.manifest.with_name('d'*32+'.json'); dump(old,{**alternate,'report_sha256':'0'*64,'index_relative_path':old.with_suffix('.sqlite').relative_to(f.work).as_posix()})
        before=inventory(f.root); options=access.index_choices(f.work,f.report_relative)
        self.assertEqual({r['relative'] for r in options},{f.manifest_relative,other.relative_to(f.work).as_posix()})
        self.assertEqual(before,inventory(f.root))
        ctx=access.open_context(f.work,f.report_relative,other.relative_to(f.work).as_posix())
        self.assertEqual(ctx.index_manifest.relative,other.relative_to(f.work).as_posix())

    def test_real_a37_builder_if_checkout_available(self):
        try: from app import noark_object_browser_v027_a5 as objects
        except ImportError as exc:
            if not (ROOT/'app/noark_object_browser_v027_a5.py').is_file(): self.skipTest('Complete A37 checkout not available')
            raise exc
        f=self.f
        # Exact A37 builder, not a second XML parser. The resolver is patched
        # solely to point to this explicit synthetic Source.
        f.xml.write_text('<arkiv><systemID>a</systemID><arkivdel><systemID>p</systemID><mappe><systemID>m</systemID><tittel>Test</tittel><registrering><systemID>r</systemID><dokumentbeskrivelse><systemID>d</systemID><dokumentobjekt><referanseDokumentfil>DOKUMENTER/sub/test.pdf</referanseDokumentfil><sjekksum>'+digest(f.pdf)+'</sjekksum><sjekksumAlgoritme>SHA-256</sjekksumAlgoritme><filstoerrelse>'+str(f.pdf.stat().st_size)+'</filstoerrelse></dokumentobjekt></dokumentbeskrivelse></registrering></mappe></arkivdel></arkiv>',encoding='utf-8')
        f.doc['delivery_validation']['source_sha256']=digest(f.xml); dump(f.report,f.doc)
        snapshot=SimpleNamespace(work=f.work,report_path=f.report,job_uid='uid-1',job_id='JOB-001',report=f.doc)
        with patch.object(objects,'_source',return_value=f.xml):
            meta=objects.build_object_index(snapshot,expanded=True,reuse=False)
        rel=meta['index_relative_path'][:-7]+'.json'
        ctx=access.bind_source(access.open_context(f.work,f.report_relative,rel),f.xml)
        result=access.search_page(ctx,access.Search(kind='dokumentobjekt'))
        self.assertEqual(result['total'],1); copy=access.prepare_document(ctx,result['rows'][0]['id'])
        try: self.assertEqual(copy.path.read_bytes(),f.pdf.read_bytes())
        finally: copy.close()


if __name__=='__main__': unittest.main()
