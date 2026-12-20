"""QA-12: opening is passive; only requested document searches scan inventory."""
import ast
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace as NS
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch
import importlib.util
import sqlite3

from app import index_status_v027_a55 as status
from app import index_observation_v030_a19 as observations
from app import index_summary_v031_a33 as summary
from app import insight_search_v027_a54 as search
from app import document_index_v027_a53 as docs
from app import insight_preparation_v027_a52 as prep
from app.index_execution_v027_a55 import A270,A280
from test_v027_a52_portable_insight import Fixture,inventory

ROOT=Path(__file__).resolve().parents[1]

class PassiveStatus(TestCase):
    def test_initial_status_missing_and_partial_observations_does_not_refresh(self):
        # Exercise exact production method even without Qt on this host.
        mod=ast.parse((ROOT/'gui_qt/index_batch_v027_a54.py').read_text(encoding='utf-8'))
        cls=next(n for n in mod.body if isinstance(n,ast.ClassDef) and n.name=='IndexBatchDialog')
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='initial_status')
        ns=dict(A270=A270,A280=A280,index_states=lambda t:{A270:'Fullført (kjøremarkør)',A280:'Ikke valgt'})
        exec(compile(ast.Module(body=[method],type_ignores=[]),'<initial_status>','exec'),ns)
        for cached in ({},{('A',A270):status.Observation('Tilgjengelig','test',status.now(),historical=True)}):
            items=[Mock(),Mock()]
            dialog=NS(jobs=(NS(job_id='A'),),basis=NS(targets=(NS(job_id='A'),)),
                window=NS(api=NS()),table=NS(item=lambda row,col:items[col-3]),observations=cached,
                status=Mock(),detail_for_row=Mock(),refresh_all=Mock(side_effect=AssertionError('Implicit verification')))
            ns['initial_status'](dialog)
            dialog.refresh_all.assert_not_called()
            items[1].setText.assert_called_once_with('Ikke undersøkt · Ikke valgt')
            if cached:items[0].setText.assert_not_called()
            else:items[0].setText.assert_called_once()
            self.assertIn('historisk',dialog.status.setText.call_args.args[0])

    def test_existing_store_old_schema_and_reopen(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'status.sqlite'
            with closing(sqlite3.connect(path)) as c, c:
                c.execute('CREATE TABLE observations(uid TEXT,work TEXT,op TEXT,label TEXT,detail TEXT,checked TEXT,report TEXT,revision TEXT,policy TEXT,kind TEXT,PRIMARY KEY(uid,work,op,report,revision,policy,kind))')
                c.execute('INSERT INTO observations VALUES(?,?,?,?,?,?,?,?,?,?)',('uid','work',A270,'Tilgjengelig','old','2026-01-01','report','revision','','observed'))
            store=observations.Store(path)
            old=store.load()[(('uid','work'),A270)]
            self.assertTrue(old.historical); self.assertIsNone(old.summary)
            new=status.Observation('Tilgjengelig – verifisert','new','2026-12-17','report','revision',summary={'objects':2,'values':15,'sources':{}})
            store.remember(('uid','work'),A270,new)
            reopened=store.load()
            self.assertEqual(reopened[(('uid','work'),A270)].summary,new.summary)
            self.assertNotIn((('uid','other'),A270),reopened)
            self.assertTrue(reopened[(('uid','work'),A270)].historical)
            # Old client can still insert observations; old timestamp-bound
            # summary cannot decorate a newer unstructured observation.
            with closing(sqlite3.connect(path)) as c, c:
                c.execute('INSERT OR REPLACE INTO observations VALUES(?,?,?,?,?,?,?,?,?,?)',('uid','work',A270,'New old-client row','old','2026-12-18','report','revision','','observed'))
            self.assertIsNone(store.load()[(('uid','work'),A270)].summary)
            # On Windows this also checks that every connection has closed.
            path.unlink()

    def test_document_counts_exact_and_unknown(self):
        data=dict(state='finished',total=3696,done=3696,indexed=3618,pending=0,
                  counts=dict(indexed=3618,error=3,empty=8,protected=18,unsupported=49))
        s=summary.document_summary(data)
        self.assertEqual(sum(s['counts'].values()),3696)
        self.assertEqual(summary.percent(s['indexed'],s['total']),'97,89 %')
        self.assertEqual(summary.percent(0,0),'–')
        self.assertIsNone(summary.document_summary(dict(data,done=None)))
        self.assertIsNone(summary.document_summary(dict(data,indexed=3619)))
        limited=dict(state='paused',total=10,done=8,indexed=6,pending=2,counts=dict(indexed=5,limited=1,error=2,pending=2))
        self.assertEqual(summary.document_summary(limited)['indexed'],6)
        self.assertEqual(summary.percent(6,10),'60,00 %')

    def test_historical_color_never_verified_and_policy_mismatch(self):
        o=status.Observation('Tilgjengelig – verifisert','',status.now(),policy_key='old',historical=True)
        self.assertEqual(summary.status_role(o),'neutral')
        from dataclasses import replace
        self.assertEqual(summary.status_role(replace(o,historical=False),'new'),'neutral')
        self.assertEqual(summary.status_role(replace(o,historical=False),'old'),'success')
        self.assertEqual(summary.status_role(status.Observation('Fullført med ekstraksjonsfeil','',status.now())),'warning')

class DemandDrivenSearch(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.f=Fixture(tmp.name);self.ctx=self.f.open(with_source=True)
    def test_metadata_only_never_plans_documents(self):
        prep.prepare_metadata(self.ctx)
        before=inventory(self.f.root)
        with patch.object(docs,'make_plan',side_effect=AssertionError('Implicit inventory')),patch.object(docs,'status',side_effect=AssertionError('Implicit document status')):
            basis=search.load_basis(self.ctx,live=True)
            self.assertEqual(basis.coverage[search.DOCUMENTS]['state'],'deferred')
            self.assertIsNone(basis.plan)
            search.search_all(basis,(search.OBJECTS,*prep.ROOTS),'Eksempel')
        self.assertEqual(before,inventory(self.f.root))
    def test_document_request_prepares_inventory_and_checks_status(self):
        before=inventory(self.f.root)
        with patch.object(docs,'make_plan',wraps=docs.make_plan) as make,patch.object(docs,'status',wraps=docs.status) as check:
            basis=search.load_basis(self.ctx,live=True,documents=True)
            make.assert_called_once(); check.assert_called_once()
            self.assertTrue(check.call_args.kwargs['deep'])
            self.assertEqual(basis.coverage[search.DOCUMENTS]['state'],'missing')
        self.assertEqual(before,inventory(self.f.root))

@skipUnless(importlib.util.find_spec('PySide6'),'native Qt required')
class Native(TestCase):
    def test_dialog_passive_open_and_summary(self):
        from test_v030_a17_index_windows import A17NativeQt
        A17NativeQt.run_qt(self, '''
            from types import SimpleNamespace as NS
            from unittest.mock import patch
            from app.run_planning_v027_a58 import Target
            from gui_qt.index_batch_v027_a54 import IndexBatchDialog
            from app.index_execution_v027_a55 import A270,A280
            from app.index_status_v027_a55 import Observation,identity
            v=NS(job_id='JOB-001',job_uid='uid',name='Synthetic',effective_work_operations='work')
            t=Target(v.job_id,v.job_uid,v.name,'source','work','Klar',0,0.,(A270,A280))
            api=NS(workspace=lambda:NS(jobs=(v,)),planning_targets=lambda:('jobs.n5jobs',(t,)),settings={})
            main=QMainWindow(); main.api=api; main.show()
            main._a55_index_cache={(identity(v),A280):Observation('Fullført med ekstraksjonsfeil','test','2026-01-01T00:00:00+00:00',summary=dict(total=4,done=4,indexed=3,pending=0,state='finished',counts=dict(indexed=3,error=1)))}
            errors=[]
            d=IndexBatchDialog(main)
            def check():
                try:
                    d.initial_status()
                    assert d.worker is None
                    assert not d.has_selection()
                    assert 'Ikke undersøkt' in d.table.item(0,3).text()
                    assert 'historisk' in d.table.item(0,4).text()
                    assert '75,00 %' in d.summary_panel.metrics.text()
                    assert d.summary_panel.errors.isVisible()
                    d.details_toggle.setChecked(True)
                    assert d.details.isVisible()
                except Exception as exc:errors.append(exc)
                finally:d.reject()
            with patch.object(d,'refresh_all',side_effect=AssertionError('implicit verification')):
                wait_dialog(d,started=check)
            assert not errors,errors
            assert active(main) is None
        ''')
