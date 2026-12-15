"""Synthetic canonical-v1 history, source provenance and real lxml QA."""
import importlib.util
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4

from app import control_coverage_v030_a21 as c
from app import control_source_audit_v030_a21 as audit


class Fixture:
    def __init__(self,base):
        self.root=Path(base); self.work=self.root/'work';self.work.mkdir()
        self.uid=str(uuid4())
        self.write('job.json',{'file_type':'dwm-work-job','format_version':1,'job_uid':self.uid,'job':{'job_id':'JOB-TEST'}})
        self.sources=[];self.observations=[]
        doc=json.loads((c.CONFIG/'tests/xpath_catalog_2026_05_26.json').read_text())
        self.catalog=doc['catalog_id']; self.defs={d['test_id']:d for d in doc['tests']}
    def write(self,path,obj):
        p=self.work/path;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8')
        return p
    def ref(self,path):
        return {'work_relative_path':path,'sha256':sha256((self.work/path).read_bytes()).hexdigest()}
    def run(self,name,statuses):
        base='noark5_tests/xpath/'+name
        master=base+'/master-results.json'
        entries=[]
        for tid,state,value in statuses:
            rel='results/'+tid+'.json'
            path=base+'/'+rel
            d=self.defs.get(tid,{'test_id':tid,'name':tid})
            self.write(path,{'test_id':tid,'definition':d,'source_xml':'arkivstruktur.xml','status':state,'values':value})
            entries.append({'test_id':tid,'name':d['name'],'status':state,'availability':'available' if state=='ok' else 'unavailable',
                            'role':'master' if state=='ok' else 'master_test_unavailable','result_file':rel})
            self.observations.append({'observation_id':str(uuid4()),'source_kind':'dwm_master','test_id':tid,'run_reference':master,'evidence':[self.ref(path)]})
        self.write(master,{'format_version':1,'source':{'execution_profile':'normal','catalog_id':self.catalog},'tests':entries})
        self.sources.append({'source_kind':'dwm_master','reference':self.ref(master)})
        return master
    def canonical(self):
        self.write(c.BASE,{'model_id':'noark5.canonical-results.v1','schema_version':'1.0','extraction':{'stable_id':self.uid},
                           'sources':self.sources,'observations':self.observations})
    def build(self,version=None):
        return c.build_projection(self.work,version)


class ControlCoverageTests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.f=Fixture(self.temp.name)
    def row(self,projection,run,tid):
        return next(r for r in projection['observations'] if r['run']==run and r['test_id']==tid)
    def test_empty_work_reference_is_unknown(self):
        p=self.f.build()
        self.assertIsNone(p['canonical_sha256'])
        self.assertEqual(len([r for r in p['observations'] if r['engine']=='arkade5']),54)
        self.assertTrue(all(r['execution']=='unknown' for r in p['observations']))
        self.assertTrue(all(not r['aggregatable'] for r in p['observations']))
        self.assertFalse(p['dimensions']['comparison_order'])
    def test_independent_runs_and_actual_zero(self):
        first=self.f.run('A',[('kdrs.c01','ok',{'archive_count':0}),('kdrs.c02','error',None)])
        second=self.f.run('B',[('kdrs.c01','ok',{'archive_count':4}),('kdrs.c02','source_missing',None)])
        self.f.canonical()
        before={p:p.read_bytes() for p in self.f.work.rglob('*') if p.is_file()}
        p=self.f.build('5.0')
        a=self.row(p,first,'kdrs.c01');b=self.row(p,second,'kdrs.c01')
        self.assertEqual(a['actual']['archive_count'],0);self.assertEqual(b['actual']['archive_count'],4)
        self.assertNotEqual(a['id'],b['id'])
        self.assertEqual(a['execution'],'performed');self.assertEqual(a['metadata_ids'],['M050'])
        self.assertEqual(a['outcome'],'measurement');self.assertIsNone(a['assessment'])
        self.assertEqual(self.row(p,first,'kdrs.c02')['execution'],'failed')
        self.assertEqual(self.row(p,second,'kdrs.c02')['execution'],'not_performed')
        expected=[r for r in p['observations'] if r['run']==first]
        self.assertEqual(c.summarize(expected)['performed_catalog_entries'],1)
        self.assertGreater(c.summarize(expected)['catalog_denominator'],2)
        self.assertTrue(any(r['execution']=='unknown' for r in expected))
        self.assertEqual(p['dimensions']['comparison_order'],['5.0','4.0','3.1'])
        self.assertEqual(before,{p:p.read_bytes() for p in self.f.work.rglob('*') if p.is_file()})
    def test_individual_hash_mismatch_and_changed_master(self):
        run=self.f.run('A',[('kdrs.c01','ok',{'archive_count':1})]);self.f.canonical()
        individual=self.f.work/self.f.observations[0]['evidence'][0]['work_relative_path']
        individual.write_bytes(individual.read_bytes()+b' ')
        row=self.row(self.f.build(),run,'kdrs.c01')
        self.assertEqual(row['execution'],'unknown');self.assertIsNone(row['actual']);self.assertIsNone(row['evidence'])
        master=self.f.work/run;master.write_bytes(master.read_bytes()+b' ')
        p=self.f.build();self.assertTrue(p['issues']);self.assertFalse(any(r['execution']=='performed' for r in p['observations']))
    def test_wrong_uid_and_unsafe_reference(self):
        run=self.f.run('A',[('kdrs.c01','ok',{'archive_count':1})]);self.f.canonical()
        self.f.write(c.BASE,{'schema_version':'1.0','model_id':'noark5.canonical-results.v1','extraction':{'stable_id':str(uuid4())},'sources':[],'observations':[]})
        with self.assertRaises(ValueError):self.f.build()
        self.f.observations[0]['evidence'][0]['work_relative_path']='../outside.json';self.f.canonical()
        self.assertIsNone(self.row(self.f.build(),run,'kdrs.c01')['evidence'])
    def test_arkade_raw_records_and_no_reported_pass(self):
        self.f.canonical()
        rel='external_evidence/arkade/normalized/arkade5_results.json'
        self.f.write(rel,{'format_version':2,'source_system':'Arkade 5','evidence_type':'external_validation_report',
                          'tests':[{'test_id':'N5.01','source_status':'error','number_of_errors':1,'results':[{'result_type':'Error','message':'syntetisk'}]}]})
        self.f.write(c.EXTERNAL,{'model_id':'noark5.external-analysis.v1','extraction_stable_id':self.f.uid,
                                 'canonical_reference':self.f.ref(c.BASE),'sources':[{'evidence':self.f.ref(rel),'analysis':{'source_format':'arkade_normalized_v2'}}]})
        p=self.f.build();row=self.row(p,rel,'N5.01')
        self.assertEqual(row['source_status'],'error');self.assertEqual(row['actual']['number_of_errors'],1)
        self.assertEqual(row['execution'],'unknown');self.assertEqual(row['outcome'],'reported_results')
        self.assertEqual(len([r for r in p['observations'] if r['run']==rel]),54)
        self.assertIsNone(row['assessment'])
        self.f.write(rel,{'changed':True})
        p=self.f.build();self.assertTrue(p['issues']);self.assertFalse(any(r['outcome']=='reported_results' for r in p['observations']))
    def test_streamed_arkade_counts_and_hash(self):
        # Exercise the event consumer even on a core-only host. The real
        # parser integration is tested separately when ijson is installed.
        from unittest.mock import patch
        from types import SimpleNamespace
        rel='external_evidence/arkade/normalized/arkade5_results.json'
        payload={'format_version':2,'source_system':'Arkade 5','evidence_type':'external_validation_report',
                 'tests':[{'test_id':'N5.01','source_status':'error','number_of_errors':2,
                    'results':[{'result_type':'Error'},{'result_type':'Error'},{'result_type':'Success'}]}]}
        path=self.f.write(rel,payload)
        def events(v,prefix=''):
            if isinstance(v,dict):
                yield prefix,'start_map',None
                for k,child in v.items():
                    yield prefix,'map_key',k
                    yield from events(child,(prefix+'.' if prefix else '')+k)
                yield prefix,'end_map',None
            elif isinstance(v,list):
                yield prefix,'start_array',None
                for child in v:yield from events(child,prefix+'.item')
                yield prefix,'end_array',None
            else:yield prefix,'null' if v is None else 'string' if isinstance(v,str) else 'number',v
        def parse(reader):
            return events(json.loads(reader.read()))
        fake=SimpleNamespace(parse=parse,JSONError=ValueError)
        ref=self.f.ref(rel)
        with patch.dict('sys.modules',{'ijson':fake}):
            rows=c._stream_arkade_tests(path,ref['sha256'],None)
            self.assertEqual(rows['N5.01']['result_counts'],{'Error':2,'Success':1})
            with self.assertRaises(ValueError):c._stream_arkade_tests(path,'0'*64,None)
            payload['tests'].append(payload['tests'][0]);self.f.write(rel,payload)
            with self.assertRaises(ValueError):c._stream_arkade_tests(path,self.f.ref(rel)['sha256'],None)
        self.f.canonical()
        payload['tests'].pop();self.f.write(rel,payload)
        self.f.write(c.EXTERNAL,{'model_id':'noark5.external-analysis.v1','extraction_stable_id':self.f.uid,
            'canonical_reference':self.f.ref(c.BASE),'sources':[{'evidence':self.f.ref(rel),'analysis':{'source_format':'arkade_normalized_v2'}}]})
        # Match build_projection's canonical Work root, including Windows 8.3 aliases.
        root = self.f.work.resolve()
        # Drive only the file-size branch, leaving ordinary metadata bounds intact.
        with patch.dict('sys.modules',{'ijson':fake}),patch.object(c,'_stream_arkade_tests',wraps=c._stream_arkade_tests) as streamed:
            with patch.object(c,'MAX_INPUT',path.stat().st_size-1):
                rows,_=c._external_rows(root,self.f.uid,self.f.ref(c.BASE)['sha256'],{},None)
            self.assertTrue(streamed.called)
            self.assertTrue(rows[0]['actual_truncated'])
            self.assertEqual(rows[0]['actual']['result_counts'],{'Error':2,'Success':1})
            self.assertIsNone(rows[0]['actual']['results'])

    @unittest.skipUnless(importlib.util.find_spec('ijson'),'ijson ikke installert')
    def test_real_streamed_arkade_parser(self):
        rel='external_evidence/arkade/normalized/arkade5_results.json'
        path=self.f.write(rel,{'format_version':2,'source_system':'Arkade 5','evidence_type':'external_validation_report',
             'tests':[{'test_id':'N5.01','number_of_errors':12000,
                       'results':[{'result_type':'Error'}]*12000}]})
        rows=c._stream_arkade_tests(path,self.f.ref(rel)['sha256'],None)
        self.assertEqual(rows['N5.01']['result_counts'],{'Error':12000})
        with self.assertRaises(InterruptedError):
            c._stream_arkade_tests(path,self.f.ref(rel)['sha256'],lambda:True)

    def test_versioned_schema_and_field_facets(self):
        p=self.f.build('4.0')
        self.assertEqual([r['version'] for r in p['field_reference']['M300']],['4.0','3.1'])
        self.assertTrue(all(not r['normative_text_verified'] for r in p['field_reference']['M300']))
        five=self.f.build('5.0')['field_reference']['M300'][0]
        self.assertFalse(any(f['type']=='enumeration' for f in five['xsd']['facets']))
        self.assertIsNone(five['enum_only_in_registry'])
        self.assertEqual(len(c.source_inventory()['xsd']['files']),15)
        self.assertTrue(all(x['byte_equal_to_dwm_reference'] for x in c.source_inventory()['kdrs']['files']))
        try:import jsonschema
        except ImportError:return
        schema=json.loads((c.CONFIG/'control_observation_projection_v1.schema.json').read_text())
        jsonschema.Draft202012Validator.check_schema(schema);jsonschema.validate(p,schema)
    def test_schemas_unknown_variant_and_backward_order(self):
        folder=self.f.root/'schemas';folder.mkdir();(folder/'arkivstruktur.xsd').write_text('<synthetic/>')
        result=audit.inspect_schemas(folder,'3.1')
        self.assertEqual(len(result['files']),5);self.assertFalse(result['all_exact'])
        self.assertEqual(result['files'][0]['identity'],'unregistered_variant')
        self.assertEqual(c.version_order('3.1'),('3.1',))
        with self.assertRaises(ValueError):c.version_order('5.5')
    def test_real_lxml_and_optional_saxon(self):
        xml=self.f.root/'arkivstruktur.xml'
        xml.write_text('<a xmlns="urn:synthetic"><arkiv><arkivdel><mappe/><registrering><journalstatus>Utgår</journalstatus></registrering></arkivdel><arkivdel><mappe/><mappe/><registrering><journalstatus>Ekspedert</journalstatus></registrering></arkivdel></arkiv></a>',encoding='utf-8')
        report=audit.compare_engines(xml)
        self.assertEqual(report['source_sha256'],sha256(xml.read_bytes()).hexdigest())
        self.assertEqual([r['lxml'] for r in report['probes']],[1,2,[1,2],[1,0],[0,1]])
        if importlib.util.find_spec('saxonche'):
            self.assertTrue(all(r['comparison']=='match' for r in report['probes']),report)
        else:
            self.assertEqual(report['saxon_state'],'not_available')
            self.assertTrue(all(r['saxon'] is None for r in report['probes']))
        self.assertFalse(report['full_parity'])
        from noark5_workflow.analysis.xpath_test_engine import run_test
        actual=run_test(self.f.defs['kdrs.c01'],xml.parent)
        self.assertEqual(actual['status'],'ok')
        self.assertEqual(actual['values']['archive_count'],report['probes'][0]['lxml'])
        xml.write_text('<!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]><a>&x;</a>')
        with self.assertRaises(ValueError):audit.compare_engines(xml)

    def test_stored_comparisons_and_unknown_addml(self):
        checks={'dokumentmedium':{'metric_id':'media','value_set_id':'M300_dokumentmedium','versions':{
            '5.0':{'observed_value_count':1},'4.0':{'observed_value_count':1},'3.1':{'observed_value_count':1}}}}
        run=self.f.run('A',[('kdrs.c01','ok',{'_standard_values':checks,'media':{'synthetic':1}})])
        self.f.canonical()
        row=self.row(self.f.build('4.0'),run,'kdrs.c01')
        comparisons=row['stored_standard_value_comparisons'][0]
        self.assertEqual([v['version'] for v in comparisons['comparisons']],['4.0','3.1'])
        self.assertTrue(comparisons['observation_count_is_not_summed_across_versions'])
        xml=self.f.root/'arkivuttrekk.xml';xml.write_text('<addml xmlns="urn:synthetic"/>')
        report=audit.inspect_addml(xml)
        self.assertIsNone(report['schema_validation'])
        self.assertFalse(report['matching_examples'])
        self.assertEqual(len(c.source_inventory()['addml']['examples']),3)

    def test_exact_schema_control_with_synthetic_pinned_bundle(self):
        from unittest.mock import patch
        folder=self.f.root/'schemas';folder.mkdir()
        text=b'<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"><xs:element name="synthetic" type="xs:string"/></xs:schema>'
        files=[]
        for name in ('arkivstruktur.xsd','endringslogg.xsd','loependeJournal.xsd','offentligJournal.xsd','metadatakatalog.xsd'):
            (folder/name).write_bytes(text)
            files.append({'path':'noark5/v5.0/schemas/'+name,'sha256':sha256(text).hexdigest(),'archive_sha256':sha256(text).hexdigest()})
        xml=self.f.root/'synthetic.xml';xml.write_text('<synthetic>ok</synthetic>')
        with patch.object(audit,'source_inventory',return_value={'xsd':{'files':files}}):
            valid=audit.validate_xml(folder,'5.0','arkivstruktur.xsd',xml)
            self.assertTrue(valid['schema_valid']);self.assertIsNone(valid['normative_compliance'])
            xml.write_text('<different/>')
            bad=audit.validate_xml(folder,'5.0','arkivstruktur.xsd',xml)
            self.assertFalse(bad['schema_valid']);self.assertGreater(bad['error_count'],0)
            (folder/'metadatakatalog.xsd').write_bytes(text+b' ')
            with self.assertRaises(ValueError):audit.validate_xml(folder,'5.0','arkivstruktur.xsd',xml)

    def test_cancel_no_writes(self):
        with self.assertRaises(InterruptedError):c.build_projection(self.f.work,cancelled=lambda:True)

    @unittest.skipUnless(importlib.util.find_spec('PySide6'), 'PySide6 ikke installert')
    def test_gui_selection_after_table_sort(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication
        from gui_qt.control_coverage_v030_a21 import ControlCoverageDialog
        app=QApplication.instance() or QApplication([])
        self.f.run('A',[('kdrs.c01','ok',{'archive_count':1})])
        self.f.canonical()
        dialog=ControlCoverageDialog(self.f.work,self.f.build())
        try:
            dialog.table.sortItems(0,Qt.SortOrder.DescendingOrder)
            index=next(i for i in range(dialog.table.rowCount()) if dialog.table.item(i,0).text()=='kdrs.c01')
            dialog.table.selectRow(index)
            self.assertEqual(dialog.selected()['test_id'],'kdrs.c01')
            self.assertTrue(dialog.open_evidence.isEnabled())
            dialog.table.clearSelection()
            self.assertFalse(dialog.open_evidence.isEnabled())
        finally:
            dialog.close()
