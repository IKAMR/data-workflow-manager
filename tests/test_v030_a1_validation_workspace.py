"""Regression contract for the a1 read-only validation workspace."""
from __future__ import annotations

from contextlib import closing
from collections import namedtuple
from hashlib import sha256
import json
from pathlib import Path
import os
import subprocess
import sqlite3
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path.insert(0,str(ROOT))
from app import validation_workspace_v030_a1 as v


def metric(tid, name, value, levels=(1,), status='available'):
    return dict(test_id=tid, metric=name, name=tid, preview=value, value=str(value),
                status=status, technical='ok', levels=levels, source='result.json', sha256='a'*64)


# Same immutable public API fields as app.run_planning_v027_a58.Target.
TargetFixture = namedtuple('TargetFixture', 'job_id uid name source work status cursor progress operations profile')


def target_fixture(job_id='JOB-001', uid='uid-1', work='Work/a', status='Ferdig', profile='noark5'):
    return TargetFixture(job_id, uid, 'Synthetic', 'Source', work, status, 19, 100.0, (), profile)


class ValidationEntryTests(unittest.TestCase):
    def test_uid_from_planning_target_not_job_view(self):
        chosen = target_fixture()
        other = target_fixture('JOB-002', 'uid-2', 'Work/b')
        # JobView deliberately has no job_uid, as in the real API.
        api = SimpleNamespace(job_details=lambda jid: SimpleNamespace(job=SimpleNamespace(
            job_id=jid, effective_work_operations='Work/a')),
            planning_targets=lambda: ('jobs.n5jobs', (other, chosen)))
        self.assertFalse(hasattr(api.job_details('JOB-001').job, 'job_uid'))
        binding = v.validation_target(api, 'JOB-001')
        self.assertEqual(binding, ('jobs.n5jobs', chosen))
        self.assertEqual(binding[1].uid, 'uid-1')
        self.assertEqual(binding[1].work, 'Work/a')
        self.assertTrue(v.same_validation_target(api, binding))

    def test_ambiguous_draft_disconnected_and_wrong_profile_refused(self):
        chosen = target_fixture()
        for targets in ((), (chosen, chosen), (chosen._replace(uid=''),),
                        (chosen._replace(uid='draft:123'),), (chosen._replace(work=''),),
                        (chosen._replace(status='Frakoblet (sist: Ferdig)'),),
                        (chosen._replace(profile='siard'),),
                        (chosen._replace(job_id='JOB-002'),)):
            with self.subTest(targets=targets):
                api = SimpleNamespace(planning_targets=lambda: ('jobs.n5jobs', targets))
                with self.assertRaises(ValueError): v.validation_target(api, 'JOB-001')

    def test_changed_binding_refused_even_if_displayed_job_id_is_same(self):
        chosen = target_fixture()
        binding = ('jobs.n5jobs', chosen)
        for current in (('other.n5jobs', (chosen,)),
                        ('jobs.n5jobs', (chosen._replace(uid='uid-other'),)),
                        ('jobs.n5jobs', (chosen._replace(work='Work/b'),)),
                        ('jobs.n5jobs', (chosen._replace(cursor=18),))):
            with self.subTest(current=current):
                api = SimpleNamespace(planning_targets=lambda: current)
                self.assertFalse(v.same_validation_target(api, binding))

    def test_startup_uses_immutable_target(self):
        source = (ROOT/'gui_qt/validation_workspace_v030_a1.py').read_text(encoding='utf-8')
        self.assertIn('data.validation_target(window.api, jid)', source)
        self.assertIn('ValidationDialog(target.work, target.job_id, target.name,', source)
        self.assertIn('target.uid, window, legacy=legacy)', source)
        self.assertNotIn('nav.identity(window, jid)', source)


class ProjectionTests(unittest.TestCase):
    def test_levels_and_filters(self):
        self.assertEqual(len(v.LEVELS),10)
        self.assertEqual(v.LEVELS[0], 'Oversikt')
        rows=[v.Row('x','a','1','ok','ok'),v.Row('x','b','1','ERROR','error'),
              v.Row('x','c','1','missing','missing'),v.Row('x','d','1','note','note')]
        self.assertEqual(v.filtered(rows,'all'),rows)
        self.assertEqual(v.filtered(rows,'problems'),rows[1:3])
        self.assertEqual(v.filtered(rows,'ok'),rows[:1])
        self.assertEqual(v.filtered(rows,'note'),rows[3:])

    def test_no_filter_reset_or_wrap(self):
        rows={0: [v.Row('x','a','1','ok','ok')], 1: [], 2:[v.Row('x','b','1','error','error')]}
        self.assertEqual(v.next_level(0,1,rows,'error'),2)
        self.assertIsNone(v.next_level(2,1,rows,'error'))
        self.assertIsNone(v.next_level(2,-1,rows,'error'))
        self.assertEqual(v.next_level(2,-1,rows,'all'),1)

    def test_part_identity_not_title_or_ordinal(self):
        report={'archive_parts':[{'archive_part':{'system_id':s,'title':'Lik tittel'}} for s in ('p1','p2','p3','p3','')]}
        choices,unresolved=v.part_choices(report)
        self.assertEqual(choices,[('p1','Lik tittel'),('p2','Lik tittel')]);self.assertEqual(unresolved,3)
        self.assertEqual(v.selected_part(report,'p2')['archive_part']['system_id'],'p2')
        for invalid in ('p3','unknown','Lik tittel'):
            with self.assertRaises(ValueError):v.selected_part(report,invalid)

    def test_zero_is_not_missing_and_availability_not_approval(self):
        row=v.metric_row(metric('kdrs.c01','archive_count',0))
        self.assertEqual(row.value,'0');self.assertEqual(row.category,'info')
        row=v.metric_row(metric('kdrs.c01','archive_count',None,status='unavailable'))
        self.assertEqual(row.category,'missing');self.assertEqual(row.value,'Ukjent')

    def test_never_borrow_whole_counts_for_part(self):
        report={'summary':{'archive_count':1,'folder_count':100,'class_count':40},
                'archive_parts':[{'archive_part':{'system_id':'p1','title':'P1'},'folder_count':0}]}
        total={r.target:r for r in v.count_rows(report,'',[], 'report.json','a'*64)}
        part={r.target:r for r in v.count_rows(report,'p1',[], 'report.json','a'*64)}
        self.assertEqual(total[5].value,'100');self.assertEqual(part[5].value,'0')
        self.assertEqual(part[1].category,'info');self.assertNotEqual(part[1].value,'1')
        self.assertEqual(part[4].category,'missing');self.assertEqual(part[4].value,'Ukjent')
        self.assertEqual(part[9].value,'Ukjent')
        scope=[metric('kdrs.c05_01_r3','class_count',2,(3,4)),metric('siegfried.inventory','files_total',0,(9,))]
        part={r.target:r for r in v.count_rows(report,'p1',scope,'report.json','a'*64)}
        self.assertEqual(part[4].value,'2'); self.assertEqual(part[9].value,'0')

    def test_control_engines_never_summed_and_unknown_not_zero(self):
        counts={state:0 for state,_,_ in v.CONTROL_STATES};counts['executed_ok']=58;counts['reported_error']=1
        rows=v.control_rows({'dwm_xpath':{'available':True,'by_state':counts},'arkade_noark':{'available':False}},'r','a')
        self.assertEqual([r.value for r in rows if r.category=='ok'],['58'])
        self.assertEqual([r.value for r in rows if r.category=='error'],['1'])
        self.assertTrue(any(r.label=='Arkade 5 Noark' and r.category=='missing' for r in rows))
        self.assertFalse(any('Godkjent' in r.status for r in rows))

    def test_zero_findings_does_not_mean_reviewed_or_approved(self):
        rows=v.finding_counts({'finding_count':0,'severity_counts':{}})
        self.assertFalse(v.filtered(rows,'error'))
        self.assertEqual(next(r.value for r in rows if r.label=='Depotvurdering'),'Ikke verifisert')
        self.assertEqual(v.finding_counts(None)[0].category,'missing')
        rows=v.finding_counts({'finding_count':2,'severity_counts':{'ERROR':1,'NOTE':1},
                               'depot_assessment':{'status':'Eksisterende vurdering','blocked':False}})
        self.assertEqual(next(r.value for r in rows if r.label=='Depotvurdering'),'Eksisterende vurdering')

    def test_session_scope_fallback_is_whole_only(self):
        s=v.Session(None,'r','a','5.0',[('p','P')],0,{},qa_index={'finding_count':8,'severity_counts':{'ERROR':3}})
        self.assertEqual(s.scope_bucket('')['finding_count'],8)
        self.assertIsNone(s.scope_bucket('p'))
        s.professional={'scopes':[{'scope_id':'part:p','identity_verified':True,'finding_count':0}]}
        self.assertEqual(s.scope_bucket('p')['finding_count'],0)

    def test_sidewise_ks_filters_preserve_exact_scope_and_units(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/'findings.sqlite'
            # Commit the fixture transaction, then close the connection before
            # TemporaryDirectory cleanup (Windows cannot unlink an open DB).
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute('CREATE TABLE findings (ordinal INTEGER, finding_key TEXT, severity TEXT, priority INTEGER, payload TEXT)')
                samples=[('a','ERROR','p1'),('b','ERROR','p2'),('c','NOTE','p1'),('d','WARNING',None),
                         ('e','UNRECOGNIZED','p1'),('f','ERROR','p10'),('g','ERROR',1),('h','REVIEW','p1')]
                for n,(key,severity,part) in enumerate(samples):
                    conn.execute('INSERT INTO findings VALUES (?,?,?,?,?)',(n,key,severity,n,json.dumps({'archive_part_id':part,'message':'Same title'})))
            def keys(part, selected, page=0, page_size=100):
                total, rows=v.query_finding_rows(db,part,selected,page,page_size=page_size)
                return total,[key for key,_ in rows]
            self.assertEqual(keys('','error'),(4,['a','b','f','g']))
            self.assertEqual(keys('p1','all'),(4,['a','c','e','h']))
            self.assertEqual(keys('p1','error'),(1,['a']))
            self.assertEqual(keys('p1','problems'),(3,['a','e','h']))
            self.assertEqual(keys('p1','review'),(2,['e','h']))
            self.assertEqual(keys('p1','all',1,2),(4,['e','h']))
            self.assertEqual(keys('p1','ok'),(0,[]))

    def test_startup_is_additive_and_after_existing_hooks(self):
        entry=(ROOT/'gui_qt/__main__.py').read_text(encoding='utf-8')
        self.assertIn('install_validation(window)',entry)
        self.assertLess(entry.index('install_detail_viewer(window)'),entry.index('install_validation(window)'))
        self.assertLess(entry.index('install_validation(window)'),entry.index('    if features.popup_filter:'))


@unittest.skipUnless((ROOT/'app/individual_analysis_v027_a46.py').is_file(), 'Requires unchanged v0.2.8 repository files')
class ExistingEvidenceIntegrationTests(unittest.TestCase):
    def test_exact_report_and_scope_with_existing_a46_fixture(self):
        # Reuse the established synthetic A46 fixture rather than invent a
        # second canonical-result format. No actual Source path is opened.
        sys.path.insert(0,str(ROOT/'tests'))
        try:
            from test_v027_a46_individual_analysis import IndividualAnalysisTests, digest
        finally:
            sys.path.pop(0)
        fixture=IndividualAnalysisTests();fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        from app import individual_analysis_v027_a46 as a46
        fixture.snapshot.report=fixture.report
        fixture.snapshot.parts=tuple(fixture.report['archive_parts'])
        choices,unresolved=v.part_choices(fixture.report)
        session=v.Session(fixture.snapshot,fixture.report_rel,digest(fixture.work/fixture.report_rel),'5.0',choices,unresolved,fixture.mapping['test_levels'])
        whole=v.load_scope(session,'',include_documents=False)
        part=v.load_scope(session,'p1',include_documents=False)
        self.assertTrue(any(r.test_id=='kdrs.c01' and r.value=='1' for r in whole[1]))
        self.assertFalse(any(r.test_id=='kdrs.c01' and r.value=='1' for r in part[1]))
        self.assertTrue(any(r.test_id=='kdrs.c13' and r.value=='5' for r in part[5]))
        self.assertFalse(any(r.test_id=='kdrs.c13' and r.value=='7' for r in part[5]))
        with self.assertRaises(ValueError):v.load_scope(session,'not-a-part')
        fixture.put(fixture.report_rel,dict(fixture.report,changed=True))
        with self.assertRaises(a46.AnalysisError):v.check_revision(session)


class NativeGuiTests(unittest.TestCase):
    def test_native_workspace_navigation_and_close(self):
        result=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--native'],cwd=ROOT,
            env=dict(os.environ,QT_QPA_PLATFORM='offscreen',PYTHONFAULTHANDLER='1'),
            capture_output=True,timeout=90)
        output=(result.stdout+result.stderr).decode('utf-8',errors='replace')
        if result.returncode==77:self.skipTest('Native PySide6 is not installed')
        self.assertEqual(result.returncode,0,output);self.assertIn('A1_NATIVE_OK',output)


def native():
    try:
        from PySide6.QtWidgets import QApplication, QDialog
    except ModuleNotFoundError as exc:
        if exc.name=='PySide6':return 77
        raise
    from gui_qt.validation_workspace_v030_a1 import ValidationDialog
    from unittest.mock import patch
    import time
    app=QApplication([]);app.setQuitOnLastWindowClosed(False)
    errors=[];sys.excepthook=lambda typ,val,tb:errors.append(str(val))
    def until(pred):
        deadline=time.monotonic()+20
        while not pred():
            app.processEvents();assert not errors,errors
            if time.monotonic()>deadline:raise AssertionError('Timeout')
            time.sleep(.005)
        app.processEvents();assert not errors,errors
    s=v.Session(None,'report.json','a'*64,'5.0',[('p1','Arkivdel A')],0,{})
    def scope(session,part,**kwargs):
        return {0:[v.Row('Test','Positiv','58','OK','ok'),v.Row('Test','Problem','2','ERROR','error')],
                1:[v.Row('Arkiv','Omfang',part or 'whole','Lagret','info')],
                2:[v.Row('Arkivdel','Problem','1','ERROR','error')]}
    with patch.object(v,'load_session',return_value=s),patch.object(v,'load_scope',side_effect=scope):
        d=ValidationDialog('.', 'JOB-SYNTHETIC','Synthetic','uid');d.show()
        try:
            until(lambda:d.worker is None)
            assert d.level()==0 and d.table.topLevelItemCount()==2
            assert d.filter.currentData()=='all' and d.phases.count()==6
            d.filter.setCurrentIndex(d.filter.findData('error'))
            assert d.table.topLevelItemCount()==1
            d.next.click(); assert d.level()==2
            d.scope.setCurrentIndex(d.scope.findData('p1'));until(lambda:d.worker is None)
            assert d.level()==2 and d.filter.currentData()=='error' and d._part=='p1'
            d.filter.setCurrentIndex(d.filter.findData('all'));d.levels.setCurrentRow(1)
            assert d.table.topLevelItem(0).text(2)=='p1'
            assert callable(d.done)
            d.reject();assert not d.isVisible() and d.result()==QDialog.DialogCode.Rejected
        finally:
            if d.worker is not None:d.worker.requestInterruption();d.worker.wait();app.processEvents()
            d.reject()
    def blocked(*args,**kwargs):
        cancel=kwargs['cancelled']
        while not cancel():time.sleep(.005)
        raise ValueError('Cancelled')
    with patch.object(v,'load_session',side_effect=blocked):
        d=ValidationDialog('.', 'JOB-SYNTHETIC','Synthetic','uid');d.show();d.close()
        until(lambda:d.worker is None and not d.isVisible())
        assert d.result()==QDialog.DialogCode.Rejected
    from PySide6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QPushButton
    from gui_qt import validation_workspace_v030_a1 as gui
    from gui_qt import navigation_v027_a45 as nav
    window = QMainWindow()
    window._toolbar = window.addToolBar('Synthetic')
    window._a2_overview_page = QWidget(window)
    window.setCentralWidget(window._a2_overview_page)
    QVBoxLayout(window._a2_overview_page)
    window._a45_navigation_installed = True
    window._active_id = window._basic_job_id = 'JOB-001'
    window._basic_active = True
    chosen = target_fixture()
    other = target_fixture('JOB-002', 'uid-2', 'Work/b')
    state = {'targets': (other, chosen)}
    window.api = SimpleNamespace(running=False, settings={},
        job_details=lambda jid: SimpleNamespace(job=SimpleNamespace(job_id=jid, effective_work_operations='Work/a')),
        planning_targets=lambda: ('jobs.n5jobs', state['targets']))
    calls = []
    def dialog_factory(*args, **kwargs):
        calls.append((args, kwargs))
        return SimpleNamespace(setStyleSheet=lambda s: None, setFont=lambda f: None, exec=lambda: None)
    with patch.object(gui, 'ValidationDialog', side_effect=dialog_factory), \
         patch('gui_qt.appearance_v0110_a3.stylesheet_for', return_value=''), \
         patch.object(gui.QMessageBox, 'warning') as warning, \
         patch.object(nav, 'open_workspace') as opened, patch.object(nav, 'info') as info:
        assert gui.install(window)
        basic = window._a2_overview_page.findChild(QPushButton, 'v030_a1_validation_basic')
        assert basic is not None
        basic.click()
        assert len(calls) == 1 and calls[-1][0][:4] == ('Work/a','JOB-001','Synthetic','uid-1'), calls
        legacy = calls[-1][1]['legacy']
        legacy('ks'); opened.assert_called_once_with(window, 'ks')
        state['targets'] = (other, chosen._replace(uid='changed'))
        legacy('ks'); assert opened.call_count == 1 and info.call_count == 1
        state['targets'] = (other, chosen)
        window._basic_active = False; window._active_id = 'JOB-002'
        action = window.findChild(gui.QAction, 'v030_a1_validation_action')
        assert action is not None
        action.trigger()
        assert len(calls) == 2 and calls[-1][0][:4] == ('Work/b','JOB-002','Synthetic','uid-2'), calls
        warning.assert_not_called()
        assert not errors, errors
    window.close()
    print('A1_NATIVE_OK');return 0


if __name__=='__main__':
    if '--native' in sys.argv:
        sys.path.insert(0,str(ROOT));sys.exit(native())
    unittest.main()
