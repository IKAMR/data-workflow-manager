"""Workshop QA-06: explicit collective review without overwriting earlier events."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from hashlib import sha256
import unittest
from unittest.mock import patch

from app import professional_review_v031_a6 as review
from app.validation_workspace_v030_a1 import Session
from app.validation_findings_v031_a4 import save_existing
from noark5_workflow.reporting import qa_review_v021_a13 as ledger
from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index, load_review_events
from noark5_workflow.reporting import qa_complete_report_v023_a13 as report


class CollectiveReviewTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.work=self.root/'work';self.work.mkdir()
        (self.work/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':'synthetic'}),encoding='utf-8')
        self.source=self.work/'report.json';self.source.write_text('{}',encoding='utf-8')
        self.digest=sha256(self.source.read_bytes()).hexdigest()
        self.user=SimpleNamespace(user_id='synthetic',as_dict=lambda:{'user_id':'synthetic'})
        self.values=dict(status='acceptable_deviation',comment='Syntetisk felles begrunnelse',
                         user=self.user,include_in_ks=False,include_in_depot=True)

    def make(self,n=20,unbound=False):
        findings=[dict(source='DWM avleveringskontroll',test_id='DWM-AVLEVERING-M053',
                        metadata_id='M053',value='Journalført',message='Synthetic status',
                        severity='ERROR',file=f'object-{i}',source_ref='report.json',
                        archive_part_id='part-a' if i<n-1 else 'part-b') for i in range(n)]
        if unbound:findings[0].pop('archive_part_id')
        self.snapshot={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1',
            'work_identity':{'job_uid':'synthetic'},
            'evidence_manifest':[{'kind':'dwm_depot','path':'report.json','sha256':self.digest}],
            'findings':findings,'findings_complete':True,'full_finding_count':len(findings)}
        self.index=build_paged_index(self.work,self.snapshot)
        self.session=Session(SimpleNamespace(work=self.work),'report.json',self.digest,'5.0',
                            [('part-a','A'),('part-b','B')],0,{},qa_index=self.index)
        self.params=dict(part='',level=0,severity='all',group=review.page(self.session)['rows'][0]['key'])

    def preview(self,**params):
        return review.preview_group_batch(self.session,collective=True,**dict(self.params,**params))

    def save(self,plan,**opts):
        return review.save_group(self.session,plan['keys'],collective=True,expected_plan=plan,
                                 values=self.values,**self.params,**opts)

    def events(self):return load_review_events(self.work,self.index)

    def test_19_of_20_in_one_action_and_recipient_complete_report(self):
        self.make()
        p=self.preview()
        prior=save_existing(self.session,p['rows'][0],
             **dict(self.values,status='context_documented',comment='Individuell syntetisk vurdering'))
        original=(self.work/ledger.REVIEW_DIR/(prior['event_id']+'.json')).read_bytes()
        with self.assertRaisesRegex(ValueError,'endret'):self.save(p)
        p=self.preview()
        self.assertEqual((p['total'],len(p['keys'])),(19,19))
        self.assertEqual(p['binding']['group_counts'],{'':19,'context_documented':1})
        self.assertEqual(self.save(p)['saved'],19)
        events=self.events()
        group_events=[e for e in events.values() if 'group_review' in e]
        self.assertEqual(len(group_events),19)
        self.assertEqual(len({e['group_review']['id'] for e in group_events}),1)
        self.assertTrue(all(e['status']=='acceptable_deviation' for e in group_events))
        self.assertEqual((self.work/ledger.REVIEW_DIR/(prior['event_id']+'.json')).read_bytes(),original)
        self.assertEqual(review.page(self.session,status='all')['done'],20)
        self.assertEqual(review.page(self.session,status='all')['unreviewed'],0)
        self.assertEqual(self.source.read_text(encoding='utf-8'),'{}')
        target=self.root/'report'
        report.export_complete_reports(self.work,self.snapshot,self.index,target,page_rows=5)
        depot=(target/'depot-rapport-utkast.html').read_text(encoding='utf-8')
        self.assertEqual(depot.count(self.values['comment']),1)
        self.assertIn('19 av 19',depot)
        self.assertNotIn(self.values['comment'],(target/'ks-rapport-utkast.html').read_text(encoding='utf-8'))
        details=''.join(p.read_text(encoding='utf-8') for p in (target/'depot-detaljer').glob('*.html'))
        self.assertNotIn(self.values['comment'],details)
        self.assertEqual(details.count('Samlet vurdering – se felles merknad'),19)
        depot_rows=[json.loads(s) for s in (target/'depot-funn.jsonl').read_text(encoding='utf-8').splitlines()]
        ks_rows=[json.loads(s) for s in (target/'ks-funn.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual(sum('review_group_id' in r for r in depot_rows),19)
        self.assertFalse(any('review_group_id' in r or r['review_comment']==self.values['comment'] for r in ks_rows))
        self.assertEqual({r['severity'] for r in depot_rows},{'ERROR'})
        # Editing a single member does not rewrite the group or the other events.
        row=review.page(self.session,grouped=False,status='all')['rows'][1]
        save_existing(self.session,row,**dict(self.values,comment='Ny individuell merknad'))
        groups=report.selected_group_reviews(self.events(),'depot')
        self.assertEqual(next(iter(groups.values()))[1],18)

    def test_unassigned_member_blocks_whole_group_and_scoped_preview(self):
        self.make(unbound=True)
        with self.assertRaisesRegex(ValueError,'direkte'):self.preview()
        p=self.preview(part='part-b')
        self.assertEqual(p['total'],1)
        self.assertEqual(self.events(),{})
        with self.assertRaises(ValueError):self.save(p)
        self.assertEqual(self.events(),{})

    def test_large_partial_batch_and_resume_preserves_provenance(self):
        self.make(205)
        p=self.preview()
        self.assertEqual((p['total'],len(p['keys'])),(205,100))
        calls=[]
        result=self.save(p,cancelled=lambda:len(calls)>=3,
                         progress=lambda msg:calls.append(msg) if 'vurderinger lagret' in msg else None)
        self.assertEqual(result['saved'],3)
        self.assertIn('Avbrutt',result['error'])
        groups=report.selected_group_reviews(self.events(),'depot')
        event,count=next(iter(groups.values()))
        self.assertEqual((count,event['group_review']['planned_count']),(3,100))
        p=self.preview()
        self.assertEqual(p['total'],202)
        self.assertEqual(self.save(p)['saved'],100)
        self.assertEqual(len(report.selected_group_reviews(self.events(),'depot')),2)
        self.assertEqual(self.preview()['total'],102)

    def test_confirmation_and_comment_required(self):
        self.make()
        p=self.preview()
        with self.assertRaises(ValueError):
            review.save_group(self.session,p['keys'],collective=True,values=self.values,**self.params)
        self.values['comment']=''
        result=self.save(p)
        self.assertEqual(result['saved'],0)
        self.assertEqual(self.events(),{})
