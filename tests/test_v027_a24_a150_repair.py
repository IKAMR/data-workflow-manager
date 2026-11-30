"""A24 regressions: selected repair source, immutable history and completion gate.

The fixture uses actual persisted Work shapes. The slow validator and API are
simulated in the sequence tests; the source/hash checks themselves are real.
"""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace as NS, ModuleType
from unittest.mock import patch
import json
import sys
import tempfile
import threading
import unittest

import app
from app import repair_v027_a24 as repair
from app import validator_failure_v027_a22 as a22
from gui_qt.repair_v027_a24 import confirmation_labels
from noark5_workflow.reporting.qa_decision_v021_a12 import _find_depot, ReportInputError


class RepairFixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.uid = '11111111-1111-4111-8111-111111111111'
        self.jid = 'JOB-001'
        self.source = r'G:\archive\source'
        self.work_name = r'G:\archive\work'
        self.run = '20261130T120022Z-12345678'
        self.cli = 'JOB-001-noark5_test-20261130-130022-555555'
        self.old_failure = {'kind':'source_access_denied', 'cli_run_id':'old-cli',
                            'raw_result_id':'old-error', 'message':'Access denied'}
        self.props = {'job_id':self.jid,'job_uid':self.uid,'source_extraction':self.source,
                      'work_operations':self.work_name, 'operation_params': {a22.STATE_KEY:{a22.A150:self.old_failure}}}
        self.owner = {'file_type':'dwm-work-job','format_version':1,'job_uid':self.uid,'job':self.props}
        self.write('job.json',self.owner)
        self.prefix = 'external_evidence/arkade5/new-report'
        original = self.write(self.prefix+'/source/report.json', {'Summary':{'ArchiveType':'Noark5'}, 'TestsResults':[{'TestId':'N5.47','NumberOfErrors':2}]})
        self.original_sha = repair.digest(original)
        self.normalized = self.prefix+'/normalized/arkade5_results.json'
        self.write(self.normalized, {'format_version':2,'source_system':'Arkade 5','source':{'sha256':self.original_sha},'tests':[{'test_id':'N5.47','source_status':'error'}]})
        self.manifest_rel = self.prefix+'/manifest.json'
        self.manifest = {'format_version':2,'import_id':'new-report','imported_by':{'mode':'arkade5_cli_auto_import','job_id':self.jid,'run_id':self.cli},
                         'source':{'preserved_file':self.prefix+'/source/report.json','sha256':self.original_sha}, 'normalized_file':self.normalized}
        self.write(self.manifest_rel,self.manifest)
        cli_prefix = f'external_runs/arkade5/{self.jid}/noark5_test/{self.cli}/'
        self.cli_rel = cli_prefix+'manifest.json'
        out = b'[Information] Arkade successfully finished\r\n'
        self.bytes(cli_prefix+'stdout.txt',out)
        self.bytes(cli_prefix+'stderr.txt',b'')
        self.cli_doc = {'tool_id':'arkade5','operation_id':'noark5_test','job_id':self.jid,'run_id':self.cli,
                        'ok':True,'exit_code':0,'cancelled':False,'timed_out':False,'started_at':'2026-11-30T12:00:22.555+00:00',
                        'finished_at':'2026-11-30T12:02:00.800+00:00',
                        'metadata':{'source_extraction':self.source,'work_operations':self.work_name,'arkade_output_dir':self.work_name+'\\arkade5_v2.13.1\\noark5'},
                        'stdout':{'sha256_utf8':sha256(out.replace(b'\r\n',b'\n')).hexdigest()},'stderr':{'sha256_utf8':sha256(b'').hexdigest()}}
        self.write(self.cli_rel,self.cli_doc)
        self.record_run(repair.A150,self.run, {'cli_succeeded':True,'noark_report_missing':False,'import_failed':0,'imported':1,'already_imported':0},
                        outputs=[self.cli_doc['metadata']['arkade_output_dir']])
        self.record = {'source_operation':repair.A150,'source_completed':True,'source_run_id':self.run,
                       'status':'pending','pending':list(repair.CHAIN),'done':[], 'deferred':[], 'not_configured':[], 'error':'',
                       'a24_original_failure':deepcopy(self.old_failure),'a24_runs':{}}
        ref,m = repair.noark_import(self.work)
        self.record['a24_source'] = {**repair._cli_source(self.work,m,self.run),'reference':ref,'pronom_csv_sha256':'csvhash'}

    def bytes(self,rel,data):
        path=self.work/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data);return path

    def write(self,rel,obj):
        return self.bytes(rel,(json.dumps(obj,ensure_ascii=False)+'\n').encode())

    def store(self,record):
        self.props['operation_params'][repair.STATE]=deepcopy(record)
        self.write('job.json',self.owner)

    def record_run(self,oid,rid,data=None,outputs=None,ok=True):
        stem=f'run_logs/{self.jid}/{rid}'
        self.write(stem+'.json',{'job_id':self.jid,'job_uid':self.uid,'run_id':rid,'operation_id':oid,'run_kind':'subjob',
                                  'status':'finished' if ok else 'failed','started_at':'2026-11-30T12:00:22+00:00','completed_at':'2026-11-30T12:02:02+00:00'})
        self.bytes(stem+'.log',b'Example run\n')
        raw=self.work/'wf/results/raw-results.jsonl';raw.parent.mkdir(parents=True,exist_ok=True)
        with raw.open('a',encoding='utf-8') as h:
            h.write(json.dumps({'schema_version':2,'result_id':rid+oid,'operation_id':oid,'ok':ok,'run_id':rid,
                   'job_id':self.jid,'job_uid':self.uid,'source_root':self.source,'recorded_at':'2026-11-30T12:02:01+00:00',
                   'data':data or {},'outputs':outputs or []})+'\n')

    def test_a23_source_is_verified_without_new_cli_id(self):
        self.assertEqual(repair.verify_source(self.work,self.record)['test_count'],1)
        self.assertEqual(repair.verify_source(self.work,self.record)['original_sha256'],self.original_sha)

    def test_arkade_fach_error_does_not_mean_technical_failure(self):
        self.assertEqual(repair.verify_source(self.work,self.record)['file'],self.normalized)

    def test_reject_other_source_even_if_exit_zero(self):
        self.cli_doc['metadata']['source_extraction']='G:/other/source';self.write(self.cli_rel,self.cli_doc)
        with self.assertRaisesRegex(repair.RepairError,'Source'):
            repair.verify_source(self.work,self.record)

    def test_reject_other_cli_run_time(self):
        self.cli_doc['started_at']='2026-11-29T12:00:22+00:00';self.write(self.cli_rel,self.cli_doc)
        with self.assertRaisesRegex(repair.RepairError,'separat A150'):
            repair.verify_source(self.work,self.record)

    def test_reject_access_error_even_with_matching_log_hash(self):
        raw=b'[Error] Access denied\n';self.bytes(self.cli_rel.rsplit('/',1)[0]+'/stdout.txt',raw)
        self.cli_doc['stdout']['sha256_utf8']=sha256(raw).hexdigest();self.write(self.cli_rel,self.cli_doc)
        with self.assertRaisesRegex(repair.RepairError,'teknisk feil'):
            repair.verify_source(self.work,self.record)

    def test_reject_empty_or_changed_report(self):
        self.write(self.normalized,{'format_version':2,'source_system':'Arkade 5','source':{'sha256':self.original_sha},'tests':[]})
        with self.assertRaisesRegex(repair.RepairError,'testlisten'):
            repair.verify_source(self.work,self.record)

    def test_reject_modified_normalized_evidence(self):
        doc=repair.read(self.work/self.normalized);doc['tests'][0]['source_status']='ok';self.write(self.normalized,doc)
        with self.assertRaisesRegex(repair.RepairError,'endret'):
            repair.verify_source(self.work,self.record)

    def test_reject_multiple_imports_and_traversal(self):
        self.write('external_evidence/arkade5/other/manifest.json',{})
        with self.assertRaisesRegex(repair.RepairError,'nøyaktig én'):
            repair.noark_import(self.work)
        with self.assertRaises(repair.RepairError):
            repair.member(self.work,'../job.json')

    def test_a200_only_allows_scoped_verified_plan(self):
        self.record['status']='running';self.store(self.record)
        self.assertEqual(repair.verify_a200(self.work,self.jid,repair.A200)['file'],self.normalized)
        with self.assertRaises(repair.RepairError):
            repair.verify_a200(self.work,self.jid,repair.A210)
        self.record['status']='blocked';self.store(self.record)
        with self.assertRaises(repair.RepairError):
            repair.verify_a200(self.work,self.jid,repair.A200)

    def test_manual_source_does_not_invent_cli_run(self):
        self.manifest['imported_by']={'mode':repair.MANUAL,'job_id':self.jid,'job_uid':self.uid,
                        'source_extraction':self.source,'operator_attested':'true'}
        self.write(self.manifest_rel,self.manifest)
        ref,_=repair.noark_import(self.work);rid='manual-'+self.original_sha[:24]
        self.record.update(source_run_id=rid,a24_source={'mode':'manual','run_id':rid,'reference':ref})
        self.assertEqual(repair.verify_source(self.work,self.record)['file'],self.normalized)
        self.manifest['imported_by']['operator_attested']='false';self.write(self.manifest_rel,self.manifest)
        ref,_=repair.noark_import(self.work);self.record['a24_source']['reference']=ref
        with self.assertRaisesRegex(repair.RepairError,'operatørbekreftelse'):
            repair.verify_source(self.work,self.record)
        with self.assertRaisesRegex(repair.RepairError,'Operatøren'):
            repair._manual_source(self.work,self.work/self.prefix/'source/report.json',False)

    def derived(self):
        master='noark5_tests/xpath/JOB-001__old/master-results.json'
        m=self.write(master,{'tests':[{'test_id':'kdrs.c01'}]})
        sf_file='external_evidence/siegfried/old/pronom_statistics.json';sf_manifest='external_evidence/siegfried/old/manifest.json'
        self.write(sf_file,{'files_total':1});self.write(sf_manifest,{'job_uid':self.uid})
        sf={'file':sf_file,'sha256':repair.digest(self.work/sf_file),'manifest':sf_manifest,'manifest_sha256':repair.digest(self.work/sf_manifest)}
        self.record['a24_baseline']={'master':{'work_relative_path':master,'sha256':repair.digest(m)},'siegfried':sf,'pronom':{}}
        pronom=self.prefix+'/normalized/pronom_statistics.json';self.write(pronom,{'source':{'sha256':'csvhash'}})
        noark={k:self.record['a24_source']['reference'][k] for k in ('file','sha256','manifest','manifest_sha256')}
        ext={'arkade_noark':noark,'arkade_pronom':{**noark,'file':pronom,'sha256':repair.digest(self.work/pronom)},'siegfried_pronom':sf}
        canonical=self.write(repair.ROOT+'canonical-results.json',{'extraction':{'stable_id':self.uid},'sources':[{'source_kind':'dwm_master','reference':self.record['a24_baseline']['master']}],'a7_evidence_sources':ext})
        sha=repair.digest(canonical)
        self.write(repair.ROOT+'canonical-external-analysis.json',{'extraction_stable_id':self.uid,'canonical_reference':{'sha256':sha},
                   'sources':[{'evidence':{'work_relative_path':v['file'],'sha256':v['sha256']}} for v in ext.values()]})
        self.audit={'job_uid':self.uid,'job_id':self.jid,'canonical_sha256':sha,'status':'sources_linked_needs_review','external_analysis_status':'analyzed',
                    'missing_source_families':[],'not_configured_source_families':[],'depot_approval':None,'technical_approval':None,
                    'verified_references':[{'kind':k,'path':v['file'],'sha256':v['sha256']} for k,v in ext.items()]}
        self.write(repair.ROOT+'evidence-audit.json',self.audit)
        views_run='20261130T120303Z-12345678';views=f'noark5_views/{self.jid}__{views_run}'
        self.record_run(repair.A240,views_run,{'source_result_set':self.work_name+'/'+master.rsplit('/',1)[0]})
        self.write(views+'/artifact_manifest.json',self.artifact(repair.A240,views_run))
        self.write(views+'/presentations/depot.json',{'profile':'depot'})
        self.record['a24_views']=repair.verify_views(self.work,views_run,self.record)
        depot_run='20261130T120304Z-12345678';depot=f'noark5_reports/depot_validation/{self.jid}__{depot_run}'
        rel=depot+'/depot_validation_report.json'
        self.record_run(repair.A250,depot_run,{'report_model':self.work_name+'/'+rel})
        self.write(depot+'/artifact_manifest.json',self.artifact(repair.A250,depot_run))
        self.write(rel,{'report_type':'noark5_depot_validation','evidence':{'source_xpath_run':self.work_name+'/'+master.rsplit('/',1)[0],
                    'source_presentation_file':self.work_name+'/'+self.record['a24_views']['relative']},
                    'external_validation':{'arkade5':{'imports':[{'normalized_file':self.normalized,'source_sha256':self.original_sha}]}}})
        self.record['a24_depot']=repair.depot_reference(self.work,depot_run,repair=self.record)
        self.old_depot=self.write('noark5_reports/depot_validation/JOB-001__old/depot_validation_report.json',{'report_type':'noark5_depot_validation'})
        self.record['done']=list(repair.CHAIN[:-1]);self.record['pending']=[repair.A260]
        self.record['a24_runs'][repair.A240]=views_run
        self.store(self.record)
        export=repair.ROOT+'a260_exports_v023_a6/new/'
        files={}
        for name in ('funn.jsonl','funn.csv'):
            path=self.bytes(export+name,b'example\n');files[name]={'sha256':repair.digest(path),'bytes':path.stat().st_size}
        audit_sha=repair.digest(self.work/repair.ROOT/'evidence-audit.json')
        self.write(export+'manifest.json',{'job_uid':self.uid,'automatic_approval':False,'depot_report':rel,'depot_report_sha256':self.record['a24_depot']['sha256'],
                 'evidence_audit_sha256':audit_sha,'source_arkade_sha256':noark['sha256'],'files':files})
        self.draft={'job_uid':self.uid,'status':'UTKAST','automatic_approval':False,'depot_approval':None,'depot_report_source':rel,
                    'evidence_audit_sha256':audit_sha,'source_arkade_sha256':noark['sha256'],'export_manifest':export+'manifest.json'}
        self.write(repair.ROOT+'qa-basis-draft.json',self.draft);self.bytes(repair.ROOT+'qa-basis-draft.html',b'<html>old draft</html>')

    def artifact(self,oid,rid):
        return {'schema_version':2,'operation_id':oid,'run_id':rid,'job_id':self.jid,'job_uid':self.uid,'source_extraction':self.source}

    def test_verified_audit_and_draft_and_pinned_depot(self):
        self.derived()
        self.assertEqual(repair._audit(self.work,self.record)['missing_source_families'],[])
        self.assertTrue(repair._draft(self.work,self.record)['draft_sha256'])
        self.assertEqual(_find_depot(self.work,None)[1],self.record['a24_depot']['relative'])
        self.assertTrue(self.old_depot.exists())

    def test_multiple_depots_without_binding_still_require_selection(self):
        self.derived();self.props['operation_params'].pop(repair.STATE);self.write('job.json',self.owner)
        with self.assertRaisesRegex(ReportInputError,'nøyaktig én'):
            _find_depot(self.work,None)

    def test_wrong_audit_or_draft_never_clears_failure(self):
        self.derived();self.audit['missing_source_families']=['arkade_noark'];self.write(repair.ROOT+'evidence-audit.json',self.audit)
        with self.assertRaisesRegex(repair.RepairError,'evidensdekning'):
            repair._draft(self.work,self.record)
        self.assertIn(a22.A150,self.props['operation_params'][a22.STATE_KEY])

    def test_wrong_depot_hash_rejected(self):
        self.derived();path=self.work/self.record['a24_depot']['relative'];path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaisesRegex(ReportInputError,'endret'):
            _find_depot(self.work,None)

    def test_prior_draft_is_immutable(self):
        self.derived();path=self.work/repair.ROOT/'qa-basis-draft.json';old=path.read_bytes();h=sha256(old).hexdigest()
        repair.preserve_draft(self.work);path.write_bytes(b'new');repair.preserve_draft(self.work)
        self.assertEqual((self.work/repair.ROOT/'history/a24'/h/path.name).read_bytes(),old)

    def test_dialog_labels_are_specific_to_action(self):
        self.assertEqual(confirmation_labels(updating=False,resuming=False)[1],'Kjør deljobb')
        self.assertEqual(confirmation_labels(updating=True,resuming=True)[1],'Start etterbehandling')
        self.assertEqual(confirmation_labels(updating=True,resuming=False)[1],'Start kjøring')
        self.assertIn('Importer',confirmation_labels(updating=False,resuming=False,manual=True)[1])

    def test_resume_executes_only_remaining_step_and_commit_after_validation(self):
        self.derived()
        from noark5_workflow.core.job import Job,JobStatus
        job=Job(self.jid,source_extraction=self.source,workflow_ids=[repair.A150,*repair.CHAIN],status=JobStatus.PARTIAL,progress=1.0,next_operation_index=8)
        job.job_uid=self.uid;job.operation_params=deepcopy(self.props['operation_params']);job.message='Original avvik'
        prior=ModuleType('app.aftercare_v027_a15')
        prior.aftercare_plan=lambda j,o:NS(downstream=repair.CHAIN,not_configured=(),deferred=())
        prior._work=lambda api,jid:self.work
        prior.read_aftercare=lambda j:deepcopy(j.operation_params.get(repair.STATE,{}))
        prior._utc=lambda:'2026-11-30T12:10:00+00:00'
        prior._preflight=lambda *a:None
        def store(api,jid,state,message=''):
            job.set_operation_params(repair.STATE,state);self.store(state)
        prior._store=store
        def runs(work,jid,oid):
            return {p.stem:json.loads(p.read_text())['status'] for p in (self.work/'run_logs'/self.jid).glob('*.json') if json.loads(p.read_text()).get('operation_id')==oid}
        prior._runs=runs
        calls=[]
        def run_subjob(jid,oid,**kw):
            calls.append(oid);self.assertIn(a22.A150,a22.failures(job))
            export = self.draft['export_manifest'].rsplit('/', 1)[0]
            self.record_run(oid,'20261130T120305Z-12345678', {'automatic_approval':False, 'path':self.work_name+'/'+repair.ROOT+'qa-basis-draft.json', 'exports':{'jsonl':export+'/funn.jsonl','csv':export+'/funn.csv'}})
            return True
        def persist(job,kind,detail):
            self.props['operation_params']=deepcopy(job.operation_params);self.write('job.json',self.owner)
        api=NS(_require_job=lambda jid:job,_guard=threading.Lock(),_assert_idle=lambda:None,_dirty=False,
               _persist_work_event=persist,save_job_list=lambda:None,run_subjob=run_subjob)
        with patch.dict(sys.modules,{'app.aftercare_v027_a15':prior}),patch.object(app,'aftercare_v027_a15',prior,create=True):
            self.assertTrue(repair.execute_aftercare(api,self.jid,repair.A150,resume=True))
        self.assertEqual(calls,[repair.A260]);self.assertEqual(job.status,JobStatus.OK)
        self.assertEqual(a22.failures(job),{});self.assertEqual(job.progress,1.0)
        self.assertEqual(job.operation_params[repair.STATE]['a24_original_failure'],self.old_failure)


if __name__=='__main__':
    unittest.main()
