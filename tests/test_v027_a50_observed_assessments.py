"""A50: shared ledger, exact observed membership, distinct KS progress."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import json
import unittest

import test_v027_a47_metadata_distribution as fixtures
from app import metadata_distribution_v027_a47 as md
from app import observed_assessments_v027_a50 as a50
from noark5_workflow.analysis.depot_annotations import load_depot_annotations, record_depot_annotation
from noark5_workflow.core.identity import UserIdentity


class AssessmentTests(unittest.TestCase):
    def setUp(self):
        f=fixtures.MetadataTests('test_occurrences_owners_and_missing_are_distinct')
        f.setUp(); self.addCleanup(f.doCleanups); self.f=f
        self.index=f.load()
        self.user=UserIdentity('u','operator','Operator','')
        self.field=f.field(self.index,'registrering','journalstatus')['id']
        self.report=f.report

    def group(self,value='Journalført',part='',state='value',field=None,kind='registrering'):
        field=self.field if field is None else field
        if state=='missing': return a50.group_target(self.index,kind,field,part,state,None)
        row=next(r for r in md.group_page(self.index,kind,field,part)['rows'] if r['state']==state and r['value']==value)
        return a50.group_target(self.index,kind,field,part,state,row['sample'])

    def owner(self,group):
        result=md.occurrence_page(self.index,group['kind'],group['field_id'],group['part_id'],state=group['state'],sample=group['sample'])
        return a50.owner_target(self.index,group['kind'],result['rows'][0]['owner'])

    def save(self,target,review='note',text='Dokumentert vurdering',**kwargs):
        return a50.save(self.index,target,review=review,text=text,user=self.user,source_resolver=lambda *_:self.f.xml,**kwargs)

    def test_group_one_record_not_one_per_occurrence(self):
        target=self.group(); self.assertEqual((target['member_count'],target['owner_count']),(2,1))
        raw=self.report.read_bytes(); xml=self.f.xml.read_bytes()
        record=self.save(target,'accepted')
        self.assertEqual(record['annotation_type'],'note')
        self.assertEqual(record['assessment']['review'],'accepted')
        self.assertEqual(record['assessment']['target'],target)
        self.assertNotIn('collection',record)
        self.assertEqual(len(load_depot_annotations(self.report)['annotations']),1)
        self.assertEqual(self.report.read_bytes(),raw); self.assertEqual(self.f.xml.read_bytes(),xml)

    def test_direct_and_related_history_not_inherited_decision(self):
        group=self.group(); owner=self.owner(group)
        self.save(group,'accepted')
        matches,old=a50.history(self.index,owner)
        self.assertFalse(old); self.assertEqual([r for r,_ in matches],['related'])
        marks=a50.marks(matches); self.assertEqual((marks['direct'],marks['related']),(0,1))
        self.assertEqual(marks['status'],'Relaterte registreringer')
        self.save(owner,'clarify')
        marks=a50.marks(a50.history(self.index,owner)[0])
        self.assertEqual((marks['direct'],marks['related']),(1,1)); self.assertEqual(marks['status'],'Krever avklaring')
        marks=a50.marks(a50.history(self.index,group)[0]); self.assertEqual((marks['direct'],marks['related']),(1,1))
        self.assertIn('Faglig akseptert',marks['status'])

    def test_whole_and_part_are_related_not_direct(self):
        whole=self.group(); part=self.group(part='p1'); other=self.group('Ekspedert','p2')
        self.save(whole,'note')
        self.assertEqual(a50.marks(a50.history(self.index,part)[0])['related'],1)
        self.assertEqual(a50.marks(a50.history(self.index,part)[0])['direct'],0)
        self.assertEqual(a50.history(self.index,other)[0],[])
        with self.assertRaises(ValueError): a50.group_target(self.index,'registrering',self.field,'p2','value',whole['sample'])

    def test_missing_empty_and_whitespace_distinct(self):
        missing=self.group(state='missing'); empty=self.group('',state='empty'); blank=self.group('   ',state='whitespace')
        self.assertNotEqual(a50.target_id(missing),a50.target_id(empty)); self.assertNotEqual(a50.target_id(empty),a50.target_id(blank))
        self.assertEqual(missing['member_count'],1)
        self.save(missing,'not_relevant')
        self.assertEqual(a50.history(self.index,empty)[0],[])
        self.assertEqual(a50.history(self.index,blank)[0],[])
        self.assertEqual(a50.marks(a50.history(self.index,self.owner(missing))[0])['related'],1)

    def test_legacy_ledger_kept_and_multiple_events_retained(self):
        old=record_depot_annotation(self.report,annotation_type='note',text='Tidligere',user=self.user,view_id='analysis',target_id='legacy')
        target=self.group(); first=self.save(target,'clarify'); second=self.save(target,'context_documented')
        rows=load_depot_annotations(self.report)['annotations']; self.assertEqual(rows,[old,first,second])
        matches,_=a50.history(self.index,target); self.assertEqual(len(matches),2)
        self.assertEqual(a50.marks(matches)['status'],'Kontekst dokumentert')

    def test_dakm_provenance_is_preserved(self):
        src=SimpleNamespace(provenance='DAKM: M053; rev. 1/2; pakke eksempel')
        record=self.save(self.group(),text='Tilpasset tekst',sources=[src,src])
        self.assertEqual(record['assessment']['dakm_sources'],[src.provenance]); self.assertIn(src.provenance,record['text'])
        self.assertIn('kan være tilpasset',record['text'])

    def test_changed_source_refuses_save(self):
        target=self.group(); self.f.xml.write_text('<arkiv/>',encoding='utf-8')
        with self.assertRaisesRegex(a50.AssessmentError,'Original XML'): self.save(target)
        self.assertFalse(self.report.with_name('depot_annotations.json').exists())

    def test_tampered_selector_refuses_save(self):
        target=self.group(); target['member_count']=42
        with self.assertRaisesRegex(a50.AssessmentError,'endret'): self.save(target)
        self.assertFalse(self.report.with_name('depot_annotations.json').exists())

    def test_other_index_is_historical_not_current(self):
        t=self.group(); self.save(t)
        new=replace(self.index,sha='0'*64)
        # Cannot relabel an index with a false digest even for read-only history.
        with self.assertRaisesRegex(a50.AssessmentError,'SHA-256'): a50.history(new,t)
        store=load_depot_annotations(self.report); store['annotations'][0]['assessment']['target_digest']='0'*64
        self.report.with_name('depot_annotations.json').write_text(json.dumps(store),encoding='utf-8')
        matches,old=a50.history(self.index,t); self.assertEqual(matches,[]); self.assertEqual(len(old),1)

    def test_changed_report_refuses_read_or_save(self):
        target=self.group(); self.report.write_bytes(self.report.read_bytes()+b' ')
        with self.assertRaises(ValueError): a50.history(self.index,target)
        with self.assertRaises(ValueError): self.save(target)

    def test_group_and_owner_page_marks(self):
        t=self.group(); self.save(t,'accepted'); owner=self.owner(t); self.save(owner,'clarify')
        rows=md.group_page(self.index,'registrering',self.field)['rows']
        self.assertEqual(a50.annotate_groups(self.index,'registrering',self.field,'',rows),0)
        r=next(r for r in rows if r['sample']==t['sample']); self.assertEqual((r['direct'],r['related']),(1,1))
        rows=md.occurrence_page(self.index,'registrering',self.field,state=t['state'],sample=t['sample'])['rows']
        a50.annotate_owners(self.index,'registrering',rows)
        self.assertTrue(all(r['status']=='Krever avklaring' and r['direct']==1 and r['related']==1 for r in rows))

    def test_long_values_not_merged(self):
        x='x'*9000; self.f.update_xml(fixtures.XML.replace('Journalført',x+'A',1).replace('Journalført',x+'B',1))
        self.index=self.f.load(); self.field=self.f.field(self.index,'registrering','journalstatus')['id']
        rows=[r for r in md.group_page(self.index,'registrering',self.field)['rows'] if r['value_length']>8000]
        self.assertEqual(len(rows),2); self.assertEqual(rows[0]['value'],rows[1]['value'])
        targets=[a50.group_target(self.index,'registrering',self.field,'',r['state'],r['sample']) for r in rows]
        self.assertNotEqual(a50.target_id(targets[0]),a50.target_id(targets[1]))
        self.save(targets[0]); self.assertEqual(a50.history(self.index,targets[1])[0],[])

    def test_scope_and_status_are_not_forged(self):
        target=self.group(); bad=dict(target,part_id='p2')
        with self.assertRaises(ValueError): self.save(bad)
        with self.assertRaises(ValueError): self.save(target,'approved')
        with self.assertRaises(ValueError): self.save(target,text=' ')
        self.assertFalse(self.report.with_name('depot_annotations.json').exists())

    def test_no_writes_when_opening_and_cancellation(self):
        target=self.group(); self.assertEqual(a50.history(self.index,target),([],[]))
        self.assertFalse(self.report.with_name('depot_annotations.json').exists())
        with self.assertRaises(ValueError): self.save(target,cancelled=lambda:True)
        self.assertFalse(self.report.with_name('depot_annotations.json').exists())

    def test_a4_target_compatibility(self):
        # In a full checkout, exercise the actual established report parser.
        if not (Path(__file__).resolve().parents[1]/'app/analysis_annotations_v027_a4.py').exists():
            self.skipTest('Full A4 module not in isolated checkout')
        from app.analysis_annotations_v027_a4 import parse_target
        t=self.group(part='p1'); parsed=parse_target(a50.target_id(t))
        self.assertIsNotNone(parsed); self.assertEqual((parsed.level,parsed.scope),('group','part:p1'))
        self.assertEqual(parse_target(a50.target_id(self.owner(t))).level,'item')


class ProgressTests(unittest.TestCase):
    def test_ks_progress_distinguishes_open_clarifications(self):
        info={'finding_count':10}; events={'a':{'status':'requires_clarification'},'b':{'status':'context_documented'}}
        self.assertEqual(a50.ks_progress(info,events),dict(total=10,reviewed=2,pending=8,clarify=1,documented=1))
        events['a']['status']='not_relevant'; self.assertEqual(a50.ks_progress(info,events)['clarify'],0)

    def test_unknown_and_invalid_counts_are_not_zero(self):
        self.assertIsNone(a50.ks_progress(None,{}))
        self.assertIsNone(a50.ks_progress({'finding_count':0},{'a':{'status':'note'}}))
        self.assertIsNone(a50.ks_progress({'finding_count':0},{'a':{'status':'context_documented'}}))
        self.assertEqual(a50.ks_progress({'finding_count':0},{})['pending'],0)


if __name__=='__main__': unittest.main()
