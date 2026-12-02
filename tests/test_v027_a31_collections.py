"""Permanent collection regression tests: one ledger entry, exact membership."""
from __future__ import annotations

import ast
from contextlib import closing
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from app.analysis_workspace_v027_a2 import load_analysis
from app.analysis_annotations_v027_a4 import comment_matches, read_comments, parse_target
from app.collection_annotations_v027_a31 import (
    CollectionError, FilePopulation, MAX_SELECTED, MetadataPopulation, collection_export_rows,
    describe_collection, file_collection_applies_to_part, file_collection_contains,
    file_collection_current, metadata_member_marks, open_metadata_population, save_collection,
)
from app.document_scope_v027_a29 import SCOPE_POLICY
from app.knowledge_v027_a27 import TextSuggestion
from app.noark5_document_workbench_v027_a6 import MODEL, INDEX_DIR, latest_assessment
from noark5_workflow.analysis.depot_annotations import load_depot_annotations, record_depot_annotation
from noark5_workflow.core.identity import UserIdentity

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')


class CollectionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.work = self.root/'Work'
        self.source = self.root/'Source'
        self.work.mkdir()
        self.source.mkdir()
        (self.source/'DOKUMENTER').mkdir()
        self.uid = 'test-work-job'
        self.user = UserIdentity('reviewer-1', 'reviewer', 'Reviewer', '')
        dump(self.work/'job.json', {'file_type':'dwm-work-job', 'job_uid':self.uid,
                                   'job':{'job_id':'JOB-001', 'source_extraction':str(self.source)}})
        self.report_dir = self.work/'noark5_reports'/'depot_validation'/'JOB-001__run'
        self.report_dir.mkdir(parents=True)
        self.report = self.report_dir/'depot_validation_report.json'
        self.findings = self.report_dir/'delivery-funn.jsonl'
        self.report_data = {'report_type':'noark5_depot_validation', 'archive_parts':[
            {'archive_part':{'system_id':'part-A'}}, {'archive_part':{'system_id':'part-B'}}],
            'delivery_validation':{'version':'5.0','finding_count':16,
                'rules':[{'metadata_id':'M053','delivery_deviations':15},
                         {'metadata_id':'M052','delivery_deviations':1}]}}
        dump(self.report,self.report_data)
        dump(self.report_dir/'artifact_manifest.json', {'job_id':'JOB-001','job_uid':self.uid})
        self.rows = [dict(metadata_id='M053', value='J' if i < 8 else 'U',
                          archive_part_id='part-A' if i < 10 else 'part-B',
                          object_id=f'reg-{i}', finding_uid=f'{i:064x}', file='arkivstruktur.xml',
                          lines=[i+10], xpath='/test', message='Test fixture') for i in range(15)]
        self.rows.append(dict(metadata_id='M052', value='X', archive_part_id='part-B',
                              object_id='other', finding_uid='f'*64))
        self.write_findings()
        self.snapshot = load_analysis(self.work,'JOB-001','Fixture',self.uid)
        self.payload = {'metadata_id':'M053', 'version':'5.0'}

    def write_findings(self):
        self.findings.write_text(''.join(json.dumps(row)+'\n' for row in self.rows), encoding='utf-8')

    def meta_pop(self, scope='extract'):
        return open_metadata_population(self.snapshot,'M053',scope)

    def save(self, pop, desc, review='note', text='Felles tekst', sources=()):
        return save_collection(pop, desc, review=review, text=text, user=self.user, sources=sources)

    def records(self):
        return load_depot_annotations(self.report)['annotations']

    def test_all_15_findings_one_record_and_unchanged_evidence(self):
        old_report, old_findings = self.report.read_bytes(), self.findings.read_bytes()
        pop = self.meta_pop()
        desc = pop.select()
        self.assertEqual(desc['member_count'],15)
        self.assertEqual(desc['selection'],{'mode':'all'})
        record = self.save(pop,desc)
        self.assertEqual(len(self.records()),1)
        self.assertEqual(record['text'],'Felles tekst')
        self.assertEqual(record['collection']['source_file_sha256'],digest(self.findings))
        self.assertEqual(parse_target(record['target']['target_id']).level,'collection')
        self.assertEqual(len(metadata_member_marks(self.snapshot,self.records(),'M053','extract')),15)
        self.assertIn('15 forekomster',describe_collection(record))
        self.assertEqual(self.report.read_bytes(),old_report)
        self.assertEqual(self.findings.read_bytes(),old_findings)

    def test_value_group_is_actual_deviations_not_production_distribution(self):
        pop=self.meta_pop()
        desc=pop.select('value',value='J')
        self.assertEqual(desc['member_count'],8)
        record=self.save(pop,desc,'deviation')
        self.assertEqual(record['annotation_type'],'deviation')
        self.assertEqual(len(metadata_member_marks(self.snapshot,self.records(),'M053','extract')),8)
        self.assertEqual(comment_matches(self.snapshot,'metadata',self.payload,1,self.records()),())
        self.assertEqual(len(comment_matches(self.snapshot,'metadata',self.payload,0,self.records())),1)

    def test_subset_not_inherited_by_other_parts_or_controls(self):
        pop=self.meta_pop()
        keys=[self.rows[10]['finding_uid'],self.rows[14]['finding_uid']]
        record=self.save(pop,pop.select('selected',ids=keys),'accepted')
        self.assertEqual(record['collection']['member_count'],2)
        self.assertEqual(record['collection']['review'],'accepted')
        self.assertEqual(set(metadata_member_marks(self.snapshot,self.records(),'M053','extract')),set(keys))
        self.assertEqual(comment_matches(self.snapshot,'metadata',self.payload,0,self.records()),())
        self.assertEqual(len(comment_matches(self.snapshot,'metadata',self.payload,1,self.records())),1)
        self.assertEqual(comment_matches(self.snapshot,'metadata',{'metadata_id':'M052'},None,self.records()),())
        self.assertEqual(len(collection_export_rows(self.records())),1)

    def test_part_scope_rejects_cross_part_selection(self):
        pop=self.meta_pop('part:part-A')
        self.assertEqual(pop.count,10)
        with self.assertRaises(CollectionError):
            pop.select('selected',ids=[self.rows[12]['finding_uid']])
        self.save(pop,pop.select())
        self.assertEqual(len(metadata_member_marks(self.snapshot,self.records(),'M053','part:part-A')),10)
        self.assertEqual(metadata_member_marks(self.snapshot,self.records(),'M053','part:part-B'),{})

    def test_invalid_scope_and_incomplete_or_duplicate_finding_ids(self):
        for scope in ('part:missing','part:','bad'):
            with self.subTest(scope=scope),self.assertRaises(CollectionError):
                MetadataPopulation(self.snapshot,'M053',scope)
        with self.assertRaises(CollectionError):
            MetadataPopulation(replace(self.snapshot,findings_complete=False),'M053')
        bad=list(self.snapshot.findings)
        bad[1]={**bad[1],'finding_uid':bad[0]['finding_uid']}
        with self.assertRaises(CollectionError):
            MetadataPopulation(replace(self.snapshot,findings=tuple(bad)),'M053')

    def test_no_empty_duplicate_or_excessive_subset(self):
        pop=self.meta_pop()
        key=self.rows[0]['finding_uid']
        for ids in ([],[key,key],['not-found'],[key]*(MAX_SELECTED+1)):
            with self.subTest(n=len(ids)),self.assertRaises(CollectionError):
                pop.select('selected',ids=ids)
        with self.assertRaises(CollectionError):
            pop.select('value',value='unknown')
        self.assertEqual(self.records(),[])

    def test_search_is_navigation_and_not_an_all_selector(self):
        pop=self.meta_pop()
        rows,total=pop.page(search='reg-14')
        self.assertEqual(total,1)
        self.assertEqual(len(rows),1)
        self.assertEqual(pop.select()['member_count'],15)
        self.assertEqual(pop.select('selected',ids=[rows[0]['id']])['member_count'],1)

    def test_changed_finding_file_after_dialog_blocks_write(self):
        pop=self.meta_pop()
        descriptor=pop.select()
        self.rows[0]['value']='changed'
        self.write_findings()
        with self.assertRaises(ValueError):
            self.save(pop,descriptor)
        self.assertEqual(self.records(),[])

    def test_changed_report_blocks_write(self):
        pop=self.meta_pop()
        desc=pop.select()
        self.report_data['extra']='changed'
        dump(self.report,self.report_data)
        with self.assertRaises(ValueError):
            self.save(pop,desc)
        self.assertEqual(self.records(),[])

    def test_tampered_selection_count_or_member_not_saved(self):
        pop=self.meta_pop()
        desc=pop.select()
        desc['member_count']=999
        with self.assertRaises(CollectionError):
            self.save(pop,desc)
        self.assertEqual(self.records(),[])

    def test_pinned_provenance_and_legacy_notes_survive(self):
        old=record_depot_annotation(self.report,annotation_type='note',text='Old',user=self.user,view_id='total')
        pop=self.meta_pop()
        source=TextSuggestion('Approved','DAKM: M053; rev. 1/1; språk nb-NO; pakke digest')
        note=self.save(pop,pop.select(),text='Edited',sources=[source])
        self.assertEqual(self.records()[0],old)
        self.assertEqual(note['collection']['dakm_sources'],[source.provenance])
        self.assertIn(source.provenance,note['text'])
        self.assertTrue(note['text'].startswith('Edited'))
        self.assertEqual(len(self.records()),2)

    def test_atomic_failure_keeps_previous_ledger(self):
        pop=self.meta_pop()
        self.save(pop,pop.select())
        sidecar=self.report.with_name('depot_annotations.json')
        previous=sidecar.read_bytes()
        with patch('noark5_workflow.analysis.depot_annotations.os.replace',side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                self.save(pop,pop.select(),text='Second')
        self.assertEqual(sidecar.read_bytes(),previous)
        self.assertFalse(list(self.report_dir.glob('.depot-annotations-*.tmp')))

    def test_stale_members_do_not_inherit_old_selection(self):
        pop=self.meta_pop()
        self.save(pop,pop.select())
        altered=list(self.snapshot.findings)
        altered[0]={**altered[0],'value':'changed'}
        changed=replace(self.snapshot,findings=tuple(altered))
        self.assertFalse(metadata_member_marks(changed,self.records(),'M053','extract'))
        self.assertEqual(comment_matches(changed,'metadata',self.payload,None,self.records()),())

    def index(self):
        folder=self.work/INDEX_DIR
        folder.mkdir(parents=True,exist_ok=True)
        db=folder/('a'*32+'.sqlite')
        with closing(sqlite3.connect(db)) as conn:
            conn.execute('CREATE TABLE files (id INTEGER PRIMARY KEY, rel TEXT, puid TEXT, fmt TEXT, '
                         'doc_id TEXT, part_id TEXT, search TEXT)')
            for i in range(1,15):
                puid='fmt/1' if i<=13 else 'fmt/2'
                rel=f'DOKUMENTER/doc-{i}.bin'
                part='part-A' if i<=8 else 'part-B'
                conn.execute('INSERT INTO files VALUES(?,?,?,?,?,?,?)',(i,rel,puid,'Fixture',str(i),part,rel.casefold()))
            conn.commit()
        run=self.work/'external_evidence'/'siegfried'/'20261202T000000Z-abcdef1234'
        run.mkdir(parents=True)
        raw=run/'siegfried_files.jsonl';raw.write_bytes(b'fixture raw\n')
        inv=run/'file_inventory.jsonl';inv.write_bytes(b'fixture inventory\n')
        manifest={'file_type':'dwm-siegfried-run','job_uid':self.uid,'job_id':'JOB-001','run_id':run.name,
                  'raw_file':raw.name,'source_root':str(self.source),'raw_sha256':digest(raw),
                  'inventory_sha256':digest(inv),'files_total':14,'source_scope':'DOKUMENTER'}
        dump(run/'manifest.json',manifest)
        meta={'model_id':MODEL,'complete':True,'job_uid':self.uid,'report_sha256':digest(self.report),
              'index_relative_path':db.relative_to(self.work).as_posix(),'index_sha256':digest(db),
              'index_size':db.stat().st_size,'index_mtime_ns':db.stat().st_mtime_ns,
              'run_id':run.name,'run_raw_sha256':digest(raw),'run_inventory_sha256':digest(inv),
              'scope_policy':SCOPE_POLICY,'source_scope':'DOKUMENTER','by_puid':{'fmt/1':13,'fmt/2':1},
              'xml_mapping':{'state':'work_sha256_verified'}}
        dump(db.with_suffix('.json'),meta)
        return meta,db

    def test_all_13_files_one_note_no_approval(self):
        meta,db=self.index()
        before=digest(db)
        pop=FilePopulation(self.snapshot,meta,'fmt/1')
        record=self.save(pop,pop.select())
        self.assertEqual(record['collection']['member_count'],13)
        self.assertEqual(len(self.records()),1)
        self.assertEqual(latest_assessment(self.snapshot,meta,'fmt/1'),'')
        self.assertTrue(file_collection_contains(record,meta,{'id':13,'rel':'DOKUMENTER/doc-13.bin','puid':'fmt/1','part_id':'part-B'}))
        self.assertFalse(file_collection_contains(record,meta,{'id':14,'rel':'DOKUMENTER/doc-14.bin','puid':'fmt/2','part_id':'part-B'}))
        self.assertEqual(digest(db),before)

    def test_full_decision_and_later_partial_note_are_separate(self):
        meta,_=self.index()
        pop=FilePopulation(self.snapshot,meta,'fmt/1')
        self.save(pop,pop.select(),'accepted')
        note=self.save(pop,pop.select('selected',ids=[1,2]),'clarify')
        self.assertEqual(latest_assessment(self.snapshot,meta,'fmt/1'),'accepted')
        self.assertEqual(note['target']['target_type'],'format_note')
        self.assertEqual(note['collection']['review'],'clarify')
        self.assertEqual(note['collection']['selection']['members'][0]['path'],'DOKUMENTER/doc-1.bin')
        self.assertFalse(file_collection_applies_to_part(note,meta,'part-B'))
        self.assertFalse(file_collection_contains(note,meta,{'id':3,'rel':'DOKUMENTER/doc-3.bin','puid':'fmt/1','part_id':'part-A'}))

    def test_part_decision_never_sets_entire_puid_status(self):
        meta,_=self.index()
        pop=FilePopulation(self.snapshot,meta,'fmt/1','part:part-B')
        self.assertEqual(pop.count,5)
        with self.assertRaises(CollectionError):
            pop.select('selected',ids=[1])
        note=self.save(pop,pop.select(),'deviation')
        self.assertEqual(latest_assessment(self.snapshot,meta,'fmt/1'),'')
        self.assertFalse(file_collection_applies_to_part(note,meta,'part-A'))
        self.assertTrue(file_collection_applies_to_part(note,meta,'part-B'))

    def test_file_subset_wrong_puid_and_modified_index_rejected(self):
        meta,db=self.index()
        pop=FilePopulation(self.snapshot,meta,'fmt/1')
        with self.assertRaises(CollectionError):
            pop.select('selected',ids=[14])
        desc=pop.select('selected',ids=[1])
        with db.open('ab') as out:out.write(b'tampered')
        with self.assertRaises(ValueError):
            self.save(pop,desc)
        self.assertEqual(self.records(),[])

    def test_subset_is_index_bound_and_full_group_is_inventory_bound(self):
        meta,_=self.index()
        pop=FilePopulation(self.snapshot,meta,'fmt/1')
        full=self.save(pop,pop.select())
        subset=self.save(pop,pop.select('selected',ids=[1]))
        self.assertTrue(file_collection_current(full,meta))
        self.assertTrue(file_collection_current(subset,meta))
        self.assertTrue(file_collection_current(full,{**meta,'index_sha256':'other'}))
        self.assertFalse(file_collection_current(subset,{**meta,'index_sha256':'other'}))
        self.assertFalse(file_collection_current(full,{**meta,'run_inventory_sha256':'other'}))

    def test_changed_raw_evidence_blocks_save(self):
        meta,_=self.index()
        pop=FilePopulation(self.snapshot,meta,'fmt/1')
        desc=pop.select()
        run=self.work/'external_evidence'/'siegfried'/meta['run_id']
        with (run/'siegfried_files.jsonl').open('ab') as out:
            out.write(b'changed')
        with self.assertRaises(ValueError):
            self.save(pop,desc)
        self.assertEqual(self.records(),[])

    def test_member_selection_across_multiple_pages(self):
        new_rows=[dict(metadata_id='M053', value='J', archive_part_id='part-A',
                       finding_uid=f'{i:064x}', object_id=f'reg-{i}') for i in range(215)]
        self.rows=new_rows
        self.report_data['delivery_validation']['finding_count']=215
        self.report_data['delivery_validation']['rules']=[{'metadata_id':'M053','delivery_deviations':215}]
        dump(self.report,self.report_data)
        self.write_findings()
        self.snapshot=load_analysis(self.work,'JOB-001','Fixture',self.uid)
        pop=self.meta_pop()
        page1,total=pop.page(0)
        page3,_=pop.page(2)
        self.assertEqual(total,215)
        self.assertEqual(len(page3),15)
        keys=[page1[0]['id'],page3[-1]['id']]
        saved=self.save(pop,pop.select('selected',ids=keys))
        self.assertEqual(saved['collection']['member_count'],2)
        self.assertEqual(set(metadata_member_marks(self.snapshot,self.records(),'M053','extract')),set(keys))
        self.assertEqual(len(self.records()),1)

    def test_file_search_count_does_not_limit_full_group(self):
        meta,_=self.index()
        pop=FilePopulation(self.snapshot,meta,'fmt/1')
        rows,total=pop.page(search='doc-13')
        self.assertEqual(total,1)
        self.assertEqual(len(rows),1)
        self.assertEqual(pop.select()['member_count'],13)


class WiringTests(unittest.TestCase):
    def test_a31_is_additive_and_version_consistent(self):
        import tomllib
        from version import VERSION
        main=(ROOT/'gui_qt/__main__.py').read_text(encoding='utf-8')
        ast.parse(main)
        self.assertLess(main.index('install_analysis_workspace_v29(window)'),main.index('install_analysis_workspace_v31(window)'))
        source=(ROOT/'gui_qt/collection_workspace_v027_a31.py').read_text(encoding='utf-8')
        ast.parse(source)
        self.assertIn('class AnalysisWorkspaceDialogV31(AnalysisWorkspaceDialogV29)',source)
        self.assertIn('class Noark5ControlWorkspaceV31(Noark5ControlWorkspaceV29)',source)
        self.assertNotIn('def _copy_selected',source)
        self.assertEqual(tomllib.loads((ROOT/'pyproject.toml').read_text(encoding='utf-8'))['project']['version'],VERSION.replace('-a','a'))
        changelog=(ROOT/'CHANGELOG.md').read_text(encoding='utf-8')
        self.assertLess(changelog.index('## v0.2.7-a31'),changelog.index('## v0.2.7-a30'))


if __name__=='__main__':
    unittest.main()
