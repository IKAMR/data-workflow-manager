"""Synthetic transfer regressions; no actual Windows mapping/Robocopy needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4
import hashlib
import json
import shutil
import sqlite3
import os

from app import verified_transfer_v030_a25 as t


class TransferTests(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.source=self.root/'source';self.source.mkdir()
        self.parent=self.root/'destination';self.parent.mkdir()
        self.base=self.root/'runtime';self.base.mkdir()
        (self.source/'a.bin').write_bytes(b'one')
        (self.source/'b.bin').write_bytes(b'two')
        (self.source/'nested').mkdir()
        (self.source/'nested'/'empty').mkdir()
        (self.source/'nested'/'file.txt').write_bytes(b'three')
    def plan(self,**kwargs):
        return t.prepare(self.base,self.source,self.parent,role='working_copy',**kwargs)
    def target(self,p,rel=''):
        return Path(p['target'])/'payload'/rel
    def test_plan_is_read_only_and_exact_selected_copy(self):
        p=self.plan(selection=['nested','a.bin'])
        self.assertEqual((p['files'],p['bytes'],p['dirs']),(2,8,2))
        self.assertFalse(Path(p['target']).exists())
        self.assertFalse(list(self.parent.iterdir()))
        summary=t.run(p['folder'])
        self.assertEqual(summary['status'],'verified')
        self.assertEqual(self.target(p,'a.bin').read_bytes(),b'one')
        self.assertFalse(self.target(p,'b.bin').exists())
        self.assertTrue(self.target(p,'nested/empty').is_dir())
        self.assertEqual((self.source/'nested/file.txt').read_bytes(),b'three')
        log=Path(summary['log'])
        rows=[json.loads(x) for x in log.read_text(encoding='utf-8').splitlines()]
        self.assertEqual(len([x for x in rows if x['event']=='file_verified']),2)
        mirror=Path(p['target'])/'evidence'/('attempt-'+summary['attempt_id'])
        self.assertTrue((mirror/'kopilogg.jsonl').is_file())
        self.assertTrue(list(mirror.glob('*_premis.xml')))
        self.assertEqual(summary['antivirus'],'not_run')
        self.assertEqual(summary['preservation_approval'],'not_granted')
        self.assertEqual(hashlib.sha256((Path(p['target'])/'evidence/manifest.jsonl').read_bytes()).hexdigest(),p['manifest_sha256'])
    def test_repeat_reverifies_and_does_not_write_published_file(self):
        p=self.plan();first=t.run(p['folder'])
        stamp=self.target(p,'a.bin').stat().st_mtime_ns
        with patch.object(t,'python_copy',side_effect=AssertionError('must not copy')):
            second=t.run(p['folder'])
        self.assertEqual((first['status'],second['status'],second['copied'],second['reused']),
                         ('verified','verified',0,3))
        self.assertEqual(self.target(p,'a.bin').stat().st_mtime_ns,stamp)
        self.assertNotEqual(first['attempt_id'],second['attempt_id'])
        self.assertEqual(len(list(Path(p['folder']).glob('attempt-*/sammendrag.json'))),2)
    def test_failover_and_retry(self):
        p=self.plan();original=t.python_copy
        def fail(source,partial,cancelled):
            if source.name=='a.bin':raise OSError('synthetic read failure')
            original(source,partial,cancelled)
        with patch.object(t,'python_copy',side_effect=fail):
            first=t.run(p['folder'])
        self.assertEqual((first['status'],first['failed'],first['copied']),('partial',1,2))
        self.assertFalse(self.target(p,'a.bin').exists())
        self.assertTrue(self.target(p,'b.bin').is_file())
        second=t.run(p['folder'])
        self.assertEqual((second['status'],second['copied'],second['reused']),('verified',1,2))
    def test_cancel_and_resume(self):
        p=self.plan();flag=[False]
        def progress(done,total,text):
            if done==1:flag[0]=True
        first=t.run(p['folder'],cancelled=lambda:flag[0],progress=progress)
        self.assertEqual((first['status'],first['copied']),('cancelled',1))
        second=t.run(p['folder'])
        self.assertEqual((second['status'],second['copied'],second['reused']),('verified',2,1))
    def test_changed_target_is_never_overwritten(self):
        p=self.plan();t.run(p['folder'])
        dest=self.target(p,'b.bin');dest.write_bytes(b'changed')
        summary=t.run(p['folder'])
        self.assertEqual(summary['status'],'partial')
        self.assertEqual(dest.read_bytes(),b'changed')
    def test_source_change_and_new_file_are_not_verified(self):
        p=self.plan()
        (self.source/'a.bin').write_bytes(b'changed')
        result=t.run(p['folder'])
        self.assertEqual(result['status'],'partial')
        self.assertFalse(self.target(p,'a.bin').exists())
        p2=self.plan()
        (self.source/'new').write_bytes(b'new')
        result2=t.run(p2['folder'])
        self.assertEqual(result2['status'],'failed')
        self.assertIn('kilde',result2['error'])
    def test_target_collision_and_extra_file(self):
        p=self.plan()
        Path(p['target']).mkdir();(Path(p['target'])/'existing').write_bytes(b'untouched')
        self.assertEqual(t.run(p['folder'])['status'],'failed')
        self.assertEqual((Path(p['target'])/'existing').read_bytes(),b'untouched')
        p=self.plan();t.run(p['folder'])
        self.target(p,'extra').write_bytes(b'other')
        self.assertEqual(t.run(p['folder'])['status'],'failed')
        self.assertEqual(self.target(p,'extra').read_bytes(),b'other')
    def test_manifest_tamper_guard(self):
        p=self.plan()
        with (Path(p['folder'])/'manifest.jsonl').open('a',encoding='utf-8') as f:f.write('{}\n')
        self.assertEqual(t.run(p['folder'])['status'],'failed')
        self.assertFalse(Path(p['target']).exists())
        p=self.plan()
        db=sqlite3.connect(Path(p['folder'])/'manifest.sqlite')
        try:
            with db:db.execute("UPDATE entries SET sha256='bad' WHERE relative='a.bin'")
        finally:db.close()
        self.assertEqual(t.run(p['folder'])['status'],'failed')
        self.assertFalse(Path(p['target']).exists())
    def test_capacity_and_protected_roots(self):
        with self.assertRaises(ValueError):t.prepare(self.base,self.source,self.source,role='working_copy')
        with self.assertRaises(ValueError):self.plan(protected=[self.parent])
        p=self.plan()
        with patch.object(t.shutil,'disk_usage',return_value=__import__('types').SimpleNamespace(free=1)):
            r=t.run(p['folder'])
        self.assertEqual(r['status'],'failed');self.assertIn('plass',r['error'])
        self.assertFalse(Path(p['target']).exists())
    def test_source_and_target_links_refused(self):
        link=self.source/'link'
        try:link.symlink_to(self.parent,target_is_directory=True)
        except (OSError,NotImplementedError):self.skipTest('Symlink unavailable')
        with self.assertRaises(ValueError):self.plan()
        link.unlink()
        p=self.plan()
        # Owned target marker may exist, but a substituted payload is unsafe.
        target=Path(p['target']);target.mkdir()
        t.write_json(target/'transfer.json',dict(id=p['id'],manifest_sha256=p['manifest_sha256']))
        (target/'payload').symlink_to(self.source,target_is_directory=True)
        self.assertEqual(t.run(p['folder'])['status'],'failed')
        self.assertEqual((self.source/'a.bin').read_bytes(),b'one')
    def test_existing_workspace_registration_not_copy_or_approval(self):
        cat=t.WorkspaceCatalog(self.base)
        key=cat.register(self.parent,'quarantine','sample','Existing')
        self.assertEqual(cat.register(self.parent,'quarantine','sample','Existing'),key)
        self.assertTrue(cat.resolve(key)[0].samefile(self.parent))
        self.assertEqual(cat.rows()[0]['role'],'quarantine')
        self.assertFalse(list(self.parent.iterdir()))
        with self.assertRaises(ValueError):cat.register(self.source,'backup','sample','Cannot',protected=[self.source])
    def test_context_and_job_work_history(self):
        work=self.root/'work';work.mkdir();uid=str(uuid4())
        t.write_json(work/'job.json',{'job_uid':uid})
        p=self.plan(context=dict(job_uid=uid,job_id='JOB-TEST',work=str(work),
                                 work_identity=t.identity(work.stat()),user={'user_id':'test'}))
        events=[]
        result=t.run(p['folder'],notify=lambda e,s,m,a:events.append((e,s,a)))
        self.assertEqual(events[-1],('transfer.finish','ok',result['attempt_id']))
        t.record_job_history(p,result)
        from noark5_workflow.core.operation_history_a11 import OperationHistoryStore
        rows=OperationHistoryStore(work,uid).list_runs()
        self.assertEqual(rows[0].run_id,result['attempt_id'])
        self.assertEqual(rows[0].operation_id,t.OPERATION_ID)
        self.assertTrue(rows[0].execution_ok)
        self.assertTrue(any('kopilogg.jsonl' in x for x in rows[0].work_results))
        with self.assertRaises(ValueError):t.record_job_history(p|{'context':p['context']|{'job_uid':str(uuid4())}},result)
    def test_robocopy_exact_file_non_destructive_options(self):
        cmd=t.robocopy_command(self.source/'a.bin',self.parent,self.base/'log')
        self.assertEqual(cmd[3],'a.bin')
        for flag in ('/Z','/COPY:DAT','/XJ','/R:1'):self.assertIn(flag,cmd)
        for flag in ('/L','/MIR','/PURGE','/MOV','/MOVE','/S','/E'):self.assertNotIn(flag,cmd)
        for code in range(8):t.check_robocopy_return(code)
        for code in (-1,8,16):
            with self.assertRaises(OSError):t.check_robocopy_return(code)

    def test_corrupt_staging_not_published(self):
        p=self.plan()
        def corrupt(source,partial,cancelled):partial.write_bytes(b'bad')
        with patch.object(t,'python_copy',side_effect=corrupt):
            result=t.run(p['folder'])
        self.assertEqual(result['status'],'partial')
        self.assertEqual(result['copied'],0)
        self.assertFalse(self.target(p,'a.bin').exists())
        self.assertEqual(t.run(p['folder'])['status'],'verified')

    def test_competing_attempt_lock(self):
        p=self.plan()
        with t.lock_plan(Path(p['folder'])):
            with self.assertRaises(ValueError):t.run(p['folder'])



if __name__=='__main__':
    import unittest
    unittest.main()
