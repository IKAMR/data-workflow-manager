"""Early inventory policy, phase completion, and explicit start regression tests."""
from __future__ import annotations

import ast
from dataclasses import replace
import importlib.util
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from threading import Lock
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    sys.path.insert(0,str(ROOT))

from app import resource_survey_v027_a59 as s
from app import run_planning_v027_a58 as p
from app import document_index_v027_a53 as docs
from app.run_profiles_v022_a8 import builtin_profiles
from app.index_policy_v027_a54 import MIB, Limits


def targets(root,n=3,metadata=True,documents=True):
    ids=p.index_choices(builtin_profiles()[0].operation_ids,metadata=metadata,documents=documents)
    rows=[]
    for i in range(n):
        source=root/f'source-{i}';source.mkdir();work=root/f'work-{i}';work.mkdir()
        (source/'arkivstruktur.xml').write_text('<arkiv/>',encoding='utf-8')
        folder=source/'DOKUMENTER';folder.mkdir();(folder/'sub').mkdir();(folder/'empty').mkdir()
        (folder/'sub'/'a.txt').write_bytes(b'alpha');(folder/'b.bin').write_bytes(b'xyz')
        rows.append(p.Target(f'JOB-{i+1:03d}',f'uid-{i}',f'Syntetisk {i}',str(source),str(work),'Klar',0,0.,ids))
    return tuple(rows)


class PolicyTests(unittest.TestCase):
    def test_default_and_valid_values(self):
        self.assertEqual(s.auto_policy({}),s.CONDITIONAL)
        for value,_ in s.POLICY_CHOICES:
            self.assertEqual(s.auto_policy({s.AUTO_KEY:value}),value)

    def test_invalid_policy_is_not_silently_coerced(self):
        for value in ('sometimes',None,True,[],{},1):
            with self.subTest(value=value), self.assertRaises(ValueError):s.auto_policy({s.AUTO_KEY:value})

    def test_generation_events(self):
        for event in ('joblist.new','joblist.opened','job.created','job.removed','job.workflow_changed',
                      'job.storage_changed','run.started','run.error','run.finished','run.cancel_requested',
                      'subjob.started','subjob.finished','preflight.provisioned','setup.changed'):
            with self.subTest(event=event):self.assertTrue(s.invalidating_event(event))
        for event in ('joblist.saved','job.selected','run.log','run.progress','run.state'):
            self.assertFalse(s.invalidating_event(event))

    def test_actual_api_save_and_emit_methods(self):
        # Use the actual methods without constructing the legacy app or
        # writing the user's real config. Preserve API guard and event flow.
        tree=ast.parse((ROOT/'app/workbench_api_v020_a2.py').read_text(encoding='utf-8'))
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='DwmWorkbenchAPI')
        selected=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in ('_emit','save_setup')]
        node=ast.ClassDef(name='API',bases=[ast.Name(id='Base',ctx=ast.Load())],keywords=[],body=selected,decorator_list=[])
        from app.application_api import DwmApiError
        class Base:
            def save_setup(self,changes):raise AssertionError('New typed policy fell through legacy Setup')
            def _emit(self,kind,job=None,**kwargs):self.events.append(kind)
        saved={}
        namespace={'Base':Base,'DwmApiError':DwmApiError,'Mapping':dict,'UI_SETUP_KEYS':set(),
                   'save_config':lambda changes:(saved.update(changes) or dict(saved))}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(ROOT),'exec'),namespace)
        api=namespace['API']();api.settings={};api._guard=Lock();api._assert_idle=Mock();api.events=[]
        for value,_ in s.POLICY_CHOICES:
            self.assertEqual(api.save_setup({s.AUTO_KEY:value})[s.AUTO_KEY],value)
            self.assertEqual(api.settings[s.AUTO_KEY],value)
        self.assertEqual(api._a59_generation,3)
        with self.assertRaises(DwmApiError):api.save_setup({s.AUTO_KEY:'bogus'})
        api._emit('job.selected');self.assertEqual(api._a59_generation,3)
        api._emit('run.started');self.assertEqual(api._a59_generation,4)
        self.assertEqual(saved[s.AUTO_KEY],s.ALWAYS)


class SurveyTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.rows=targets(self.root)
        self.snapshot=s.Scope(str(self.root/'jobs.n5jobs'),self.rows,0,None,s.CONDITIONAL)

    def manual(self):
        result=s.survey(self.snapshot,self.rows,manual=True)
        self.assertFalse(result.cancelled);self.assertIsNotNone(result.manual)
        return result.manual

    def test_metadata_all_before_documents_and_physical_metrics(self):
        order=[];messages=[]
        result=s.survey(self.snapshot,self.rows,manual=True,phase_changed=lambda v:order.append(v),
                       row_ready=lambda inv:order.append((inv.target.job_id,inv.documents is not None)),progress=messages.append)
        self.assertEqual(order,[s.METADATA,*[(t.job_id,False) for t in self.rows],s.DOCUMENTS,*[(t.job_id,True) for t in self.rows]])
        self.assertTrue(all(r.metadata_complete and r.documents_complete for r in result.records))
        self.assertTrue(all(r.inventory.files==2 and r.inventory.file_bytes==8 for r in result.records))
        self.assertTrue(any('jobb 3/3' in m and '2 filer' in m and 'MiB' in m for m in messages))
        self.assertTrue(all(r.inventory.metadata_checked and r.inventory.document_checked for r in result.records))
        self.assertTrue(all(not list(Path(t.work).iterdir()) for t in self.rows))

    def test_cancel_during_metadata_never_touches_documents(self):
        cancel=[False]
        def row(inv):cancel[0]=True
        with patch.object(p,'inspect_documents',side_effect=AssertionError('Document phase must not start')):
            result=s.survey(self.snapshot,self.rows,cancelled=lambda:cancel[0],row_ready=row)
        self.assertTrue(result.cancelled);self.assertTrue(result.records[0].metadata_complete)
        self.assertFalse(result.records[1].metadata_complete);self.assertFalse(any(r.documents_complete for r in result.records))

    def test_cancel_inside_document_inventory_preserves_all_metadata(self):
        cancel=[False]
        def progress(message):
            if 'Dokumenter' in message and '2 filer' in message:cancel[0]=True
        result=s.survey(self.snapshot,self.rows,manual=True,cancelled=lambda:cancel[0],progress=progress)
        self.assertTrue(result.cancelled);self.assertTrue(all(r.metadata_complete for r in result.records))
        self.assertFalse(any(r.documents_complete for r in result.records))
        self.assertTrue(all('Avbrutt' in r.inventory.document_error for r in result.records))
        self.assertTrue(all(r.inventory.files==0 for r in result.records))
        self.assertIsNotNone(result.manual)
        self.assertIsNone(s.reusable(self.snapshot,self.rows,result.manual,require_documents=True))
        self.assertEqual(len(s.reusable(self.snapshot,self.rows,result.manual,require_documents=False)),3)

    def test_cancel_after_first_complete_document_row(self):
        cancel=[False]
        def row(inv):
            if inv.documents is not None:cancel[0]=True
        result=s.survey(self.snapshot,self.rows,cancelled=lambda:cancel[0],row_ready=row)
        self.assertTrue(result.cancelled)
        self.assertTrue(all(r.metadata_complete for r in result.records));self.assertTrue(result.records[0].documents_complete)
        self.assertFalse(result.records[1].documents_complete)

    def test_reuse_without_reenumerating_and_fresh_capacity(self):
        saved=self.manual()
        v=p.Volume(9,'synthetic-volume',1000*MIB)
        phases=[]
        with patch.object(p,'inspect_metadata',side_effect=AssertionError('Should reuse XML')), \
             patch.object(docs,'scan_inventory',side_effect=AssertionError('Should reuse inventory')), \
             patch.object(p,'volume',return_value=v) as disk:
            result=s.survey(self.snapshot,self.rows,cached=saved,phase_changed=phases.append)
        self.assertTrue(result.reused);self.assertFalse(result.cancelled)
        self.assertEqual(phases,[s.VERIFY,s.VERIFY_DOCUMENTS]);self.assertEqual(disk.call_count,6)
        self.assertTrue(all(r.inventory.work==v and r.inventory.temp==v for r in result.records))
        self.assertEqual(result.records[0].inventory.metadata_checked,saved.records[0].inventory.metadata_checked)

    def test_cache_revalidation_can_be_cancelled_after_all_metadata(self):
        saved=self.manual();cancel=[False]
        def phase(value):
            if value==s.VERIFY_DOCUMENTS:cancel[0]=True
        result=s.survey(self.snapshot,self.rows,cached=saved,cancelled=lambda:cancel[0],phase_changed=phase)
        self.assertTrue(result.cancelled);self.assertTrue(all(r.metadata_complete for r in result.records))
        self.assertFalse(any(r.documents_complete for r in result.records))

    def test_cache_superset_coverage_and_missing_row(self):
        saved=s.survey(self.snapshot,self.rows[:2],manual=True).manual
        self.assertEqual(len(s.reusable(self.snapshot,self.rows[:1],saved)),1)
        self.assertIsNone(s.reusable(self.snapshot,self.rows,saved))
        result=s.survey(self.snapshot,self.rows,cached=saved)
        self.assertFalse(result.reused);self.assertEqual(len(result.records),3)

    def test_list_generation_plan_and_policy_invalidation(self):
        saved=self.manual()
        changed=replace(self.rows[1],operations=p.index_choices(self.rows[1].operations,metadata=True,documents=False))
        for snapshot in (replace(self.snapshot,generation=1),replace(self.snapshot,path='other.n5jobs'),
                         replace(self.snapshot,targets=self.rows[:2]),
                         replace(self.snapshot,targets=(self.rows[0],changed,self.rows[2])),
                         replace(self.snapshot,limits=Limits(file_bytes=MIB)),replace(self.snapshot,policy=s.ALWAYS)):
            self.assertIsNone(s.reusable(snapshot,self.rows[:1],saved))

    def test_nested_file_addition_in_empty_directory_invalidates(self):
        saved=self.manual();folder=Path(self.rows[0].source)/'DOKUMENTER'/'empty'
        (folder/'new.txt').write_text('new')
        self.assertIsNone(s.reusable(self.snapshot,self.rows,saved))
        self.assertFalse(s.survey(self.snapshot,self.rows,cached=saved).reused)

    def test_nested_addition_with_unchanged_directory_signature(self):
        saved=self.manual()
        root=Path(self.rows[0].source).resolve()
        folder=root/'DOKUMENTER'/'empty'
        old=s._stat(folder)
        (folder/'new.txt').write_text('new')
        actual_stat=s._stat
        with patch.object(s,'_stat',side_effect=lambda path: old if path==folder else actual_stat(path)):
            self.assertIsNone(s.reusable(self.snapshot,self.rows,saved))
            partial=s.reusable(self.snapshot,self.rows,saved,require_documents=False)
            self.assertIsNotNone(partial)
            self.assertFalse(partial[0].documents_complete)

    def test_new_root_xml_with_unchanged_root_signature(self):
        saved=self.manual()
        root=Path(self.rows[0].source).resolve()
        old=s._stat(root)
        (root/'loependejournal.xml').write_text('<loependeJournal/>')
        actual_stat=s._stat
        with patch.object(s,'_stat',side_effect=lambda path: old if path==root else actual_stat(path)):
            self.assertIsNone(s.reusable(self.snapshot,self.rows,saved,require_documents=False))

    def test_new_document_root_with_unchanged_root_signature(self):
        saved=self.manual()
        root=Path(self.rows[0].source).resolve()
        old=s._stat(root)
        (root/'DOKUMENT').mkdir()
        actual_stat=s._stat
        with patch.object(s,'_stat',side_effect=lambda path: old if path==root else actual_stat(path)):
            self.assertIsNone(s.reusable(self.snapshot,self.rows,saved))

    def test_unrelated_root_names_are_not_scanned(self):
        saved=self.manual()
        root=Path(self.rows[0].source).resolve()
        old=s._stat(root)
        (root/'reports').mkdir()
        actual_stat=s._stat
        with patch.object(s,'_stat',side_effect=lambda path: old if path==root else actual_stat(path)):
            self.assertIsNotNone(s.reusable(self.snapshot,self.rows,saved))

    def test_in_place_document_change_invalidates_even_same_size(self):
        saved=self.manual();f=Path(self.rows[0].source)/'DOKUMENTER'/'sub'/'a.txt';stamp=f.stat()
        f.write_bytes(b'omega');os.utime(f,ns=(stamp.st_atime_ns,stamp.st_mtime_ns+2_000_000_000))
        self.assertIsNone(s.reusable(self.snapshot,self.rows,saved))
        self.assertIsNotNone(s.reusable(self.snapshot,self.rows,saved,require_documents=False))
        self.assertFalse(s.reusable(self.snapshot,self.rows,saved,require_documents=False)[0].documents_complete)

    def test_xml_change_invalidates_metadata_only_reuse(self):
        saved=self.manual();f=Path(self.rows[0].source)/'arkivstruktur.xml';f.write_text('<changed/>')
        self.assertIsNone(s.reusable(self.snapshot,self.rows,saved,require_documents=False))

    def test_afterwork_on_unselected_job_invalidates_manual_scope(self):
        saved=s.survey(self.snapshot,self.rows[:1],manual=True).manual
        root=Path(self.rows[2].work)/'run_logs'/self.rows[2].job_id;root.mkdir(parents=True)
        (root/'run.json').write_text('{}')
        self.assertIsNone(s.reusable(self.snapshot,self.rows[:1],saved))

    def test_always_ignores_cache_never_skips_only_automatic(self):
        always=replace(self.snapshot,policy=s.ALWAYS)
        saved=s.survey(always,self.rows,manual=True).manual
        with patch.object(p,'inspect_metadata',wraps=p.inspect_metadata) as scan:
            result=s.survey(always,self.rows,cached=saved)
        self.assertFalse(result.reused);self.assertEqual(scan.call_count,3)
        never=replace(self.snapshot,policy=s.NEVER)
        with patch.object(p,'inspect_metadata',side_effect=AssertionError('Auto disabled')):
            self.assertEqual(s.survey(never,self.rows).records,())
        self.assertEqual(len(s.survey(never,self.rows,manual=True).records),3)

    def test_blocked_link_proof_is_not_reused(self):
        link=Path(self.rows[0].source)/'DOKUMENTER'/'link.txt'
        try:link.symlink_to(Path(self.rows[1].source)/'DOKUMENTER'/'sub'/'a.txt')
        except (OSError,NotImplementedError):self.skipTest('Symlink not permitted')
        saved=self.manual()
        self.assertTrue(saved.records[0].documents_complete)
        self.assertIsNone(s.reusable(self.snapshot,self.rows,saved))


class StartChoiceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.rows=targets(Path(self.temp.name));self.plans={t.job_id:t.operations for t in self.rows}

    def test_skip_documents_retains_only_explicitly_selected_metadata(self):
        self.plans[self.rows[1].job_id]=p.index_choices(self.rows[1].operations,metadata=False,documents=True)
        original=dict(self.plans)
        changed=s.start_plan(self.rows,self.plans,'metadata')
        self.assertIn(p.A270,changed[self.rows[0].job_id]);self.assertNotIn(p.A270,changed[self.rows[1].job_id])
        self.assertTrue(all(p.A280 not in ids for ids in changed.values()));self.assertEqual(self.plans,original)

    def test_without_does_not_change_ordinary_controls_or_other_jobs(self):
        changed=s.start_plan(self.rows[:2],self.plans,'without')
        self.assertEqual(set(changed),{t.job_id for t in self.rows[:2]})
        for t in self.rows[:2]:self.assertEqual(changed[t.job_id],tuple(op for op in t.operations if op not in (p.A270,p.A280)))
        self.assertIn(p.A280,self.plans[self.rows[2].job_id])

    def test_locked_history_cannot_be_edited(self):
        with self.assertRaises(ValueError):s.start_plan(self.rows,self.plans,'without',locked=(self.rows[1].job_id,))
        self.assertEqual(s.start_plan(self.rows,self.plans,'with',locked=(self.rows[1].job_id,)),self.plans)

    def test_with_or_metadata_requires_explicit_index_choice(self):
        empty=s.start_plan(self.rows,self.plans,'without')
        for action in ('with','metadata'):
            with self.assertRaises(ValueError):s.start_plan(self.rows,empty,action)

    def test_required_phase_and_continuation_are_separate(self):
        t=self.rows[0];inv=p.inspect_metadata(t);rows=(t,)
        self.assertEqual(s.missing_phases(rows,self.plans,{t.job_id:inv}),(t.job_id+' A280',))
        self.assertEqual(s.missing_phases(rows,self.plans,{t.job_id:inv},continuing=(t.job_id,)),())
        self.assertEqual(s.missing_phases(rows,s.start_plan(rows,self.plans,'metadata'),{t.job_id:inv}),())
        self.assertEqual(s.missing_phases(rows,s.start_plan(rows,self.plans,'without'),{}),())

    def test_ordinary_start_double_dispatch_guard(self):
        from gui_qt.detail_integration_v027_a48 import extend_main
        from gui_qt import run_planning_v027_a58 as gui
        class Base:
            def _a11_open_operation_results(self,*a,**kw):pass
            def _start_worker(self,jobs,**kw):self.started+=1
        w=extend_main(Base)();w._a58_installed=True;w.started=0;jobs=[('JOB-001',False,False)]
        def review(window,targets):
            window._start_worker(targets)
            return True
        with patch.object(gui,'before_start',side_effect=review) as check:w._start_worker(jobs)
        self.assertEqual(w.started,1);check.assert_called_once();self.assertFalse(w._a59_start_pending)


class NativeTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('PySide6') is not None,'Native PySide6 mangler')
    def test_native_stop_and_start_choices(self):
        # Execute in an isolated offscreen process, with an intentionally
        # slow document phase and actual QThread signal/stop semantics.
        script=r'''from PySide6.QtWidgets import QApplication,QWidget,QDialog,QMessageBox
from types import SimpleNamespace as NS
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from unittest.mock import patch
from app import run_planning_v027_a58 as p, resource_survey_v027_a59 as s
from app.run_profiles_v022_a8 import builtin_profiles
from gui_qt import run_planning_v027_a58 as gui
from gui_qt.index_windows_v030_a17 import wait_dialog
from PySide6.QtCore import QTimer
app=QApplication([])
with TemporaryDirectory() as tmp:
    root=Path(tmp);src=root/'source';src.mkdir();work=root/'work';work.mkdir()
    (src/'arkivstruktur.xml').write_text('<arkiv/>');(src/'DOKUMENTER').mkdir()
    ids=p.index_choices(builtin_profiles()[0].operation_ids,metadata=True,documents=True)
    t=p.Target('JOB-001','uid','Synthetic',str(src),str(work),'Klar',0,0.,ids)
    w=QWidget();w.api=NS(settings={},planning_targets=lambda:(None,(t,)))
    w._a58_estimates={};applied=[];errors=[]
    def slow(inv,*,cancelled=None,**kw):
        while not cancelled():sleep(.01)
        raise ValueError('cancelled')
    def apply(window,path,rows,proposed,**kwargs):
        assert dialog.worker is None
        applied.append(proposed)
    def wait(fn):
        stop=monotonic()+8
        while not fn() and monotonic()<stop:app.processEvents();sleep(.01)
        assert fn(), ('timeout',dialog.progress_label.text(),errors)
    with patch.object(p,'inspect_documents',side_effect=slow),patch.object(p,'volume',return_value=p.Volume(1,'synthetic',100*1024**3)),patch.object(gui,'apply',side_effect=apply),patch.object(gui,'_warning',side_effect=lambda _,e:errors.append(str(e))),patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):
        for action in ('metadata','without','reject'):
            dialog=gui._dialog(w,None,(t,),selected_ids=(t.job_id,),run_targets=[(t.job_id,False,False)],snapshot=s.scope(w.api))
            def interact():
                try:
                    dialog.start_survey(manual=False)
                    wait(lambda:dialog.phase==s.DOCUMENTS and t.job_id in dialog.inventories)
                    assert dialog.metadata_button.isEnabled()
                    assert dialog.without_button.isEnabled()
                    assert not dialog.accept_button.isEnabled()
                    if action=='reject':dialog.reject()
                    else:dialog.request_start(action)
                    wait(lambda:dialog.worker is None and dialog.closed)
                except BaseException as exc:
                    errors.append(repr(exc))
                    dialog.reject()
            QTimer.singleShot(0,interact)
            assert wait_dialog(dialog)==(QDialog.DialogCode.Rejected if action=='reject' else QDialog.DialogCode.Accepted),errors
            dialog.close()
        assert len(applied)==2 and not errors,errors
        assert p.A270 in applied[0][t.job_id] and p.A280 not in applied[0][t.job_id]
        assert p.A270 not in applied[1][t.job_id] and p.A280 not in applied[1][t.job_id]
        w.api.settings={s.AUTO_KEY:s.NEVER}
        dialog=gui._dialog(w,None,(t,),selected_ids=(t.job_id,),run_targets=[(t.job_id,False,False)],snapshot=s.scope(w.api))
        assert not dialog.auto_pending and dialog.worker is None
        dialog.start_choice.setCurrentIndex(dialog.start_choice.findData(s.START_DIRECT))
        assert dialog.accept_button.isEnabled()
        dialog.close()
print('A59_NATIVE_OK')'''
        proc=subprocess.run([sys.executable,'-c',script],cwd=ROOT,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},capture_output=True,text=True,timeout=90)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr);self.assertIn('A59_NATIVE_OK',proc.stdout)


if __name__=='__main__':unittest.main()
