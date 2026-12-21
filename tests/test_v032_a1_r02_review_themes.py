"""Source-bound coordination of aggregate Arkade and individual DWM findings."""
import json
import sys
from types import SimpleNamespace
from hashlib import sha256
from unittest import TestCase
from unittest.mock import patch

from app import professional_review_v031_a6 as review
from app.validation_workspace_v030_a1 import Session
from noark5_workflow.reporting.qa_delivery_v023_a11 import attach_delivery_to_snapshot
from noark5_workflow.reporting.qa_paged_v023_a8 import build_arkade_index
from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index, load_review_events
from noark5_workflow.reporting.qa_complete_report_v023_a13 import export_complete_reports
import test_v023_a11_delivery_qa as fixture
from test_v023_a8_paged_qa import mock_ijson_parse


class CoordinatedThemes(TestCase):
    setUp=fixture.A11DeliveryBridgeTests.setUp
    create=fixture.A11DeliveryBridgeTests.create
    write_report=fixture.A11DeliveryBridgeTests.write_report
    snapshot=fixture.A11DeliveryBridgeTests.snapshot

    def prepare(self, *, n=19, ark_n=19, duplicate=False, context='', lines=(), value='Under behandling', journal='Arkivert', test_id='N5.15', label='Saksmappestatus'):
        self.create(n,journal=journal)
        (self.work/"noark5_evidence").mkdir()
        (self.work/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':self.uid}))
        rel='external_evidence/arkade5/one/normalized/arkade5_results.json'
        original=self.work/'external_evidence/arkade5/one/source/arkade.json'
        original.parent.mkdir(parents=True);original.write_text('{}')
        h=sha256(original.read_bytes()).hexdigest()
        path=self.work/rel;path.parent.mkdir(parents=True)
        result={'result_type':'Error','message':f'{label}: {value} - Antall: {ark_n}',
                'result_set_path':[context] if context else [],'location':{'file_name':'arkivstruktur.xml','line_numbers':list(lines)}}
        path.write_text(json.dumps({'format_version':2,'source_system':'Arkade 5','source':{'sha256':h},
            'tests':[{'test_id':test_id,'source_status':'error','number_of_errors':2 if duplicate else 1,
                       'results':[result,result] if duplicate else [result]}]}))
        # Use actual production A8 stream projection, substituting only the
        # JSON event parser for environments without the optional ijson wheel.
        with patch.dict(sys.modules,{'ijson':SimpleNamespace(parse=mock_ijson_parse,JSONError=ValueError)}):
            a8=build_arkade_index(self.work,rel,original_sha256=h,job_uid=self.uid,
                                  preserved_relative=original.relative_to(self.work).as_posix(),canonical_keys=True)
        snap=self.snapshot();snap['model_id']='ikamr.dwm.noark5.qa-decision.a12.v1'
        snap=attach_delivery_to_snapshot(self.work,snap)
        snap['a8_paged_index']=a8
        snap['findings']+=a8['preview']
        snap['full_finding_count']+=a8['finding_count']
        self.snap=snap;self.index=build_paged_index(self.work,snap)
        self.session=Session(SimpleNamespace(work=self.work),self.report_rel,self.index['depot_sha256'],
                            '5.0',[('AD-1','Synthetic')],0,{},qa_index=self.index)

    def test_one_assessment_two_sources_and_one_report_comment(self):
        self.prepare()
        result=review.page(self.session)
        linked=[r for r in result['rows'] if r['coordinated']]
        self.assertEqual(len(linked),1)
        row=linked[0];self.assertEqual(row['scope_total'],20)
        self.assertEqual(row['title'],'19 saksmapper har status «Under behandling» ved avlevering')
        self.assertIn('Avsluttet / Utgår',row['requirement'])
        self.assertTrue(row['sources'].startswith('DWM + Arkade 5'))
        self.assertEqual(row['display_total'],19)
        self.assertEqual(row['display_counts']['unreviewed'],19)
        self.assertEqual(len([r for r in review.page(self.session,level=5)['rows'] if r['coordinated']]),1)
        self.assertFalse(any(r['coordinated'] for r in review.page(self.session,part='AD-1')['rows']))
        params=dict(part='',level=0,severity='all',group=row['key'],collective=True)
        plan=review.preview_group_batch(self.session,**params)
        self.assertEqual(len(plan['keys']),20)
        self.assertEqual(plan['binding']['coordination']['count'],19)
        values=dict(status='acceptable_deviation',comment='Felles begrunnelse for begge kontrollkilder',
                     user=SimpleNamespace(user_id='synthetic',as_dict=lambda:{'user_id':'synthetic'}),
                     include_in_ks=False,include_in_depot=True)
        self.assertEqual(review.save_group(self.session,plan['keys'],expected_plan=plan,values=values,**params)['saved'],20)
        events=load_review_events(self.work,self.index)
        self.assertEqual(len(events),20)
        self.assertEqual({e['finding_source'] for e in events.values()},{'DWM avleveringskontroll','Arkade 5'})
        self.assertEqual(len({e['group_review']['id'] for e in events.values()}),1)
        self.assertFalse(any(r['coordinated'] for r in review.page(self.session)['rows']))
        out=self.root/'out'
        export_complete_reports(self.work,self.snap,self.index,out,page_rows=5)
        html=(out/'depot-rapport-utkast.html').read_text()
        self.assertEqual(html.count(values['comment']),1)
        self.assertIn('N5.15',html);self.assertIn('DWM-AVLEVERING-M052',html)
        self.assertNotIn(values['comment'],(out/'ks-rapport-utkast.html').read_text())
        rows=[json.loads(x) for x in (out/'depot-funn.jsonl').read_text().splitlines()]
        self.assertEqual(sum(r.get('review_group_id') is not None for r in rows),20)
        self.assertTrue(all(r['severity']=='ERROR' for r in rows if r.get('review_group_id')))

    def test_different_count_not_coordinated(self):
        self.prepare(ark_n=18)
        self.assertFalse(any(r['coordinated'] for r in review.page(self.session)['rows']))

    def test_duplicate_aggregate_not_coordinated(self):
        self.prepare(duplicate=True)
        self.assertFalse(any(r['coordinated'] for r in review.page(self.session)['rows']))

    def test_scoped_source_preserved_in_whole_extraction_theme(self):
        self.prepare(context='Arkivdel (systemID, tittel): AD-1, Synthetic')
        self.assertTrue(any(r['coordinated'] for r in review.page(self.session)['rows']))
        row=next(r for r in review.page(self.session,part='AD-1')['rows'] if r['coordinated'])
        self.assertEqual(row['display_total'],19)
        params=dict(part='AD-1',level=0,severity='all',group=row['key'],collective=True)
        plan=review.preview_group_batch(self.session,**params)
        self.assertEqual(len(plan['keys']),20)
        values=dict(status='acceptable_deviation',comment='Syntetisk merknad',
                     user=SimpleNamespace(user_id='synthetic',as_dict=lambda:{'user_id':'synthetic'}),
                     include_in_ks=True,include_in_depot=True)
        self.assertEqual(review.save_group(self.session,plan['keys'],expected_plan=plan,values=values,**params)['saved'],20)
        row=next(r for r in review.page(self.session,part='AD-1',status='commented')['rows'] if r['coordinated'])
        self.assertEqual(row['notes'][0]['count'],20)
        self.assertEqual(row['display_counts']['done'],19)

    def test_old_scoped_dwm_batch_can_explicitly_attach_arkade(self):
        self.prepare(context='Arkivdel (systemID, tittel): AD-1, Synthetic')
        values=dict(status='acceptable_deviation',comment='Eksisterende syntetisk merknad',
                     user=SimpleNamespace(user_id='synthetic',as_dict=lambda:{'user_id':'synthetic'}),
                     include_in_ks=True,include_in_depot=True)
        params=dict(part='AD-1',level=0,severity='all',collective=True)
        # Reproduce a3's separate scoped batch, without rewriting history.
        with patch.object(review.themes,'connections',return_value={}):
            row=next(r for r in review.page(self.session,part='AD-1')['rows'] if r['group'][0]==review.themes.DWM)
            params['group']=row['key']
            plan=review.preview_group_batch(self.session,**params)
            self.assertEqual(review.save_group(self.session,plan['keys'],expected_plan=plan,values=values,**params)['saved'],19)
        before=load_review_events(self.work,self.index)
        row=next(r for r in review.page(self.session,part='AD-1')['rows'] if r['coordinated'])
        params['group']=row['key']
        plan=review.preview_group_batch(self.session,**params)
        self.assertEqual(len(plan['keys']),1)
        self.assertEqual(plan['binding']['prior_review']['comment'],values['comment'])
        self.assertEqual(review.save_group(self.session,plan['keys'],expected_plan=plan,values=values,**params)['saved'],1)
        after=load_review_events(self.work,self.index)
        self.assertEqual({k:after[k] for k in before},before)
        self.assertEqual(len({e['group_review']['id'] for e in after.values()}),1)
        out=self.root/'continued'
        export_complete_reports(self.work,self.snap,self.index,out,page_rows=5)
        html=(out/'depot-rapport-utkast.html').read_text(encoding='utf-8')
        self.assertEqual(html.count(values['comment']),1)
        self.assertIn('20 valgte kildeposter (opprinnelig pulje: 19)',html)

    def test_different_lines_do_not_prevent_common_theme(self):
        self.prepare(lines=[9876])
        row=next(r for r in review.page(self.session)['rows'] if r['coordinated'])
        self.assertIn('Objektidentitet',row['basis'])
        plan=review.preview_group_batch(self.session,part='',level=0,severity='all',group=row['key'],collective=True)
        self.assertIn([9876],[r['lines'] for r in plan['rows']])

    def test_matching_lines_and_exact_journal_mapping(self):
        self.prepare(journal='Journalført',test_id='N5.22',label='Journalstatus',value='Journalført',lines=[1])
        row=next(r for r in review.page(self.session)['rows'] if r['coordinated'])
        self.assertIn('19 journalposter',row['title'])
        self.assertIn('Objektidentitet',row['basis'])

    def test_mismatching_value_remains_separate(self):
        self.prepare(value='Avsluttet')
        self.assertFalse(any(r['coordinated'] for r in review.page(self.session)['rows']))

    def test_workshop_five_pairs_with_legacy_inline_evidence(self):
        self.create(1)
        (self.work/'job.json').write_text(json.dumps({'file_type':'dwm-work-job','job_uid':self.uid}))
        items=[('M052','N5.15','Saksmappestatus','Under behandling',19),
               ('M053','N5.22','Journalstatus','Ferdig fra saksbehandler/leder og klargjort for ekspedering.',35),
               ('M053','N5.22','Journalstatus','Journalført',9),
               ('M053','N5.22','Journalstatus','Reservert av/for saksbehandler.',5),
               ('M054','N5.25','Dokumentstatus','Dokumentet er under redigering',10)]
        rows=[]
        for mid,tid,label,value,n in items:
            for i in range(n):
                rows.append(dict(source='DWM avleveringskontroll',test_id='DWM-AVLEVERING-'+mid,
                                 metadata_id=mid,value=value,delivery_value=False,severity='ERROR',
                                 message='Status ved avlevering',source_ref=self.report_rel,
                                 context=f'{value} Forekomst {i}',file='arkivstruktur.xml',lines=[1]))
            # Historical projection without a separate A8 manifest or direct
            # object scope; this reproduces the visible workshop groups rather
            # than assuming its undocumented raw source fields.
            rows.append(dict(source='Arkade 5',test_id=tid,severity='ERROR',
                             message=f'{label}: {value} - Antall: {n}',source_ref=self.report_rel,
                             context='Resultatsett / Arkivdel',file='Ikke oppgitt',lines=[999]))
        snap=self.snapshot();snap.update(model_id='ikamr.dwm.noark5.qa-decision.a12.v1',
                    findings=rows,findings_complete=True,full_finding_count=len(rows))
        self.index=build_paged_index(self.work,snap)
        self.assertIsNone(self.index['arkade_source_sha256'])
        self.session=Session(SimpleNamespace(work=self.work),self.report_rel,self.index['depot_sha256'],
                             '5.0',[('AD-1','Synthetic')],0,{},qa_index=self.index)
        result=review.page(self.session)
        self.assertEqual(len(result['rows']),5)
        self.assertEqual(sorted(r['display_total'] for r in result['rows']),[5,9,10,19,35])
        self.assertEqual(result['scope_total'],83)
        row=next(r for r in result['rows'] if r['display_total']==19)
        params=dict(part='',level=0,severity='all',group=row['key'],collective=True)
        plan=review.preview_group_batch(self.session,**params)
        self.assertEqual(len(plan['rows']),20)
        values=dict(status='acceptable_deviation',comment='En faglig vurdering',
                    user=SimpleNamespace(user_id='synthetic',as_dict=lambda:{'user_id':'synthetic'}),
                    include_in_ks=True,include_in_depot=True)
        self.assertEqual(review.save_group(self.session,plan['keys'],expected_plan=plan,values=values,**params)['saved'],20)
        self.assertEqual(len(review.page(self.session)['rows']),4)
        after=next(r for r in review.page(self.session,status='all')['rows'] if r['display_total']==19)
        self.assertEqual(after['display_counts']['done'],19)
        self.assertTrue(after['sources'].endswith('vurdert'))
