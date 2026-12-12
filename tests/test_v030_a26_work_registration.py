"""Synthetic Work identity, naming and refresh regressions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from types import SimpleNamespace as NS
from unittest.mock import patch
import json
import ast
import sys
from app.work_registration_v030_a26 import (
    MARKER, establish_registration, inspect_registration, propose, create_candidate, set_enabled,
)
from app.basic_work_guard_v0113_a3 import inspect_work
from app.basic_multijob_v022_a1_2 import register_basic_plan
from app.storage_layouts import materialize_storage_roles

ROOT = Path(__file__).resolve().parents[1]


class WorkRegistrationTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root/'synthetic'/'content'/'_work'/'source'
        self.src.mkdir(parents=True)
        self.info = self.root/'synthetic'/'info.xml'
        self.info.write_bytes(b'<synthetic/>')
        self.base = self.root/'synthetic'/'repository_operations'/'dwm'
        self.base.mkdir(parents=True)
        self.work = self.base/'a01'
        self.work.mkdir()
        self.settings = {'storage_layout_profile':'ikamr_standard',
                         'storage_layout_profile_selected':True}

    def bare_copy(self, data=b'<synthetic/>'):
        copy = self.work/'metadata'/'source_evidence'/'info-0123456789abcdef'/'source'/'info.xml'
        copy.parent.mkdir(parents=True)
        copy.write_bytes(data)
        return copy

    def test_legacy_evidence_without_identity_is_not_empty(self):
        copy = self.bare_copy()
        self.assertEqual(inspect_work(self.work,self.src).kind,'evidence_only')
        establish_registration(self.src,self.work,self.info)
        self.assertFalse((self.work/MARKER).exists())
        self.assertEqual(copy.read_bytes(),b'<synthetic/>')

    def test_marker_before_copy_and_explicit_recovery(self):
        establish_registration(self.src,self.work,self.info)
        before=(self.work/MARKER).read_bytes()
        copy=self.bare_copy()
        self.assertEqual(inspect_work(self.work,self.src).kind,'registration')
        establish_registration(self.src,self.work,self.info)
        self.assertEqual(before,(self.work/MARKER).read_bytes())
        self.assertEqual(copy.read_bytes(),b'<synthetic/>')

    def test_info_changed_or_wrong_source_refused(self):
        establish_registration(self.src,self.work,self.info)
        self.bare_copy()
        other=self.src.parent/'foreign';other.mkdir()
        self.assertEqual(inspect_registration(self.work,other),'evidence_only')
        self.info.write_bytes(b'changed')
        self.assertEqual(inspect_registration(self.work,self.src),'evidence_only')

    def test_tampered_evidence_refused(self):
        establish_registration(self.src,self.work,self.info)
        self.bare_copy(b'changed')
        self.assertEqual(inspect_registration(self.work,self.src),'evidence_only')

    def test_result_excludes_recovery(self):
        establish_registration(self.src,self.work,self.info)
        self.bare_copy()
        (self.work/'reports').mkdir()
        self.assertEqual(inspect_work(self.work,self.src).kind,'unknown_job')

    def test_canonical_metadata_excludes_recovery(self):
        establish_registration(self.src,self.work,self.info)
        self.bare_copy()
        (self.work/'metadata'/'depot_metadata.json').write_text('{}')
        self.assertIsNone(inspect_registration(self.work,self.src))

    def test_corrupt_marker_refused(self):
        (self.work/MARKER).write_text('{')
        self.assertEqual(inspect_work(self.work,self.src).kind,'evidence_only')

    def test_profile_suggestions_read_only(self):
        (self.base/'a03').mkdir()
        before=tuple(self.base.iterdir())
        name,rows,reason=propose(self.src,self.settings)
        self.assertEqual([r.path.name for r in rows],['a01','a03','a02'])
        self.assertEqual(rows[0].action,'Velg')
        self.assertEqual(rows[-1].action,'Opprett og velg')
        self.assertEqual(before,tuple(self.base.iterdir()))
        self.assertFalse(rows[-1].path.exists())

    def test_profile_app_subfolder_and_matching_status(self):
        settings = dict(self.settings, app_work_subfolder='custom')
        self.assertEqual(propose(self.src,settings)[1][-1].path,self.base.parent/'custom'/'a01')
        definition = {'file_type':'dwm-work-job','job_uid':'synthetic',
                      'job':{'source_extraction':str(self.src),'name':'Example'}}
        state = {'file_type':'dwm-work-job-state','job_uid':'synthetic',
                 'state':{'status':'Avbrutt'}}
        (self.work/'job.json').write_text(json.dumps(definition))
        (self.work/'job-state.json').write_text(json.dumps(state))
        self.assertIn('Avbrutt',propose(self.src,self.settings)[1][0].status)
        state['job_uid']='other'
        (self.work/'job-state.json').write_text(json.dumps(state))
        self.assertIn('Status ikke verifisert',propose(self.src,self.settings)[1][0].status)

    def test_new_candidate_no_overwrite(self):
        new=self.base/'a02'
        create_candidate(new,self.src)
        with self.assertRaises(FileExistsError):
            create_candidate(new,self.src)

    def test_unknown_profile_structure_manual(self):
        label,rows,reason=propose(self.src,{'storage_layout_profile':'standard_enkel'})
        # A source named 'source' can be a valid standard path; use unknown name.
        other=self.root/'unmatched';other.mkdir()
        self.assertEqual(propose(other,{'storage_layout_profile':'standard_enkel'})[1],())

    def test_legacy_profile_prefix_still_resolves(self):
        legacy=self.root/'synthetic'/'content'/'sip'/'content'
        self.assertEqual(materialize_storage_roles(legacy,layout_id='ikamr_standard')['work_operations'],
                         self.root/'synthetic'/'repository_operations')

    def test_link_not_recovered(self):
        try:
            (self.work/'metadata').symlink_to(self.src,target_is_directory=True)
        except (OSError,NotImplementedError):
            self.skipTest('symbolske lenker ikke tilgjengelige')
        self.assertNotEqual(inspect_work(self.work,self.src).kind,'registration')

    def test_unavailable_work_is_not_recommendation(self):
        with patch('app.work_registration_v030_a26.entries',side_effect=PermissionError('nektet')):
            self.assertEqual(propose(self.src,self.settings)[1],())

    def test_button_state_changes_once(self):
        class Button:
            state=True
            calls=[]
            def isEnabled(self): return self.state
            def setEnabled(self,state): self.state=state;self.calls.append(state)
        b=Button()
        for _ in range(10): set_enabled(b,True)
        set_enabled(b,False);set_enabled(b,False);set_enabled(b,True)
        self.assertEqual(b.calls,[False,True])

    def test_label_passed_to_new_canonical_job(self):
        from test_v022_a1_2_basic_multijob import FakeSharedWorkbenchAPI
        api=FakeSharedWorkbenchAPI()
        p=NS(source_extraction=self.src,work_root=self.work,work_operations=self.work,
             operation_ids=('metadata_inventory',),controls=())
        result=register_basic_plan(api,p,create_new=True,label='Syntetisk uttrekk')
        self.assertEqual(api.job_details(result.job_id).job.name,'Syntetisk uttrekk')

    def test_recovery_requires_explicit_approval(self):
        from test_v022_a1_2_basic_multijob import FakeSharedWorkbenchAPI
        api=FakeSharedWorkbenchAPI()
        establish_registration(self.src,self.work,self.info)
        self.bare_copy()
        p=NS(source_extraction=self.src,work_root=self.work,work_operations=self.work,
             operation_ids=('metadata_inventory',),controls=())
        with self.assertRaises(ValueError):
            register_basic_plan(api,p,create_new=True)
        out=register_basic_plan(api,p,create_new=True,work_approved=True,label='Syntetisk')
        self.assertTrue(out.created)

    def test_gui_routes_unbound_evidence_to_existing_recovery_only(self):
        from unittest.mock import Mock
        code=(ROOT/'gui_qt/basic_main_v0113_a2.py').read_text(encoding='utf-8')
        cls=next(n for n in ast.parse(code).body
                 if isinstance(n,ast.ClassDef) and n.name=='DwmMainWindow')
        fn=next(n for n in cls.body
                if isinstance(n,ast.FunctionDef) and n.name=='_a3_accept_work')
        scope={'inspect_work': lambda *_: NS(kind='evidence_only')}
        exec(compile(ast.Module(body=[fn],type_ignores=[]),'<gui>','exec'),scope)
        plan=NS(source_extraction=self.src,work_operations=self.work)
        win=NS(basic_source_path=NS(text=lambda:str(self.src)),api=NS(settings={}),
               _selected_basic_controls=lambda:(),_a3_offer_existing_work=Mock(),
               _a3_work_approval=None)
        with patch('app.basic_start_v0111_a1.prepare_basic_plan',return_value=plan), \
             patch('app.basic_start_v0111_a1.existing_basic_job',return_value=None):
            scope['_a3_accept_work'](win,self.work)
        win._a3_offer_existing_work.assert_called_once()
        self.assertTrue(win._a3_offer_existing_work.call_args.kwargs['unknown_source'])
        self.assertIsNone(win._a3_work_approval)

    def test_refresh_no_unconditional_reset_before_scope(self):
        src=(ROOT/'gui_qt/run_planning_v027_a58.py').read_text(encoding='utf-8')
        node=next(n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=='refresh')
        fragment=ast.get_source_segment(src,node)
        self.assertIn('set_enabled(box,bool(selected and selected.fresh))',fragment)
        self.assertNotIn('for box in window._a58_checks:box.setEnabled(False)',fragment)

    def test_actual_planner_refresh_keeps_fresh_button_stable(self):
        from gui_qt import run_planning_v027_a58 as planner
        class Box:
            def __init__(self):
                self.enabled=True;self.calls=[];self.checked=False
            def isEnabled(self):return self.enabled
            def setEnabled(self,x):self.enabled=x;self.calls.append(x)
            def setChecked(self,x):self.checked=x
        class Block:
            def __init__(self,*args):pass
            def __enter__(self):return self
            def __exit__(self,*args):pass
        boxes=[Box(),Box()]
        window=NS(_a58_installed=True,_a58_actions=[],_a58_checks=boxes,
            _a58_estimates={},_a58_label=None,jobs_tree=NS(topLevelItemCount=lambda:0))
        target=NS(job_id='JOB-001',fresh=True,operations=(planner.plan.A270,),
                  status='Klar',cursor=0)
        snapshot=NS(targets=(target,),limits=None)
        with patch.dict(sys.modules,{'PySide6.QtCore':NS(Qt=NS(),QSignalBlocker=Block)}), \
             patch.object(planner,'_busy',return_value=False), \
             patch.object(planner,'_selected',return_value='JOB-001'), \
             patch.object(planner,'_key',return_value='key'), \
             patch.object(planner.survey,'scope',return_value=snapshot):
            window.api=NS()
            for _ in range(10):planner.refresh(window)
            self.assertEqual([b.calls for b in boxes],[[],[]])
            self.assertTrue(boxes[0].checked)
            self.assertFalse(boxes[1].checked)
            with patch.object(planner.survey,'scope',side_effect=OSError('unavailable')):
                planner.refresh(window);planner.refresh(window)
            self.assertEqual([b.calls for b in boxes],[[False],[False]])
            planner.refresh(window)
            self.assertEqual([b.calls for b in boxes],[[False,True],[False,True]])
