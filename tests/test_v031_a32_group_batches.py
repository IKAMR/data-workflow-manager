"""QA-06: bounded, confirmed clarification of exact A12 occurrences."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json
import unittest
from unittest.mock import patch

from app import professional_review_v031_a6 as group
from app.validation_workspace_v030_a1 import Session
from app.validation_findings_v031_a4 import save_existing
from noark5_workflow.reporting import qa_review_v021_a13 as ledger
from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index, load_review_events
from noark5_workflow.reporting.qa_complete_report_v023_a13 import _review_fields, _event_revision


class GroupBatchTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work=Path(tmp.name)
        self.values=dict(status='requires_clarification',comment='Syntetisk gruppeavklaring',
            user=SimpleNamespace(user_id='synthetic',as_dict=lambda:{'user_id':'synthetic'}),
            include_in_ks=True,include_in_depot=False)
        (self.work/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':'synthetic'}))
        self.report=self.work/'report.json'
        self.report.write_text('{}')
        self.digest=sha256(self.report.read_bytes()).hexdigest()

    def setup_group(self, count=301, *, context_only=False):
        rows=[dict(source='Arkade 5',test_id='N5.32',severity='ERROR',message='Synthetic',
                   file=f'file-{i}',source_ref='report.json',archive_part_id='part-a') for i in range(count)]
        if context_only:
            rows[0].pop('archive_part_id')
            rows[0]['context']='Arkivdel (systemID, tittel): part-a, Synthetic'
        rows.append(dict(rows[-1],file='other-part',archive_part_id='part-b'))
        self.snapshot={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1',
                'work_identity':{'job_uid':'synthetic'},
                'evidence_manifest':[{'kind':'dwm_depot','path':'report.json','sha256':self.digest}],
                'findings':rows,'findings_complete':True,'full_finding_count':len(rows)}
        self.index=build_paged_index(self.work,self.snapshot)
        self.session=Session(SimpleNamespace(work=self.work),'report.json',self.digest,'5.0',
                             [('part-a','A'),('part-b','B')],0,{},qa_index=self.index)
        key=group.page(self.session,level=8)['rows'][0]['key']
        self.params=dict(part='part-a',level=8,severity='all',group=key)

    def preview(self):
        return group.preview_group_batch(self.session,**self.params)

    def save(self, plan, **opts):
        return group.save_group(self.session,plan['keys'],expected_plan=plan,
                                **self.params,values=self.values,**opts)

    def events(self):
        return load_review_events(self.work,self.index)

    def test_large_population_preview_is_bounded_and_read_only(self):
        self.setup_group(10000)
        p=self.preview()
        self.assertEqual((p['total'],len(p['keys'])),(10000,100))
        self.assertEqual(len(set(p['keys'])),100)
        self.assertEqual(p['binding']['report_sha'],self.digest)
        self.assertEqual(p['binding']['index_sha'],self.index['index_sha256'])
        self.assertEqual(self.events(),{})
        self.assertFalse((self.work/ledger.REVIEW_DIR).exists())

    def test_mixed_status_cancel_resume_and_current_report_selection(self):
        self.setup_group()
        initial=self.preview()
        # An already approved/context-documented individual never becomes a
        # batch candidate; historic event stays byte-identical.
        prior=save_existing(self.session,initial['rows'][0],
                         **dict(self.values,status='context_documented',comment='Individuell vurdering'))
        historical=self.work/ledger.REVIEW_DIR/(prior['event_id']+'.json')
        original=historical.read_bytes()
        with self.assertRaisesRegex(ValueError,'endret'):
            self.save(initial)
        p=self.preview()
        self.assertEqual(p['total'],300)
        self.assertNotIn(prior['finding_key'],p['keys'])
        progress=[]
        result=self.save(p,cancelled=lambda:len(progress)>=7,
                         progress=lambda msg:progress.append(msg) if 'vurderinger lagret' in msg else None)
        self.assertEqual((result['saved'],result['total']),(7,100))
        self.assertIn('Avbrutt',result['error'])
        events=self.events()
        rev=_event_revision(events)
        self.assertEqual(len(events),8)
        for key in p['keys'][:7]:
            event=events[key]
            self.assertEqual(event['status'],'requires_clarification')
            self.assertEqual(_review_fields({},event,'ks')['review_comment'],self.values['comment'])
            self.assertEqual(_review_fields({},event,'depot')['review_comment'],'')
        next_plan=self.preview()
        self.assertEqual(next_plan['total'],293)
        self.assertTrue(set(next_plan['keys']).isdisjoint(events))
        self.assertEqual(self.save(next_plan)['saved'],100)
        self.assertEqual(len(self.events()),108)
        self.assertNotEqual(_event_revision(self.events()),rev)
        self.assertEqual(historical.read_bytes(),original)
        self.assertEqual(self.preview()['total'],193)
        self.assertEqual(group.page(self.session,part='part-b',status='new')['unreviewed'],1)

    def test_revised_binding_and_changed_pending_total_fail_before_writes(self):
        self.setup_group()
        p=self.preview()
        changed=dict(p,binding=dict(p['binding'],index_sha='0'*64))
        with self.assertRaisesRegex(ValueError,'endret'):
            self.save(changed)
        # Review a later row outside the first 100. Membership is unchanged,
        # but the confirmed total is not.
        later=group.page(self.session,**self.params,grouped=False,status='new',page_size=100,page=2)['rows'][0]
        save_existing(self.session,later,**self.values)
        self.assertEqual(self.preview()['keys'],p['keys'])
        with self.assertRaisesRegex(ValueError,'endret'):
            self.save(p)
        self.assertEqual(len(self.events()),1)

    def test_context_only_never_promoted_to_direct_group(self):
        self.setup_group(101,context_only=True)
        with self.assertRaisesRegex(ValueError,'direkte'):
            self.preview()

    def test_inflight_source_changed_leaves_only_confirmed_event(self):
        self.setup_group(101)
        p=self.preview()
        def progress(msg):
            if msg.startswith('1 av'):
                self.report.write_text('{"endret":true}')
        result=self.save(p,progress=progress)
        self.assertEqual(result['saved'],1)
        self.assertTrue(result['error'])
        self.assertEqual(len(list((self.work/ledger.REVIEW_DIR).glob('*.json'))),1)
        with self.assertRaises(ValueError):
            self.preview()

    def test_atomic_publish_failure_leaves_no_partial_event_and_can_resume(self):
        self.setup_group(101)
        p=self.preview()
        from noark5_workflow.core import atomic_publish_v030_a26 as atomic
        original=atomic.publish_atomic
        calls=[]
        def fail(source,target,**kwargs):
            calls.append(target)
            if len(calls)==2:raise OSError('Syntetisk skrivefeil')
            return original(source,target,**kwargs)
        with patch.object(atomic,'publish_atomic',side_effect=fail):
            result=self.save(p)
        self.assertEqual(result['saved'],1)
        self.assertEqual(len(self.events()),1)
        self.assertEqual(list((self.work/'noark5_evidence').glob('.qa-review-*.tmp')),[])
        self.assertEqual(self.preview()['total'],100)

    def test_shared_writer_rejects_concurrent_group_and_single(self):
        self.setup_group(101)
        p=self.preview()
        with ledger.review_writer(self.work):
            with self.assertRaisesRegex(ValueError,'pågår'):
                self.save(p)
            with self.assertRaisesRegex(ValueError,'pågår'):
                save_existing(self.session,p['rows'][0],**self.values)
        self.assertEqual(self.events(),{})
        self.assertEqual(self.save(p,cancelled=lambda:True)['saved'],0)
