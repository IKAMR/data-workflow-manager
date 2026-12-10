"""Regression tests for early inventory and explicitly selected fresh workflows."""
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

from app import run_planning_v027_a58 as p
from app.run_profiles_v022_a8 import builtin_profiles
from app.workflow_dependencies_v022_a7 import validate_dependencies
from app.index_policy_v027_a54 import MIB, Limits


def standard():return builtin_profiles()[0].operation_ids

def target(source='',work='',**kw):
    return replace(p.Target('JOB-001','synthetic-uid','Syntetisk uttrekk',str(source),str(work),'Klar',0,0.,standard()),**kw)


def estimate(seconds=(1.,3.),extra=(MIB,10*MIB),temp=0):
    return NS(seconds=seconds,extra_bytes=extra,temp_bytes=temp)


class PlanningTests(unittest.TestCase):
    def test_independent_index_choices_and_order(self):
        base=standard()
        for meta,doc in ((True,False),(False,True),(True,True),(False,False)):
            ids=p.index_choices((*base,'dias_package'),metadata=meta,documents=doc)
            self.assertEqual(p.A270 in ids,meta);self.assertEqual(p.A280 in ids,doc)
            self.assertEqual(tuple(x for x in ids if x not in (p.A270,p.A280)),(*base,'dias_package'))
            self.assertEqual(validate_dependencies(ids),())
            self.assertEqual(ids[-1],'dias_package')

    def test_remove_index_preserves_nonindex_order_and_other_choice(self):
        ids=p.index_choices(standard(),metadata=True,documents=True)
        self.assertEqual(p.change_operation(ids,p.A270,add=False),(*standard(),p.A280))
        self.assertEqual(p.index_choices(ids,metadata=False,documents=False),standard())

    def test_indices_require_report_and_qa(self):
        with self.assertRaises(ValueError):p.index_choices(('metadata_inventory',),metadata=True,documents=False)
        with self.assertRaises(ValueError):p.index_choices(('metadata_inventory',),metadata=False,documents=True)

    def test_arkade_adds_conditional_import_preserves_other_controls(self):
        op='arkade5_noark5_test';ids=p.change_operation(standard(),op,add=True)
        self.assertIn('import_arkade5_reports',ids)
        self.assertEqual(validate_dependencies(ids),())
        self.assertEqual(p.change_operation(ids,op,add=False),standard())

    def test_mandatory_controls_not_individual_removal(self):
        for op in ('build_noark5_depot_report','build_noark5_qa_draft','run_noark5_xpath_tests_2026'):
            with self.subTest(op=op),self.assertRaises(ValueError):p.change_operation(standard(),op,add=False)

    def test_builtin_templates_are_unchanged(self):
        before=builtin_profiles()
        profiles = {x.profile_id: x.operation_ids for x in before}
        complete = profiles['dwm_complete']
        indexed = profiles['dwm_complete_indexed']
        self.assertEqual(p.index_choices(complete, metadata=True, documents=True), indexed)
        self.assertEqual(p.index_choices(indexed, metadata=False, documents=False), complete)
        self.assertEqual(before, builtin_profiles())
        for profile_id, ids in profiles.items():
            expected = {p.A270, p.A280} if profile_id == 'dwm_complete_indexed' else set()
            self.assertEqual(set(ids) & {p.A270, p.A280}, expected)

    def test_registered_basic_keeps_custom_plan_not_default_indices(self):
        complete=builtin_profiles()[-1].operation_ids
        without_advanced=tuple(x for x in complete if x!='analyse_noark5_u1')
        wanted=p.index_choices(without_advanced,metadata=True,documents=True)
        self.assertEqual(p.registered_basic_plan(wanted,complete),wanted)
        self.assertEqual(p.registered_basic_plan(complete,wanted),complete)

    def test_actual_basic_registration_keeps_indices(self):
        from app.basic_multijob_v022_a1_2 import register_basic_plan
        with tempfile.TemporaryDirectory() as tmp:
            s=Path(tmp)/'source';w=Path(tmp)/'work';s.mkdir();w.mkdir()
            saved=p.index_choices(standard(),metadata=True,documents=True)
            j=NS(job_id='JOB-001',source_extraction=s,work_root=w,work_operations=w,effective_work_operations=w)
            api=NS(workspace=lambda:NS(jobs=(j,)),job_details=lambda jid:NS(job=j,operations=[NS(operation_id=x) for x in saved]),set_workflow=Mock(),select_job=Mock())
            generated=NS(source_extraction=s,work_root=w,work_operations=w,operation_ids=standard(),controls=('dwm','siegfried'))
            r=register_basic_plan(api,generated,selected_job_id=j.job_id)
            self.assertFalse(r.workflow_changed);api.set_workflow.assert_not_called()

    def test_engine_change_preserves_existing_optional_choice(self):
        old=p.index_choices(standard(),metadata=True,documents=False)
        new=p.change_operation(standard(),'arkade5_noark5_test',add=True)
        result=p.registered_basic_plan(old,new)
        self.assertIn(p.A270,result);self.assertNotIn(p.A280,result)
        self.assertIn('arkade5_noark5_test',result)

    def test_reset_or_corrupt_history_not_fresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=target(work=tmp)
            p.check_fresh(t)
            for value in (replace(t,status='Ferdig'),replace(t,cursor=1),replace(t,progress=.5),replace(t,status='Avbrutt')):
                with self.assertRaises(ValueError):p.check_fresh(value)
            (Path(tmp)/'run_logs').mkdir();(Path(tmp)/'run_logs'/'incomplete.log').write_text('test')
            with self.assertRaises(ValueError):p.check_fresh(t)


class ResourceTests(unittest.TestCase):
    def test_read_only_new_source_inventory_without_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'source';source.mkdir();work=root/'work';work.mkdir()
            (source/'arkivstruktur.xml').write_bytes(b'<arkiv/>')
            (source/'loependeJournal.xml').write_bytes(b'<journal/>')
            docs=source/'DOKUMENTER';docs.mkdir();(docs/'a.txt').write_text('synthetic')
            (docs/'b.bin').write_bytes(b'abc');(docs/'large.pdf').write_bytes(b'0'*(MIB+1))
            before={str(x.relative_to(root)):x.stat().st_size for x in root.rglob('*') if x.is_file()}
            inv=p.inspect(target(source,work),limits=Limits(file_bytes=MIB))
            self.assertEqual(inv.xml_count,2);self.assertEqual(inv.xml_bytes,18)
            self.assertEqual(inv.files,3);self.assertEqual(inv.candidates,1);self.assertEqual(inv.excluded,2)
            self.assertIsNotNone(inv.metadata);self.assertIsNotNone(inv.documents)
            self.assertEqual(list(work.iterdir()),[])
            self.assertEqual(before,{str(x.relative_to(root)):x.stat().st_size for x in root.rglob('*') if x.is_file()})

    def test_missing_document_folder_does_not_block_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);s=root/'source';s.mkdir();w=root/'work';w.mkdir();(s/'arkivstruktur.xml').write_text('<arkiv/>')
            inv=p.inspect(target(s,w));self.assertIsNotNone(inv.metadata);self.assertTrue(inv.document_error)
            c=p.capacity((inv,),{inv.target.job_id:(p.A270,)})
            self.assertFalse(c.blocked)
            self.assertTrue(p.capacity((inv,),{inv.target.job_id:(p.A280,)}).blocked)

    def test_no_assumed_root_or_work_inside_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=Path(tmp);w=s/'work';w.mkdir()
            inv=p.inspect(target(s,w));self.assertTrue(inv.metadata_error);self.assertIsNone(inv.metadata)

    def test_cancelled_before_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);s=root/'s';s.mkdir();w=root/'w';w.mkdir()
            with self.assertRaises((ValueError,RuntimeError)):p.inspect(target(s,w),cancelled=lambda:True)

    def test_same_volume_sums_work_and_peak_temp_once(self):
        v=p.Volume(1,'disk',125*MIB);temp=p.Volume(1,'disk',125*MIB)
        one=p.Inventory(target(),metadata=estimate(extra=(MIB,20*MIB)),documents=estimate(extra=(MIB,10*MIB),temp=8*MIB),work=v,temp=temp)
        two=replace(one,target=replace(one.target,job_id='JOB-002',uid='two'))
        plans={x.target.job_id:(p.A270,p.A280) for x in (one,two)}
        c=p.capacity((one,two),plans)
        self.assertEqual(c.extra_bytes[1],60*MIB);self.assertEqual(c.volumes[0][2:],(60*MIB,8*MIB))
        self.assertEqual(c.seconds,(4.,12.));self.assertTrue(c.blocked)

    def test_separate_volumes_and_unselected_jobs(self):
        one=p.Inventory(target(),metadata=estimate(extra=(MIB,20*MIB)),documents=estimate(extra=(MIB,10*MIB),temp=8*MIB),work=p.Volume(1,'work',100*MIB),temp=p.Volume(2,'temp',80*MIB))
        other=replace(one,target=replace(one.target,job_id='JOB-002'),metadata_error='unknown')
        c=p.capacity((one,other),{'JOB-001':(p.A280,), 'JOB-002':()})
        self.assertEqual(c.extra_bytes[1],30*MIB);self.assertFalse(c.blocked)
        self.assertEqual(len(c.volumes),2)

    def test_unknown_estimate_blocks_only_selected_index(self):
        inv=p.Inventory(target(),metadata_error='ukjent',document_error='ukjent')
        self.assertFalse(p.capacity((inv,),{'JOB-001':()}).blocked)
        self.assertTrue(p.capacity((inv,),{'JOB-001':(p.A270,)}).blocked)


# Execute the actual new methods without constructing the entire legacy API.
def api_methods():
    module=ast.parse((ROOT/'app/workbench_api_v020_a2.py').read_text(encoding='utf-8'))
    cls=next(x for x in module.body if isinstance(x,ast.ClassDef) and x.name=='DwmWorkbenchAPI')
    body=[x for x in cls.body if isinstance(x,ast.FunctionDef) and x.name in ('planning_targets','apply_planned_workflows')]
    node=ast.ClassDef(name='API',bases=[],keywords=[],body=body,decorator_list=[])
    from app.application_api import DwmApiError
    ns={'DwmApiError':DwmApiError};exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(ROOT),'exec'),ns)
    return ns['API']


class BulkApiTests(unittest.TestCase):
    def make_api(self,root):
        api=api_methods()();api._guard=Lock();api._path=root/'test.n5jobs';api._dirty=False;api._work_references={};api._assert_idle=Mock();api._emit=Mock()
        jobs=[]
        for i in range(3):
            src=root/f's{i}';src.mkdir();work=root/f'w{i}';work.mkdir()
            j=NS(job_id=f'JOB-{i+1:03}',job_uid=f'uid-{i}',name='Syntetisk',source_extraction=src,effective_work_operations=work,status='Klar',current_operation=0,progress=0.,profile_id='noark5',workflow_ids=list(standard()),checkpoint_after=[],operation_params={},next_operation_index=0,message='')
            j.set_workflow=lambda ids,j=j:setattr(j,'workflow_ids',list(ids));jobs.append(j)
        api._batch=NS(jobs=lambda:tuple(jobs));api._view=lambda j,i:j
        api._registry_catalog=lambda:{x:None for x in (*standard(),p.A270,p.A280)}
        return api,jobs

    def test_only_selected_jobs_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            api,jobs=self.make_api(Path(tmp));path,rows=api.planning_targets();ids=p.index_choices(standard(),metadata=True,documents=True)
            self.assertEqual(api.apply_planned_workflows(path,((rows[0],ids),(rows[2],ids))),('JOB-001','JOB-003'))
            self.assertEqual(tuple(jobs[1].workflow_ids),standard());self.assertEqual(tuple(jobs[0].workflow_ids),ids)
            self.assertTrue(api._dirty);self.assertEqual(api._emit.call_count,2)

    def test_invalid_second_job_no_partial_apply(self):
        with tempfile.TemporaryDirectory() as tmp:
            api,jobs=self.make_api(Path(tmp));path,rows=api.planning_targets();ids=p.index_choices(standard(),metadata=True,documents=False)
            jobs[1].status='Ferdig'
            with self.assertRaises(RuntimeError):api.apply_planned_workflows(path,((rows[0],ids),(rows[1],ids)))
            self.assertEqual(tuple(jobs[0].workflow_ids),standard());self.assertFalse(api._dirty);api._emit.assert_not_called()

    def test_work_identity_and_list_replacement_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            api,jobs=self.make_api(Path(tmp));path,rows=api.planning_targets();ids=p.index_choices(standard(),metadata=True,documents=False)
            with self.assertRaises(RuntimeError):api.apply_planned_workflows('other',((rows[0],ids),))
            (Path(jobs[0].effective_work_operations)/'job.json').write_text('{}')
            with self.assertRaises(RuntimeError):api.apply_planned_workflows(path,((rows[0],ids),))
            self.assertFalse(api._dirty)

    def test_unprovisioned_draft_identity_is_not_created_on_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            api,jobs=self.make_api(Path(tmp));jobs[0].job_uid='';path,rows=api.planning_targets()
            self.assertTrue(rows[0].uid.startswith('draft:'));self.assertEqual(jobs[0].job_uid,'')
            ids=p.index_choices(standard(),metadata=True,documents=False)
            self.assertEqual(api.apply_planned_workflows(path,((rows[0],ids),)),('JOB-001',))


class WiringTests(unittest.TestCase):
    def test_worker_cancel_does_not_start_original_runner(self):
        from gui_qt.detail_integration_v027_a48 import extend_main
        from gui_qt import run_planning_v027_a58 as gui
        class Base:
            def _a11_open_operation_results(self,*a,**k):pass
            def _start_worker(self,jobs,**kw):self.called=(jobs,kw)
        w=extend_main(Base)();w._a58_installed=True;jobs=[('JOB-001',False,False)]
        with patch.object(gui,'before_start',return_value=False):w._start_worker(jobs)
        self.assertFalse(hasattr(w,'called'))
        with patch.object(gui,'before_start',return_value=True) as review:w._start_worker(jobs,request_id='x')
        review.assert_called_once_with(w,jobs);self.assertEqual(w.called,(jobs,{'request_id':'x'}))

    @unittest.skipUnless(importlib.util.find_spec('PySide6') is not None,'Native PySide6 mangler')
    def test_native_dialog_plan_selection(self):
        script='''from PySide6.QtWidgets import QApplication,QWidget
from PySide6.QtCore import Qt
from types import SimpleNamespace as NS
from tempfile import TemporaryDirectory
from pathlib import Path
from gui_qt.run_planning_v027_a58 import _dialog
from app.run_planning_v027_a58 import Target,A270,A280
from app.run_profiles_v022_a8 import builtin_profiles
app=QApplication([])
with TemporaryDirectory() as tmp:
    w=QWidget();w.api=NS(settings={});base=builtin_profiles()[0].operation_ids
    targets=[]
    for i in range(3):
        s=Path(tmp)/('s'+str(i));s.mkdir();work=Path(tmp)/('w'+str(i));work.mkdir()
        targets.append(Target('JOB-'+str(i),'uid-'+str(i),'Syntetisk',str(s),str(work),'Klar',0,0.,base))
    dlg=_dialog(w,None,targets,selected_ids=('JOB-0',))
    dlg.bulk_index(A270,True)
    assert A270 in dlg.proposals['JOB-0'] and A270 not in dlg.proposals['JOB-1']
    dlg.mark(True);dlg.bulk_index(A280,True)
    assert all(A280 in ids for ids in dlg.proposals.values())
    dlg.table.item(1,3).setCheckState(Qt.CheckState.Checked)
    assert A270 in dlg.proposals['JOB-1'] and A270 not in dlg.proposals['JOB-2']
    dlg.close()
print('A58_NATIVE_OK')'''
        proc=subprocess.run([sys.executable,'-c',script],cwd=ROOT,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},capture_output=True,text=True,timeout=60)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr);self.assertIn('A58_NATIVE_OK',proc.stdout)


if __name__=='__main__':unittest.main()
