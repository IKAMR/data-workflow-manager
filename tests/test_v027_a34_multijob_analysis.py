"""Independent Work identity, complete document inventories and comparison tables."""
from __future__ import annotations

import ast
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app import multijob_analysis_v027_a34 as a34

ROOT = Path(__file__).resolve().parents[1]


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


class MultiJobTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.a = self.job(1, version='5.0', deviations=15)
        self.b = self.job(2, version='4.0', deviations=0)
        self.c = self.job(3, version='5.0', deviations=3)
        self.write_run(self.a, 'run-a', [('DOKUMENT/a.pdf','fmt/14'), ('DOKUMENT/b.pdf','fmt/14'),
                                  ('DOKUMENT/x.bin','unknown'), ('DOKUMENT/err.bin','error'),
                                  ('DOKUMENT/multi.bin','multi')])
        self.write_run(self.b, 'run-b', [('DOKUMENTER/a.doc','x-fmt/263')], scope='DOKUMENTER')
        self.write_run(self.c, 'run-c', [('DOKUMENT/c.pdf','fmt/14')], scope='Hele uttrekksmappen')

    def job(self, n, *, version='5.0', deviations=0):
        work = self.root / f'Work-{n}'
        source = self.root / f'Offline-Source-{n}'  # intentionally not connected
        request = a34.JobRequest(f'JOB-{n:03d}', f'uid-{n}', f'Uttrekk {n}', str(work))
        dump(work/'job.json', {'file_type':'dwm-work-job','job_uid':request.job_uid,
            'job':{'job_id':request.job_id,'source_extraction':str(source)}})
        report = self.report_path(request)
        dump(report, {'report_type':'noark5_depot_validation','run_id':f'depot-{n}',
             'summary':{'archive_count':1,'archive_part_count':1,'folder_count':n*10,
                        'document_object_count':n*4,'registration_count':n*5,
                        'document_description_count':n*3,'journalpost_count':n*2},
             'archive_parts':[{'archive_part':{'system_id':'same-native-id','title':'Same title'},
                               'folder_count':n*10,'status':'Avsluttet'}],
             'technical_validation':{'status':'technical_with_deviations'},
             'delivery_validation':{'version':version,'complete':True,'status':'completed_with_findings',
                                    'rules':[{'metadata_id':'M053','observed_count':20,
                                              'delivery_deviations':deviations,'status':'review'}]},
             'period_reconciliation':{'declared_period':{'start_year':2000,'end_year':2005},
                                      'observed_series':{'folder_created':{'span':{'first_year':2001,'last_year':2004}}}}})
        dump(report.with_name('artifact_manifest.json'), {'job_uid':request.job_uid,'job_id':request.job_id,
                                                        'operation_id':'build_noark5_depot_report'})
        return request

    def report_path(self, req):
        return Path(req.work)/'noark5_reports'/'depot_validation'/(req.job_id+'__run')/'depot_validation_report.json'

    def write_run(self, request, run_id, rows, *, scope='DOKUMENT', time='2026-12-02T12:00:00+00:00', folder_name=None):
        root = Path(request.work)
        source = Path(json.loads((root/'job.json').read_text('utf-8'))['job']['source_extraction'])
        folder = root/'external_evidence'/'siegfried'/(folder_name or run_id)
        folder.mkdir(parents=True, exist_ok=True)
        raw, inventory = [], []
        for relative, puid in rows:
            matches = [] if puid in ('unknown','error') else [{'id':'fmt/14'},{'id':'fmt/18'}] if puid=='multi' else [{'id':puid,'format':'Format '+puid}]
            raw.append({'filename':str(source/relative),'matches':matches,'errors':'error' if puid=='error' else ''})
            inventory.append({'path':relative,'size':100,'mtime_ns':1})
        for name, values in [('siegfried_files.jsonl',raw),('file_inventory.jsonl',inventory)]:
            (folder/name).write_bytes(b''.join((json.dumps(row)+'\n').encode() for row in values))
        manifest = {'file_type':'dwm-siegfried-run','run_id':run_id,'job_id':request.job_id,
                    'job_uid':request.job_uid,'source_root':str(source),'source_scope':scope,
                    'raw_file':'siegfried_files.jsonl','files_total':len(rows),'created_at':time,
                    'raw_sha256':sha(folder/'siegfried_files.jsonl'), 'inventory_sha256':sha(folder/'file_inventory.jsonl'),
                    'program_version':'sf fixture','signature':'sig fixture'}
        dump(folder/'manifest.json',manifest)
        return folder

    def compare(self,*requests,**kwargs):
        kwargs.setdefault('include_professional',False)
        return a34.compare_jobs(requests or (self.a,self.b,self.c),**kwargs)

    def all_hashes(self):
        return {p.relative_to(self.root).as_posix():sha(p) for p in self.root.rglob('*') if p.is_file()}

    def test_multiple_jobs_and_missing_scope_without_writes(self):
        before = self.all_hashes()
        model = self.compare()
        self.assertEqual(self.all_hashes(),before)
        a,b,c=model['jobs']
        self.assertEqual([j['state'] for j in model['jobs']],['complete','complete','partial'])
        self.assertEqual(a['report']['counts']['folder_count'],10)
        self.assertEqual(b['report']['counts']['folder_count'],20)
        self.assertEqual(a['formats']['files_total'],5)
        self.assertEqual(a['formats']['groups'],{'fmt/14':2,'__unidentified__':1,'__error__':1,'__ambiguous__':1})
        self.assertEqual(b['formats']['groups'],{'x-fmt/263':1})
        self.assertIsNone(c['formats'])
        self.assertIn('omfang',c['issues']['formats'])
        self.assertFalse(model['automatic_approval'])

    def test_puid_zero_only_for_complete_document_inventory(self):
        rows={r[0]:r[2:] for r in a34.puid_matrix(self.compare())}
        self.assertEqual(rows['fmt/14'],(2,0,None))
        self.assertEqual(rows['x-fmt/263'],(0,1,None))
        self.assertEqual(rows['__ambiguous__'],(1,0,None))

    def test_noark_versions_remain_separate_and_zero_is_not_missing(self):
        rows={(r[0],r[1]):r[2:] for r in a34.metadata_matrix(self.compare())}
        self.assertEqual(rows[('5.0','M053')],(15,None,3))
        self.assertEqual(rows[('4.0','M053')],(None,0,None))

    def test_same_native_id_and_title_do_not_merge_parts(self):
        table=a34.comparison_tables(self.compare())['parts']
        self.assertEqual(len(table[1]),3)
        self.assertEqual([r[4] for r in table[1]],['same-native-id']*3)
        self.assertEqual([r[7] for r in table[1]],[10,20,30])

    def test_every_table_has_consistent_columns_even_partial_results(self):
        tables=a34.comparison_tables(self.compare())
        self.assertEqual(set(tables),{'summary','parts','professional','periods','metadata','rules','formats','sources'})
        for name,(headers,rows) in tables.items():
            self.assertTrue(all(len(row)==len(headers) for row in rows),name)
        self.assertEqual(tables['periods'][1][0][2:5],('2000–2005','2001–2004','2001–2004'))

    def test_incomplete_metadata_is_unknown_not_zero(self):
        path=self.report_path(self.a); model=json.loads(path.read_text('utf-8'))
        model['delivery_validation']['complete']=False; dump(path,model)
        rows={(r[0],r[1]):r[2:] for r in a34.metadata_matrix(self.compare())}
        self.assertEqual(rows[('5.0','M053')],(None,None,3))

    def test_duplicate_part_id_has_unknown_part_counts(self):
        path=self.report_path(self.a); model=json.loads(path.read_text('utf-8'))
        model['archive_parts']*=2; dump(path,model)
        result=self.compare()['jobs'][0]['report']['parts']
        self.assertEqual(len(result),2)
        self.assertTrue(all(not p['identity_verified'] and p['counts']['folder_count'] is None for p in result))

    def test_duplicate_job_uid_or_work_is_not_counted_twice(self):
        model=self.compare(self.a,replace(self.a,job_id='JOB-999'),self.b)
        self.assertEqual([r['state'] for r in model['jobs']],['unavailable','unavailable','complete'])
        model=self.compare(self.a,replace(self.b,work=self.a.work))
        self.assertEqual([r['state'] for r in model['jobs']],['unavailable','unavailable'])

    def test_wrong_uid_or_disconnected_work_only_blocks_that_job(self):
        for altered in (replace(self.a,job_uid='foreign'),replace(self.a,work=str(self.root/'missing'))):
            model=self.compare(altered,self.b)
            self.assertEqual(model['jobs'][0]['state'],'unavailable')
            self.assertEqual(model['jobs'][1]['state'],'complete')

    def test_original_report_binding_not_guessed(self):
        path=self.report_path(self.a); manifest=path.with_name('artifact_manifest.json')
        dump(manifest,{'job_uid':'foreign','job_id':self.a.job_id})
        row=self.compare()['jobs'][0]
        self.assertIsNone(row['report'])
        self.assertIsNotNone(row['formats'])
        self.assertIn('identitet',row['issues']['report'])

    def test_explicit_report_outside_job_work_is_rejected(self):
        row=self.compare(replace(self.a,report_relative=str(self.report_path(self.b))),self.b)['jobs'][0]
        self.assertIsNone(row['report'])
        self.assertIsNotNone(row['formats'])

    def test_more_than_one_original_report_requires_choice(self):
        src=self.report_path(self.a); other=src.parent.with_name(self.a.job_id+'__another')/src.name
        dump(other,json.loads(src.read_text('utf-8')))
        dump(other.with_name('artifact_manifest.json'),json.loads(src.with_name('artifact_manifest.json').read_text('utf-8')))
        self.assertIsNone(self.compare()['jobs'][0]['report'])
        chosen=replace(self.a,report_relative=other.relative_to(Path(self.a.work)).as_posix())
        self.assertEqual(self.compare(chosen,self.b)['jobs'][0]['report']['relative'],chosen.report_relative)

    def test_partial_checkpoint_excluded_and_equal_time_run_id_stable(self):
        self.write_run(self.a,'run-z',[('DOKUMENT/z.pdf','fmt/18')])
        self.write_run(self.a,'run-zz',[('DOKUMENT/partial.pdf','fmt/99')], folder_name='.partial-run-zz')
        result=self.compare()['jobs'][0]['formats']
        self.assertEqual(result['run_id'],'run-z')
        self.assertEqual(result['groups'],{'fmt/18':1})

    def test_newer_broad_scope_does_not_fall_back_to_old_scoped_run(self):
        self.write_run(self.a,'later',[('DOKUMENT/a.pdf','fmt/14')], scope='Hele uttrekksmappen',time='2026-12-02T13:00:00Z')
        self.assertIsNone(self.compare()['jobs'][0]['formats'])

    def test_modified_raw_or_inventory_is_not_displayed(self):
        root=Path(self.a.work)/'external_evidence'/'siegfried'/'run-a'
        for filename in ('siegfried_files.jsonl','file_inventory.jsonl'):
            p=root/filename; original=p.read_bytes(); p.write_bytes(original+b'\n')
            row=self.compare()['jobs'][0]; self.assertIsNone(row['formats']); self.assertIsNotNone(row['report'])
            p.write_bytes(original)

    def test_outside_document_path_and_duplicate_inventory_are_rejected(self):
        for rows in ([('arkivstruktur.xml','fmt/101')], [('DOKUMENT/a','fmt/14'),('DOKUMENT/a','fmt/14')]):
            self.write_run(self.a,'run-z',rows)
            self.assertIsNone(self.compare()['jobs'][0]['formats'])

    def test_filename_mismatch_rejected_even_with_updated_manifest_hash(self):
        root=self.write_run(self.a,'run-z',[('DOKUMENT/a.pdf','fmt/14')])
        raw=root/'siegfried_files.jsonl'; item=json.loads(raw.read_text('utf-8')); item['filename'] += '.wrong'
        dump(raw,item); manifest=root/'manifest.json'; doc=json.loads(manifest.read_text('utf-8'))
        doc['raw_sha256']=sha(raw); dump(manifest,doc)
        self.assertIsNone(self.compare()['jobs'][0]['formats'])

    def test_manifest_source_identity_mismatch_rejected(self):
        folder=self.write_run(self.a,'run-z',[('DOKUMENT/a','fmt/14')]); path=folder/'manifest.json'
        doc=json.loads(path.read_text('utf-8')); doc['source_root']=str(self.root/'wrong'); dump(path,doc)
        self.assertIsNone(self.compare()['jobs'][0]['formats'])

    def test_empty_verified_inventory_is_not_unavailable(self):
        self.write_run(self.a,'run-z',[])
        model=self.compare(); a=model['jobs'][0]
        self.assertEqual(a['formats']['files_total'],0)
        self.assertEqual(a['formats']['groups'],{})
        self.assertEqual(next(row for row in a34.puid_matrix(model) if row[0]=='x-fmt/263')[2:],(0,1,None))

    def test_professional_failure_does_not_destroy_verified_report(self):
        with patch.object(a34,'_professional',side_effect=ValueError('KS not available')):
            result=self.compare(include_professional=True)
        self.assertIsNone(result['jobs'][0]['professional'])
        self.assertIsNotNone(result['jobs'][0]['report'])
        self.assertIn('KS not available',result['jobs'][0]['issues']['professional'])

    def test_professional_status_is_not_resummed_and_text_not_retained(self):
        def status(root,request,relative,digest,**kwargs):
            return dict(job_uid=request.job_uid,depot_report_relative=relative,depot_sha256=digest,
                scopes=[{'scope_id':'extract','title':'Hele uttrekket','identity_verified':True,
                         'finding_count':17,'direct_reviewed_count':3,'collection_linked_count':15,
                         'direct_and_collection_count':2,'without_known_link_count':1,'clarification_count':1},
                        {'scope_id':'part:same-native-id','title':'Same title','identity_verified':True,
                         'finding_count':8,'native_id':'same-native-id'}],
                records=[{'family':'Periodevurdering','direct_scope':'extract','evidence':{'selected_years':[2001,2004]},
                          'text':'PRIVATE TEXT'}])
        with patch.object(a34,'_professional',side_effect=status):
            result=self.compare(include_professional=True)
        row=result['jobs'][0]; self.assertEqual(a34.whole(row)['without_known_link_count'],1)
        self.assertNotIn('PRIVATE TEXT',json.dumps(result))
        self.assertEqual(row['professional']['period_years']['extract'],[2001,2004])
        headers,rows=a34.comparison_tables(result)['professional']
        self.assertEqual(len(rows),6)
        self.assertTrue(all(len(row)==len(headers) for row in rows))

    def test_changed_report_during_other_stage_invalidates_report(self):
        original=a34._formats
        def mutate(root,request,definition,**kwargs):
            result=original(root,request,definition,**kwargs)
            if request==self.a:
                path=self.report_path(request); data=json.loads(path.read_text('utf-8'));data['run_id']='changed';dump(path,data)
            return result
        with patch.object(a34,'_formats',side_effect=mutate):
            row=self.compare()['jobs'][0]
        self.assertIsNone(row['report']); self.assertIsNotNone(row['formats'])

    def test_changed_job_identity_invalidates_all_sections(self):
        original=a34._formats
        def mutate(root,request,definition,**kwargs):
            result=original(root,request,definition,**kwargs)
            if request==self.a:
                doc=dict(definition); doc['job_uid']='changed'; dump(root/'job.json',doc)
            return result
        with patch.object(a34,'_formats',side_effect=mutate):
            row=self.compare()['jobs'][0]
        self.assertEqual(row['state'],'unavailable')
        self.assertIsNone(row['formats']);self.assertIsNone(row['report'])

    def test_cancel_is_not_published_as_partial_comparison(self):
        state={'cancel':False}
        def progress(n,total,jid,stage,count):
            if stage=='Lagret Siegfried-inventar':state['cancel']=True
        with self.assertRaises(a34.ComparisonCancelled):
            self.compare(cancelled=lambda:state['cancel'],progress=progress)

    def test_selection_limit_and_optional_sections(self):
        with self.assertRaises(a34.ComparisonError):self.compare(self.a)
        with self.assertRaises(a34.ComparisonError):self.compare(*([self.a]*51))
        result=self.compare(self.a,self.b,include_formats=False)
        self.assertEqual([j['state'] for j in result['jobs']],['complete','complete'])
        self.assertFalse(list(a34.puid_matrix(result)))

    def test_windows_tokens_work_without_source_access(self):
        self.assertEqual(a34._path_token(r'D:\Source\dokument\a.pdf',True),a34._path_token('d:/source/DOKUMENT/a.pdf',True))
        self.assertFalse(a34._path_token('relative/file',True))


class WiringTests(unittest.TestCase):
    def test_startup_preserves_a33_and_uses_guarded_installer(self):
        main=(ROOT/'gui_qt/__main__.py').read_text('utf-8')
        ast.parse(main)
        self.assertLess(main.index('install_analysis_workspace_v33(window)'),main.index('install_analysis_workspace_v34(window)'))
        self.assertIn('if getattr(window, "_analysis_v027_a33_installed", False):',main)
        gui=(ROOT/'gui_qt/multijob_analysis_v027_a34.py').read_text('utf-8')
        ast.parse(gui)
        self.assertIn('AnalysisWorkspaceDialogV34(base)',gui)
        self.assertIn('window.api.workspace()',gui)
        self.assertIn('comparison_tables(model)',gui)
        self.assertIn('worker.requestInterruption()',gui)

    def test_distribution_agrees_and_changelog_present(self):
        import tomllib
        from version import VERSION
        self.assertEqual(tomllib.loads((ROOT/'pyproject.toml').read_text('utf-8'))['project']['version'],VERSION.replace('-a','a'))
        self.assertIn('## v0.2.7-a34',(ROOT/'CHANGELOG.md').read_text('utf-8'))


if __name__=='__main__':
    unittest.main()
