"""QA-03: exercise the real canonical Work path, not a mocked A8 snapshot."""
import json
from unittest import TestCase
from types import SimpleNamespace

import test_v021_a12_qa_decision as fixture
from noark5_workflow.reporting import qa_decision_v021_a12 as legacy
from noark5_workflow.reporting.qa_workflow_v022_a3 import build_review_snapshot_v022_a3
from noark5_workflow.reporting.qa_paged_review_v023_a12 import (
    build_paged_index, review_page, save_review_for_page, load_review_events,
    PagedReviewError, finding_key,
)
from noark5_workflow.reporting.qa_complete_report_v023_a13 import export_complete_reports


class CompleteCanonicalKSTests(TestCase):
    setUp = fixture.A12Reports.setUp
    put = fixture.A12Reports.put

    def make(self, count, *, import_id='one', duplicate=False):
        self.arkrel = f'external_evidence/arkade5/{import_id}/normalized/arkade5_results.json'
        base = self.arkrel.rsplit('/normalized/',1)[0]
        original = self.put(base+'/source/arkade.json', {'synthetic_import':import_id,'n':count})
        original_hash = fixture.digest(original)
        tests = [{'test_id':'N5.15','source_status':'error','number_of_errors':count,
                  'results':[{'result_type':'Error' if i%2==0 else 'Warning',
                              'message':'Repeterende funn' if duplicate else f'Syntetisk funn {i}',
                              'result_set_path':['Arkivdel (systemID, tittel): part-1, Synthetic'],
                              'location': {'file_name':'arkivstruktur.xml','line_numbers': [] if duplicate else [i+1]}}
                             for i in range(count)]}]
        # Add a missing filename to verify the historical canonical key.
        tests[0]['results'][0].pop('location')
        self.ark=self.put(self.arkrel, {'format_version':2,'source_system':'Arkade 5',
                                        'evidence_type':'external_validation_report',
                                        'source':{'sha256':original_hash},'summary':{},'tests':tests})
        meta = {'format_version':2,'import_id':import_id,'imported_by':{'job_id':'JOB-001'},
                'normalized_file':self.arkrel,
                'source':{'sha256':original_hash,'preserved_file':original.relative_to(self.work).as_posix()}}
        self.put(base+'/manifest.json', meta)
        depot=json.loads(self.depot.read_text(encoding='utf-8'))
        depot['external_validation']={'arkade5':{'imports':[{'normalized_file':self.arkrel,
                                             'source_sha256':original_hash}]}}
        self.put(self.depot.relative_to(self.work),depot)
        ext=json.loads(self.ext.read_text(encoding='utf-8'))
        from noark5_workflow.analysis.canonical_external_import_v0115_a10 import inspect_selected_external
        analysis=inspect_selected_external(self.ark,self.arkrel)
        ext['sources']=[{'evidence':{'work_relative_path':self.arkrel,'sha256':fixture.digest(self.ark)},
                         'analysis':analysis}]
        self.put(self.ext.relative_to(self.work), ext)
        return analysis

    def shot(self, **kwargs):
        return build_review_snapshot_v022_a3(work=self.work, **kwargs)

    def test_boundaries_and_full_index_and_filters(self):
        for count in (299,300,301,10000):
            with self.subTest(count=count):
                analysis=self.make(count, import_id=f'run-{count}')
                self.assertLess(len(analysis['records'][0]['reported_issues']), count)
                snap=self.shot()
                self.assertEqual(snap['arkade']['finding_count'], count)
                self.assertFalse(snap['findings_complete'])
                self.assertEqual(snap['full_finding_count'], count+2)
                self.assertLessEqual(len(snap['arkade']['findings']),250)
                index=build_paged_index(self.work,snap)
                self.assertEqual(index['finding_count'],count+2)
                self.assertEqual(index['source_counts']['Arkade 5'],count)
                rows=review_page(self.work,index,source='Arkade 5',test_id='N5.15',
                                 severity='WARNING',page_size=100)
                self.assertEqual(rows['total'],count//2)
                last=review_page(self.work,index,source='Arkade 5',page=(count-1)//100,page_size=100)
                self.assertEqual(len(last['rows']), count%100 or 100)
                self.assertEqual(build_paged_index(self.work,self.shot())['index_sha256'],index['index_sha256'])

    def test_history_and_duplicate_occurrences_and_complete_export(self):
        self.make(301,duplicate=True)
        shot=self.shot()
        index=build_paged_index(self.work,shot)
        page=review_page(self.work,index,source='Arkade 5',page=3,page_size=100)
        row=page['rows'][0]
        self.assertIn('review_occurrence_uid',row)
        self.assertEqual(finding_key(row),row['finding_key'])
        user=SimpleNamespace(user_id='synthetic',as_dict=lambda:{'display_name':'Test','user_id':'synthetic'})
        ev=save_review_for_page(self.work,shot,index,row,status='requires_clarification',
                               comment='Avklar siste forekomst',user=user)
        self.assertEqual(load_review_events(self.work,index)[row['finding_key']]['event_id'],ev['event_id'])
        self.assertEqual(build_paged_index(self.work,self.shot())['index_sha256'],index['index_sha256'])
        out=self.output/'full'
        result=export_complete_reports(self.work,shot,index,out,page_rows=100)
        self.assertEqual(result['finding_count'],303)
        from app.validation_presentation_v030_a2 import scoped_db
        from noark5_workflow.reporting.qa_paged_review_v023_a12 import _open_index
        _, db = _open_index(self.work,index,digest=True)
        grouped = scoped_db(db,'part-1','all',{'part-1','part-2'},reviews=load_review_events(self.work,index))
        self.assertEqual(grouped['total'],301)
        self.assertEqual(sum(n for _,n in grouped['groups']),301)
        self.assertEqual(grouped['reviewed'],1)
        from noark5_workflow.reporting import professional_report_v027_a32 as report
        from noark5_workflow.reporting import professional_status_v027_a33 as status
        self.assertEqual(report.load_catalog(self.work,shot,index).qa_counts['depot'],1)
        model=status.build_status(self.work,shot,index)
        self.assertTrue(model)
        rows=[json.loads(line) for line in (out/'depot-funn.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual(len({x['finding_key'] for x in rows}),303)
        self.assertEqual(sum(x.get('review_comment')=='Avklar siste forekomst' for x in rows),1)
        self.make(301,import_id='new',duplicate=True)
        new=build_paged_index(self.work,self.shot())
        self.assertFalse(load_review_events(self.work,new))

    def test_legacy_key_is_preserved_and_changed_source_rejected(self):
        self.make(301)
        shot=self.shot()
        index=build_paged_index(self.work,shot)
        row=review_page(self.work,index,source='Arkade 5')['rows'][0]
        legacy_row={'source':'Arkade 5','test_id':'N5.15','severity':'ERROR',
                    'message':'Syntetisk funn 0','context':'Arkivdel (systemID, tittel): part-1, Synthetic','file':'Ikke oppgitt',
                    'lines':[],'source_ref':self.arkrel}
        self.assertEqual(row['finding_key'],finding_key(legacy_row))
        user=SimpleNamespace(user_id='synthetic',as_dict=lambda:{'display_name':'Test','user_id':'synthetic'})
        event=save_review_for_page(self.work,shot,index,row,status='requires_clarification',comment='Behold',user=user)
        self.assertEqual(event['finding_source_sha256'],index['arkade_source_sha256'])
        self.ark.write_text(self.ark.read_text(encoding='utf-8')+' ',encoding='utf-8')
        with self.assertRaises(ValueError):
            self.shot()
        with self.assertRaises(PagedReviewError):
            load_review_events(self.work,index)
        # New valid canonical revision at the same path (same depot bytes).
        ext=json.loads(self.ext.read_text(encoding='utf-8'))
        ext['sources'][0]['evidence']['sha256']=fixture.digest(self.ark)
        self.put(self.ext.relative_to(self.work),ext)
        changed=build_paged_index(self.work,self.shot())
        self.assertEqual(changed['depot_sha256'],index['depot_sha256'])
        self.assertNotIn(row['finding_key'],load_review_events(self.work,changed))

    def test_cancel_during_stream_and_missing_import_fail_closed(self):
        self.make(10000)
        calls=0
        def cancelled():
            nonlocal calls
            calls+=1
            return calls>500
        with self.assertRaisesRegex(ValueError,'avbrutt'):
            self.shot(cancelled=cancelled)
        self.assertFalse(list((self.work/'noark5_evidence/qa_index_v023_a8').glob('*.sqlite')))
        self.assertFalse(list((self.work/'noark5_evidence/qa_index_v023_a8').glob('.a8-*')))
        (self.ark.parent.parent/'manifest.json').unlink()
        with self.assertRaises(ValueError):
            self.shot()

    def test_no_linked_source_does_not_publish_trimmed_preview(self):
        self.make(301)
        depot=json.loads(self.depot.read_text(encoding='utf-8'))
        depot.pop('external_validation')
        self.put(self.depot.relative_to(self.work),depot)
        with self.assertRaisesRegex(legacy.ReportInputError,'Ufullstendig Arkade'):
            self.shot()

    def test_native_test_table_streams_large_details(self):
        from app import ks_workshop_v022_a12 as workshop
        from unittest.mock import patch
        self.make(301)
        raw=self.put('arkade5_v1/noark5/arkade-testrapporter_test/test-testrapport.json',
                     {'TestsResults':[{'TestId':'N5.15','TestName':'Synthetic',
                                       'NumberOfErrors':301,'Results':[{'message':'x'*100}]*301}]})
        with patch.object(workshop,'MAX_JSON',1024):
            self.assertEqual(list(workshop._native_arkade_tests(raw)),
                             [{'TestId':'N5.15','TestName':'Synthetic','NumberOfErrors':301}])

    def test_linked_import_without_a220_and_original_tamper(self):
        self.make(301)
        self.ext.unlink()
        shot=self.shot()
        info=build_paged_index(self.work,shot)
        self.assertEqual(info['source_counts']['Arkade 5'],301)
        with self.assertRaisesRegex(legacy.ReportInputError,'sidevis'):
            legacy.publish(shot,self.output/'partial',work=self.work)
        original=self.ark.parent.parent/'source/arkade.json'
        original.write_text('{"changed":true}',encoding='utf-8')
        with self.assertRaises(ValueError):
            self.shot()
