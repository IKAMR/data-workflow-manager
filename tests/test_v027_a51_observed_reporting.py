"""A51: exact observed-assessment projection and recipient evidence inventory."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

import test_v027_a47_metadata_distribution as fixtures
from app import metadata_distribution_v027_a47 as md
from app import observed_assessments_v027_a50 as a50
from app import individual_analysis_v027_a46 as a46
from noark5_workflow.analysis.depot_annotations import load_depot_annotations, record_depot_annotation
from noark5_workflow.core.identity import UserIdentity
from noark5_workflow.reporting import observed_assessment_projection_v027_a51 as a51


class Sources:
    """Isolated A32-compatible source fingerprint boundary, not a report engine."""
    def __init__(self, root, cancelled=None):
        self.root=Path(root); self.cancelled=cancelled; self.hashes={}; self.documents={}

    def fingerprint(self, rel, *, required=True):
        if rel not in self.hashes:
            p=self.root/rel
            self.hashes[rel]=a46._digest(a46.work_file(self.root,rel)) if p.exists() else None
        result=self.hashes[rel]
        if result is None and required:
            raise ValueError('Faglig kilde mangler: '+rel)
        return result

    def read(self,rel,*,required=True):
        if rel not in self.documents:
            digest=self.fingerprint(rel,required=required)
            self.documents[rel]=json.loads((self.root/rel).read_text(encoding='utf-8')) if digest else None
        return self.documents[rel]


def legacy_row(record):
    return dict(id='annotation:'+record['annotation_id'],family='Analyse',target=record['target']['target_label'],
                scope='Hele uttrekket',scope_id='extract',status='Merknad',status_code='',text=record['text'],
                author='Reviewer',author_id='u',recorded_at=record['created_at'],source='depot_annotations.json',
                source_sha256='0'*64,evidence={'target':record['target'],'binding':'report_sha256'},
                member_count=None,reference=record['target']['target_id'],fixed_recipients=None,blocked='',lifecycle='active')


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        f=fixtures.MetadataTests('test_occurrences_owners_and_missing_are_distinct')
        f.setUp(); self.addCleanup(f.doCleanups); self.f=f
        self.index=f.load(); self.report=f.report; self.work=f.work.resolve()
        self.user=UserIdentity('u','reviewer','Reviewer','')
        self.field=f.field(self.index,'registrering','journalstatus')['id']
        self.a12={'job_uid':self.index.binding.uid,'depot_sha256':self.index.binding.report_sha,
                  'depot_report_relative':self.index.binding.report_rel}

    def group(self,value='Journalf\u00f8rt',part='',state='value'):
        sample=None if state=='missing' else next(r['sample'] for r in md.group_page(self.index,'registrering',self.field,part)['rows']
                                                  if r['value']==value and r['state']==state)
        return a50.group_target(self.index,'registrering',self.field,part,state,sample)

    def save(self,t,review='note',**kw):
        return a50.save(self.index,t,review=review,text='Faglig vurdering',user=self.user,
                        source_resolver=lambda *_:self.f.xml,**kw)

    def projection(self,records=None,*,sources=None):
        if records is None: records=load_depot_annotations(self.report)['annotations']
        sources=sources or Sources(self.work)
        rows=[legacy_row(r) for r in records if r['status']!='closed']
        return a51.project_rows(rows,records,a51.Evidence(self.work,self.report,self.a12,sources)),sources

    def test_verified_group_source_offline_and_distinct_counts(self):
        record=self.save(self.group(),'accepted')
        self.f.xml.unlink()
        rows,sources=self.projection(); row,=rows
        self.assertEqual(row['id'],'annotation:'+record['annotation_id'])
        self.assertEqual(row['family'],a51.GROUP); self.assertEqual(row['member_count'],2)
        ev=row['evidence']['observed_assessment']
        self.assertEqual((ev['member_count'],ev['owner_count']),(2,1)); self.assertEqual(ev['part_counts'],{'p1':2})
        self.assertEqual(ev['part_owner_counts'],{'p1':1}); self.assertFalse(ev['automatic_approval'])
        self.assertEqual(sources.hashes[self.index.relative],self.index.sha)
        self.assertIn(self.index.relative[:-7]+'.json',sources.hashes)
        self.assertIn(self.index.binding.manifest_rel,sources.hashes)
        self.assertEqual(a51.linked_parts(row,{'p1','p2'}),('part:p1',))
        self.assertEqual(row['scope_id'],'extract'); self.assertIn('ikke vedtak',row['status'])
        self.assertEqual(row['text'],record['text'])

    def test_owner_part_and_missing_scope(self):
        t=self.group(state='missing'); self.save(t,'clarify')
        page=md.occurrence_page(self.index,'registrering',self.field,state='missing')
        owner=a50.owner_target(self.index,'registrering',page['rows'][0]['owner']); self.save(owner,'note')
        rows,_=self.projection()
        group,obj=rows; e=group['evidence']['observed_assessment']
        self.assertEqual(e['member_unit'],'eiere uten felt'); self.assertEqual(e['member_count'],1)
        self.assertEqual(obj['family'],a51.OWNER); self.assertEqual(obj['scope_id'],'part:p1')
        self.assertEqual(a51.linked_parts(obj,{'p1','p2'}),())
        self.assertEqual(a51.summary(rows)['records'],2)

    def test_latest_vs_historical_no_member_summing(self):
        t=self.group(); self.save(t,'clarify'); self.save(t,'context_documented'); self.save(self.group(part='p1'),'clarify')
        rows,_=self.projection()
        self.assertIn('historikk',rows[0]['status']); self.assertEqual(rows[1]['status'],'Kontekst dokumentert')
        s=a51.summary(rows); self.assertEqual((s['records'],s['current'],s['history'],s['clarify']),(3,2,1,1))
        self.assertFalse(s['automatic_approval'])
        for r in rows: r['linked_parts']=a51.linked_parts(r,{'p1','p2'})
        self.assertEqual(a51.summary(rows,'part:p1')['records'],3)
        self.assertEqual(a51.summary(rows,'part:p2')['records'],0)

    def test_dakm_and_legacy_unchanged(self):
        legacy=record_depot_annotation(self.report,annotation_type='note',text='Eldre',user=self.user,view_id='analysis',target_id='old')
        provenance='DAKM: M053; rev. 1/2; pakke test'
        r=self.save(self.group(),sources=[SimpleNamespace(provenance=provenance)])
        rows,_=self.projection(); self.assertEqual(rows[0],legacy_row(legacy))
        self.assertEqual(rows[1]['evidence']['dakm_sources'],[provenance]); self.assertEqual(rows[1]['text'],r['text'])

    def test_tampered_or_missing_index_is_blocked_not_zero(self):
        self.save(self.group()); path=self.work/self.index.relative
        path.write_bytes(path.read_bytes()+b'changed')
        rows,_=self.projection(); row,=rows
        self.assertTrue(row['blocked']); self.assertIsNone(row['member_count']); self.assertEqual(a51.summary(rows)['blocked'],1)
        self.assertEqual(a51.linked_parts(row,{'p1'}),())
        path.unlink(); rows,_=self.projection(); self.assertTrue(rows[0]['blocked'])

    def test_wrong_binding_or_corrupt_selector_never_falls_back(self):
        original=self.save(self.group())
        for change in ('missing','count','foreign','path','provenance','type'):
            record=deepcopy(original); a=record['assessment']; t=a['target']
            if change=='missing': record.pop('assessment')
            elif change=='count': t['member_count']=900
            elif change=='foreign': t['binding']['job_uid']='other'
            elif change=='path': t['binding']['index']='../outside.sqlite'
            elif change=='provenance': a['dakm_sources']=['DAKM: forged']
            elif change=='type': record['annotation_type']='deviation'
            if change in ('count','foreign','path'):
                a['target_digest']=a50.digest(t); record['target']['target_id']=a50.target_id(t)
            with self.subTest(change=change):
                rows,_=self.projection([record]); self.assertTrue(rows[0]['blocked']); self.assertIsNone(rows[0]['member_count'])

    def test_invalid_index_manifest_blocks_and_cancel_propagates(self):
        self.save(self.group()); p=(self.work/self.index.relative).with_suffix('.json')
        data=json.loads(p.read_text(encoding='utf-8')); data['job_uid']='another'; self.f.write(p,data)
        rows,_=self.projection(); self.assertTrue(rows[0]['blocked'])
        with self.assertRaises(md.MetadataCancelled):
            records=load_depot_annotations(self.report)['annotations']
            a51.project_rows([legacy_row(r) for r in records],records,a51.Evidence(self.work,self.report,self.a12,Sources(self.work)),cancelled=lambda:True)

    def test_closed_record_not_promoted(self):
        r=self.save(self.group()); r['status']='closed'
        rows,_=self.projection([r]); self.assertEqual(rows,[])

    def test_hook_normalizes_short_work_prefix_before_a32(self):
        record=self.save(self.group(),'accepted')
        rel=self.a12['depot_report_relative']
        canonical=self.work/rel
        alias_work=self.work.parent.with_name(self.work.parent.name+'~1')/self.work.name
        alias_report=alias_work/rel
        calls=[]

        def base(root,report,model,index,sources):
            calls.append((root,report))
            # A32 derives the ledger path lexically before reading its bytes.
            ledger_rel=report.with_name('depot_annotations.json').relative_to(root).as_posix()
            return [legacy_row(r) for r in sources.read(ledger_rel)['annotations']]

        adapter=SimpleNamespace(_annotation_rows=base,_write_supplement=lambda *a:[])
        status=SimpleNamespace(_linked_parts=lambda *a:())
        a51.install_projection(adapter,status)
        # Reproduce the short/long prefix difference on every OS, without
        # relying on Windows 8.3 configuration or symlink privileges.
        self.assertNotEqual(alias_work,self.work)
        with self.assertRaises(ValueError):
            alias_report.relative_to(self.work)
        resolve=type(self.work).resolve

        def resolve_alias(path,*args,**kwargs):
            if path == alias_work:
                return self.work
            return resolve(path,*args,**kwargs)

        with patch.object(type(self.work),'resolve',resolve_alias):
            rows=adapter._annotation_rows(self.work,alias_report,self.f.doc,self.a12,Sources(self.work))
        self.assertEqual(calls,[(self.work,canonical)])
        row,=rows
        self.assertEqual(row['id'],'annotation:'+record['annotation_id'])
        self.assertFalse(row['blocked'])
        self.assertEqual(row['member_count'],2)

    def test_hook_does_not_substitute_foreign_or_other_report(self):
        rel=self.a12['depot_report_relative']
        other_work=self.work.parent/'OtherWork'
        other_report=other_work/rel
        other_report.parent.mkdir(parents=True)
        other_report.write_bytes(self.report.read_bytes())
        other_run=self.work/rel.replace('JOB-001__r1','JOB-001__r2')
        other_run.parent.mkdir(parents=True)
        other_run.write_bytes(self.report.read_bytes())
        calls=[]
        adapter=SimpleNamespace(_annotation_rows=lambda *a:calls.append(a) or [],_write_supplement=lambda *a:[])
        status=SimpleNamespace(_linked_parts=lambda *a:())
        a51.install_projection(adapter,status)
        for selected in (other_report,other_run):
            with self.subTest(selected=selected), self.assertRaises(a51.ProjectionError):
                adapter._annotation_rows(self.work,selected,self.f.doc,self.a12,Sources(self.work))
        self.assertEqual(calls,[])

    def test_hook_retains_report_link_rejection(self):
        canonical=self.work/self.a12['depot_report_relative']
        original=a46._linked
        with patch.object(a46,'_linked',side_effect=lambda path:path == canonical.parent or original(path)):
            with self.assertRaisesRegex(ValueError,'Lenke i Work-evidens'):
                a51._report_paths(self.work,self.report,self.a12)

    def test_real_a32_row_hook_if_checkout_available(self):
        if not (Path(__file__).resolve().parents[1]/'noark5_workflow/reporting/professional_report_v027_a32.py').exists():
            self.skipTest('Full A32/A33 source not available in isolated checkout')
        from noark5_workflow.reporting import professional_report_v027_a32 as report
        from noark5_workflow.reporting import professional_status_v027_a33 as status
        self.save(self.group(),'accepted')
        # Clone the hook boundary: do not modify the original modules used by other tests.
        report_adapter=SimpleNamespace(_annotation_rows=report._annotation_rows,_write_supplement=report._write_supplement)
        status_adapter=SimpleNamespace(_linked_parts=status._linked_parts)
        a51.install_projection(report_adapter,status_adapter)
        a51.install_projection(report_adapter,status_adapter)
        sources=report._Sources(self.work)
        rows=report_adapter._annotation_rows(self.work,self.report,self.f.doc,self.a12,sources)
        row,=rows; self.assertFalse(row['blocked']); self.assertEqual(row['member_count'],2)
        self.assertEqual(status_adapter._linked_parts(row,{'p1','p2'}),('part:p1',))
        cat=report.Catalog(tuple(rows),'revision',sources.hashes,'qa',{'ks':0,'depot':0},self.a12['job_uid'],self.a12['depot_sha256'])
        selection=report.Selection('revision',(row['id'],),())
        self.assertEqual(report.select_rows(cat,selection,'ks'),(row,)); self.assertEqual(report.select_rows(cat,selection,'depot'),())


class GuideTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.folder=Path(t.name).resolve()
        for scope in ('ks','depot'):
            d=self.folder/(scope+'-detaljer'); d.mkdir()
            (d/'side-000001.html').write_text(scope,encoding='utf-8')
            for suffix in ('-rapport-utkast.html','-funn.csv','-funn.jsonl','-faglige-vurderinger.html','-faglige-vurderinger.csv','-faglige-vurderinger.jsonl'):
                (self.folder/(scope+suffix)).write_text(scope+suffix,encoding='utf-8')
        (self.folder/'evidensmanifest.json').write_text('{}',encoding='utf-8')
        (self.folder/'rapportgrunnlag.json').write_text('{}',encoding='utf-8')

    def test_separate_recipient_files_and_hashes(self):
        for scope in ('ks','depot'):
            name=a51.write_recipient_guide(self.folder,scope,[],'nb-NO'); d=json.loads((self.folder/name).read_text(encoding='utf-8'))
            self.assertEqual(d['recipient'],scope); self.assertTrue(d['draft']); self.assertFalse(d['automatic_disclosure'])
            self.assertEqual(len(d['recipient_files']),7)
            for rel,m in d['recipient_files'].items():
                self.assertTrue(rel.startswith(scope+'-')); self.assertEqual(m['sha256'],sha256((self.folder/rel).read_bytes()).hexdigest())
            self.assertNotIn('evidensmanifest.json',d['recipient_files'])

    def test_unexpected_or_missing_file_rejected(self):
        (self.folder/'ks-detaljer'/'private.txt').write_text('no',encoding='utf-8')
        with self.assertRaises(ValueError): a51.write_recipient_guide(self.folder,'ks',[],'nb-NO')
        (self.folder/'ks-detaljer'/'private.txt').unlink(); (self.folder/'ks-funn.csv').unlink()
        with self.assertRaises(ValueError): a51.write_recipient_guide(self.folder,'ks',[],'nb-NO')
        self.assertFalse((self.folder/'ks-delingsoversikt.json').exists())

    def test_hook_idempotent_and_preserves_base(self):
        calls=[]
        report=SimpleNamespace(_annotation_rows=lambda *a:[],_write_supplement=lambda *a:calls.append('base') or ['base'])
        status=SimpleNamespace(_linked_parts=lambda *a:('part:legacy',))
        a51.install_projection(report,status); a51.install_projection(report,status)
        self.assertEqual(report._write_supplement(self.folder,'ks',[],'nb-NO'),['base','ks-delingsoversikt.json'])
        self.assertEqual(calls,['base']); self.assertEqual(status._linked_parts({},set()),('part:legacy',))


if __name__=='__main__': unittest.main()
