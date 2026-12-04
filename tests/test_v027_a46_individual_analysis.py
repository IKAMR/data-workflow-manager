"""A46 regressions: saved values and provenance, not new XML tests."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app import individual_analysis_v027_a46 as a46


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class IndividualAnalysisTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name) / 'Work'
        self.work.mkdir()
        self.job_id, self.uid = 'JOB-001', 'uid-1'
        self.source = r'I:\archive\source\content'
        self.run = 'noark5_tests/xpath/JOB-001__run-original'
        self.report_rel = 'noark5_reports/depot_validation/JOB-001__run-report/depot_validation_report.json'
        self.master_rel = self.run + '/master-results.json'
        self.canonical_rel = 'noark5_evidence/canonical-results.json'
        self.audit_rel = 'noark5_evidence/evidence-audit.json'
        self.job = {'file_type': 'dwm-work-job', 'job_uid': self.uid,
                    'job': {'job_uid': self.uid, 'job_id': self.job_id, 'source_extraction': self.source}}
        self.put('job.json', self.job)
        self.report = {'report_type': 'noark5_depot_validation',
                       'archive_parts': [{'archive_part': {'system_id': x, 'title': 'Lik tittel'}} for x in ('p1','p2')],
                       'evidence': {'source_xpath_run': r'I:\historisk\Work\noark5_tests\xpath\JOB-001__run-original'},
                       'delivery_validation': {'version': '5.0'}}
        self.put(self.report_rel, self.report)
        for folder, op, run_id in ((self.run, 'run_noark5_xpath_tests_2026', 'run-original'),
                                  (self.report_rel.rsplit('/',1)[0], 'build_noark5_depot_report','run-report')):
            self.put(folder+'/artifact_manifest.json', {'schema_version':2, 'job_uid':self.uid,
                'job_id':self.job_id,'operation_id':op,'run_id':run_id,'source_extraction':self.source})
        self.snapshot = SimpleNamespace(work=self.work, job_id=self.job_id, job_uid=self.uid,
                                        report_path=self.work/self.report_rel)
        self.values = {'status_counts': {'Avsluttet': 5, 'Under behandling': 2}, 'folder_count': 7,
                       'empty_map': {}, 'null_value': None, 'zero': 0,
                       '_archive_parts': [{'archive_part': {'system_id': 'p1','title':'Lik tittel'},
                                           'values': {'status_counts': {'Avsluttet': 5}, 'folder_count': 5, 'zero':0}},
                                          {'archive_part': {'system_id': 'p2','title':'Lik tittel'},
                                           'values': {'status_counts': {'Under behandling': 2},'folder_count':2}}],
                       '_reconciliation': {'folder_count': {'status':'match','total':7,'archive_parts_sum':7}}}
        self.payloads = {'kdrs.c13': {'status':'ok','values':self.values},
                         'kdrs.c19': {'status':'source_missing'},
                         'kdrs.c01': {'status':'ok','values':{'archive_count':1}},
                         'kdrs.u01': {'status':'ok','values':{'legacy':999}}}
        self.publish()
        self.mapping = json.loads(a46.MAPPING.read_text(encoding='utf-8'))
        self.routes = {r['id']: r for r in self.mapping['coverage']}
        self.history = {r['id']: {'id':r['id'], 'legacy':['U01','U02'], 'status':'covered',
                                  'tests':[], 'scope':['whole_extraction','archive_part']}
                        for r in self.mapping['coverage']}
        self.catalog = {'kdrs.c13': {'name':'Mapper pr. status', 'source_xml':'arkivstruktur.xml',
                         'execution':{'metrics':[{'id':'status_counts'},{'id':'folder_count'},{'id':'missing'}],
                                      'archive_part_metrics':[{'id':'status_counts'},{'id':'folder_count'}]}}}

    def put(self, rel, obj):
        p = self.work / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, ensure_ascii=False), encoding='utf-8')
        return p

    def publish(self):
        entries, obs = [], []
        for tid, payload in self.payloads.items():
            rel = 'results/' + tid.replace('.', '_') + '.json'
            p = self.put(self.run+'/'+rel, dict(payload, test_id=tid))
            ok = payload['status']=='ok'
            entries.append({'test_id':tid,'status':payload['status'],'result_file':rel,
                            'role':'master' if ok else 'master_test_unavailable',
                            'availability':'available' if ok else 'unavailable'})
            obs.append({'source_kind':'dwm_master','test_id':tid,'status':payload['status'],
                        'run_reference':self.master_rel,'availability':'available' if ok else 'unavailable',
                        'authoritative_internal_master':ok,
                        'evidence':[{'work_relative_path':self.run+'/'+rel,'sha256':digest(p)}]})
        master = self.put(self.master_rel, {'format_version':1,'source':{'execution_profile':'normal'}, 'tests':entries})
        canonical = self.put(self.canonical_rel, {'model_id':'noark5.canonical-results.v1','extraction':{'stable_id':self.uid},
                    'sources':[{'source_kind':'dwm_master','execution_profile':'normal','reference':{
                        'work_relative_path':self.master_rel,'sha256':digest(master)}}], 'observations':obs})
        self.put(self.audit_rel, {'model_id':'dwm.noark5.evidence-audit.a7.v1','job_uid':self.uid,
                                 'job_id':self.job_id,'canonical_sha256':digest(canonical)})

    def load(self, part_id='', **kwargs):
        return a46.load_individual_analysis(self.snapshot,part_id=part_id,include_documents=False,
                   catalogs=(self.mapping,self.routes,self.history,self.catalog),**kwargs)

    def metric(self, model, key, tid='kdrs.c13'):
        return next(r for r in model['metrics'] if r['test_id']==tid and r['metric']==key)

    def coverage(self, model, ident):
        return next(r for r in model['coverage'] if r['id']==ident)

    def test_mapping_counts_levels_and_historical_catalog(self):
        self.assertEqual(len(self.mapping['test_levels']),58)
        self.assertEqual(len(self.routes),42)
        self.assertEqual(set(a46.LEVEL_CODES),{'arkiv','arkivdel','klassifikasjonssystem','klasse','mappe','registrering','dokumentbeskrivelse','dokumentobjekt','dokumentfil'})
        # Full repo check against existing historical and test catalogs. The
        # isolated delta may not include those unchanged baseline files.
        if a46.HISTORICAL.is_file() and a46.CATALOG.is_file():
            _, routes, history, tests = a46.load_catalogs()
            self.assertEqual(set(routes), {k for k,v in history.items() if v.get('legacy')})
            self.assertEqual(set(self.mapping['test_levels']), set(tests)-{'kdrs.u01','kdrs.u02'})
            for row in routes.values():
                for scope in ('whole','part'):
                    for group in row[scope]:
                        for ref in group:
                            self.assertIn(ref.split(':',1)[0],tests)

    def test_exact_cross_run_work_and_audit(self):
        self.put('noark5_tests/xpath/JOB-001__zz-new/master-results.json', {'wrong':True})
        m=self.load()
        self.assertEqual(m['master'],self.master_rel)
        self.assertTrue(m['canonical_audited'])
        self.assertFalse(m['automatic_approval'])
        self.assertEqual(m['version'],'5.0')
        self.assertNotIn('kdrs.u01',{r['test_id'] for r in m['metrics']})

    def test_zero_empty_null_missing_distinct(self):
        m=self.load()
        self.assertEqual(self.metric(m,'zero')['preview'],0)
        self.assertEqual(self.metric(m,'zero')['status'],'available')
        self.assertEqual(self.metric(m,'empty_map')['preview'],{})
        self.assertEqual(self.metric(m,'empty_map')['value'],'Tomt objekt')
        self.assertEqual(self.metric(m,'null_value')['status'],'unavailable')
        self.assertEqual(self.metric(m,'missing')['status'],'unavailable')
        self.assertEqual(self.metric(m,'registration_without_document_description','kdrs.c19')['technical'],'source_missing')

    def test_scope_is_native_id_not_title(self):
        one,two=self.load('p1'),self.load('p2')
        self.assertEqual(self.metric(one,'status_counts')['preview'],{'Avsluttet':5})
        self.assertEqual(self.metric(two,'status_counts')['preview'],{'Under behandling':2})
        self.assertEqual(self.metric(one,'folder_count')['preview'],5)
        self.assertEqual(self.metric(two,'folder_count')['preview'],2)
        self.assertEqual(self.coverage(one,'archive_identity')['status'],'outside_scope')
        self.assertEqual(self.coverage(one,'folder_status')['status'],'available')
        self.assertEqual(self.coverage(one,'folder_counts_types_levels')['status'],'missing')
        self.assertFalse(any(r['test_id']=='kdrs.c01' and r['status']=='available' for r in one['metrics']))
        self.assertEqual(one['reconciliation'][0]['preview']['total'],7)

    def test_unknown_and_duplicate_archive_part(self):
        with self.assertRaises(a46.AnalysisError): self.load('unknown')
        self.report['archive_parts'].append({'archive_part':{'system_id':'p1'}})
        self.put(self.report_rel,self.report)
        with self.assertRaises(a46.AnalysisError): self.load('p1')

    def test_duplicate_scope_in_result_not_total_fallback(self):
        self.values['_archive_parts'].append(self.values['_archive_parts'][0])
        self.publish()
        m=self.load('p1')
        self.assertEqual(self.metric(m,'status_counts')['status'],'unavailable')
        self.assertIn('flertydig',self.metric(m,'status_counts')['reason'])

    def test_tampered_individual_hash_is_visible(self):
        self.put(self.run+'/results/kdrs_c13.json',{'test_id':'kdrs.c13','status':'ok','values':{'folder_count':99}})
        m=self.load()
        row=self.metric(m,'folder_count')
        self.assertEqual(row['status'],'evidence_error')
        self.assertIn('SHA-256',row['reason'])
        self.assertIsNone(row['preview'])
        self.assertEqual(self.coverage(m,'folder_status')['status'],'missing')

    def test_tampered_master_and_audit_refused(self):
        self.put(self.master_rel,{'format_version':1,'tests':[]})
        with self.assertRaisesRegex(a46.AnalysisError,'SHA-256'): self.load()
        self.publish()
        self.put(self.audit_rel,{'model_id':'dwm.noark5.evidence-audit.a7.v1','job_uid':self.uid,'job_id':self.job_id,'canonical_sha256':'x'})
        with self.assertRaisesRegex(a46.AnalysisError,'A230'): self.load()

    def test_mismatching_job_or_manifest_refused(self):
        self.snapshot.job_uid='other'
        with self.assertRaises(a46.AnalysisError): self.load()
        self.snapshot.job_uid=self.uid
        p=self.run+'/artifact_manifest.json'
        obj=json.loads((self.work/p).read_text(encoding='utf-8')); obj['job_uid']='other'; self.put(p,obj)
        with self.assertRaises(a46.AnalysisError): self.load()

    def test_report_work_short_and_long_aliases(self):
        # Exercise the Windows 8.3/long-path mismatch deterministically on all
        # platforms. Only the Work prefix is resolved by the filesystem;
        # the report suffix must still be checked by work_file().
        alias = self.work.parent / 'WORK-ALIAS'
        canonical_work = self.work.resolve(strict=True)
        original_resolve = type(self.work).resolve

        def resolve(path, *args, **kwargs):
            if path == alias:
                return canonical_work
            return original_resolve(path, *args, **kwargs)

        self.snapshot.work = canonical_work
        self.snapshot.report_path = alias / self.report_rel
        with patch.object(type(self.work), 'resolve', new=resolve):
            result = self.load()
        self.assertEqual(result['report'], self.report_rel)
        self.assertEqual(result['master'], self.master_rel)
        self.assertEqual(self.metric(result, 'folder_count')['preview'], 7)

    def test_report_same_suffix_outside_work_refused(self):
        outside = self.work.parent / 'OtherWork' / self.report_rel
        outside.parent.mkdir(parents=True)
        outside.write_bytes((self.work / self.report_rel).read_bytes())
        self.snapshot.report_path = outside
        with self.assertRaisesRegex(a46.AnalysisError, 'utenfor Work'):
            self.load()

    def test_report_link_component_still_refused(self):
        # Simulate a Windows junction / symlink inside the canonical Work
        # without requiring Developer Mode or administrator rights.
        guarded = self.work.resolve(strict=True) / 'noark5_reports'
        original_linked = a46._linked
        with patch.object(a46, '_linked', side_effect=lambda p:
                          p == guarded or original_linked(p)):
            with self.assertRaisesRegex(a46.AnalysisError, 'Lenke i Work-evidens'):
                self.load()

    def test_report_work_alias_link_refused(self):
        # A directory alias provided by an actual symlink/junction is not
        # accepted in place of the selected Work root.
        alias = self.work.parent / 'LinkedWork'
        canonical_work = self.work.resolve(strict=True)
        original_resolve = type(self.work).resolve
        original_linked = a46._linked

        def resolve(path, *args, **kwargs):
            if path == alias:
                return canonical_work
            return original_resolve(path, *args, **kwargs)

        self.snapshot.work = canonical_work
        self.snapshot.report_path = alias / self.report_rel
        with patch.object(type(self.work), 'resolve', new=resolve), \
                patch.object(a46, '_linked', side_effect=lambda p:
                             p == alias or original_linked(p)):
            with self.assertRaisesRegex(a46.AnalysisError, 'utenfor Work'):
                self.load()

    def test_missing_run_reference_not_guessed(self):
        self.report['evidence']={}
        self.put(self.report_rel,self.report)
        with self.assertRaisesRegex(a46.AnalysisError,'A130'): self.load()

    def test_no_source_access_or_writes(self):
        before={p.relative_to(self.work):digest(p) for p in self.work.rglob('*') if p.is_file()}
        self.load()
        after={p.relative_to(self.work):digest(p) for p in self.work.rglob('*') if p.is_file()}
        self.assertEqual(before,after)

    def test_cancellation_and_bounded_preview(self):
        with self.assertRaises(a46.AnalysisCancelled): self.load(cancelled=lambda:True)
        short, preview, truncated=a46._preview(list(range(5000)))
        self.assertTrue(truncated)
        self.assertLess(len(preview),5000)
        self.assertIn('5 000',short)

    def test_path_escape_and_duplicate_json(self):
        with self.assertRaises(a46.AnalysisError): a46.work_file(self.work,'../outside.json')
        p=self.work/'duplicate.json'; p.write_text('{"a":1,"a":2}',encoding='utf-8')
        with self.assertRaises(a46.AnalysisError): a46._read(p)

    def test_changed_anchor_during_load_refused(self):
        def progress(pos,total,tid):
            if pos==1: self.put('job.json',dict(self.job,extra='changed'))
        with self.assertRaisesRegex(a46.AnalysisError,'endret under innlasting'): self.load(progress=progress)

    def test_oversized_result_not_zero(self):
        with patch.object(a46,'MAX_RESULT_BYTES',10):
            m=self.load()
        self.assertEqual(self.metric(m,'folder_count')['status'],'evidence_error')
        self.assertIn('for stor',self.metric(m,'folder_count')['reason'])
        row=self.metric(m,'folder_count')
        self.assertTrue(row['source'].endswith('/results/kdrs_c13.json'))
        self.assertRegex(row['sha256'],r'^[a-f0-9]{64}$')
        from app.detail_viewer_v027_a48 import prepare,work_ref
        viewer=prepare(work_ref(self.snapshot.work,row['source'],row['sha256']))
        self.addCleanup(viewer.close)
        self.assertGreater(viewer.nodes,0)

    def test_startup_wiring_preserves_a45(self):
        source=(a46.ROOT/'gui_qt/__main__.py').read_text(encoding='utf-8')
        self.assertIn('install_workshop_v37(window)',source)
        self.assertIn('install_individual_analysis_v46(window)',source)
        self.assertIn('install_navigation_v45(window)',source)
        self.assertLess(source.index('install_workshop_v37(window)'),source.index('install_individual_analysis_v46(window)'))


if __name__=='__main__':
    unittest.main()
