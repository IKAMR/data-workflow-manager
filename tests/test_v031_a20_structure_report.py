"""Current structure assessment projection and frozen recipient reports."""
import json
import os
import unittest
from importlib.util import find_spec
from types import SimpleNamespace
from hashlib import sha256
from pathlib import Path

import test_v030_a23_report_process as fixture
from app import structure_assessment_v031_a19 as assessment
from app.validation_workspace_v030_a1 import Row, Session
from noark5_workflow.reporting import professional_report_v027_a32 as report
from noark5_workflow.reporting import structure_assessment_projection_v031_a20 as projection
from noark5_workflow.analysis.depot_annotations import record_depot_annotation, load_depot_annotations


class StructureReport(unittest.TestCase):
    setUp = fixture.ProcessTests.setUp
    prepare = fixture.ProcessTests.prepare

    def context(self):
        model=json.loads(self.report.read_text(encoding='utf-8'))
        self.source=self.work/'synthetic-metric.json'
        self.source.write_text('{"count": 12}',encoding='utf-8')
        digest=sha256(self.source.read_bytes()).hexdigest()
        self.session=Session(SimpleNamespace(work=self.work,report_path=self.report,report=model),
             self.index['depot_report_relative'],self.index['depot_sha256'],
             (model.get('delivery_validation') or {}).get('version') or '5.0',[],0,{})
        self.row=Row('Klasser','Tomme klasser','12','Lagret verdi',source=self.source.name,
                     sha=digest,target=4,test_id='sample.count')
        return self.session

    def save(self, state, note, prior='', selected=True):
        return assessment.save(self.session,'',4,[self.row],self.row if selected else None,
                               state,note,self.user,prior)

    def catalog(self):
        return report.load_catalog(self.work,self.snapshot,self.index)

    def test_current_projection_and_exact_recipient_bytes(self):
        self.context()
        old=self.save('requires_clarification','PRIVATE-HISTORY')
        current=self.save('context_documented','Public <current>',old['annotation_id'])
        level=self.save('not_relevant','PRIVATE-DEPOT',selected=False)
        cat=self.catalog()
        rows={r['id']:r for r in cat.rows}
        m=rows['annotation:'+current['annotation_id']]
        self.assertEqual(m['family'],projection.FAMILIES['measurement'])
        self.assertEqual(m['scope_id'],'extract')
        self.assertEqual(m['status_code'],'context_documented')
        self.assertEqual(m['evidence']['structure_assessment']['history_count'],1)
        self.assertNotIn('annotation:'+old['annotation_id'],rows)
        self.assertEqual(projection.summarize(cat.rows),
              dict(level=1,measurement=1,object=0,open=0,done=2,blocked=0))
        from noark5_workflow.reporting.professional_status_v027_a33 import build_status
        from unittest.mock import patch
        with patch('noark5_workflow.reporting.professional_status_v027_a33._checklist_snapshot',
                   return_value=([], 'synthetic-checklist', 0, 0)):
            overall=build_status(self.work,self.snapshot,self.index)['scopes'][0]
        self.assertEqual(overall['structure_assessments'], projection.summarize(cat.rows))
        self.assertEqual(overall['finding_count'],10)
        self.assertEqual(overall['direct_reviewed_count'],0)
        ledger=self.report.with_name('depot_annotations.json')
        original=ledger.read_bytes()
        p=self.prepare(ks=(m['id'],),depot=('annotation:'+level['annotation_id'],))
        html=(p.folder/'ks-faglige-vurderinger.html').read_text(encoding='utf-8')
        self.assertIn('Public &lt;current&gt;',html)
        self.assertIn('Lagret måleverdi: 12',html)
        self.assertIn(self.row.sha,html)
        every=''.join((p.folder/f).read_text(encoding='utf-8-sig') for f in p.files)
        self.assertNotIn('PRIVATE-HISTORY',every)
        self.assertNotIn('PRIVATE-DEPOT',every)
        before={f:(p.folder/f).read_bytes() for f in p.files}
        target=p.publish()
        self.assertEqual(before,{f:(target/f).read_bytes() for f in p.files})
        self.assertEqual(ledger.read_bytes(),original)
        self.assertEqual(len(load_depot_annotations(self.report)['annotations']),3)

    def test_no_remark_is_direct_frozen_structure_not_ks(self):
        self.context()
        event=self.save(assessment.NO_REMARK,'',selected=False)
        key='annotation:'+event['annotation_id']
        cat=self.catalog()
        row=next(r for r in cat.rows if r['id']==key)
        self.assertFalse(row['blocked'])
        self.assertEqual(row['status_code'],assessment.NO_REMARK)
        self.assertEqual(projection.summarize(cat.rows)['done'],1)
        p=self.prepare('depot',depot=(key,))
        html=(p.folder/'depot-faglige-vurderinger.html').read_text(encoding='utf-8')
        self.assertIn('Vurdert – ingen merknad',html)
        self.assertIn('Ingen merknad.',html)
        self.assertNotIn('Vurdert – ingen merknad',(self.prepare(ks=(),depot=(key,)).folder/'ks-faglige-vurderinger.html').read_text(encoding='utf-8'))
        before={f:(p.folder/f).read_bytes() for f in p.files}
        target=p.publish()
        self.assertEqual(before,{f:(target/f).read_bytes() for f in p.files})

    def test_source_revision_invalidates_frozen_and_blocks_latest(self):
        self.context()
        old=self.save('context_documented','old')
        current=self.save('follow_up','latest',old['annotation_id'])
        ident='annotation:'+current['annotation_id']
        p=self.prepare(ks=(ident,))
        self.source.write_text('changed',encoding='utf-8')
        with self.assertRaises(ValueError):p.publish()
        self.assertFalse(p.target.exists())
        rows=[r for r in self.catalog().rows if r['id']==ident]
        self.assertEqual(len(rows),1)
        self.assertTrue(rows[0]['blocked'])
        self.assertEqual(projection.summarize(rows)['blocked'],1)
        self.assertFalse(any(r['id']=='annotation:'+old['annotation_id'] for r in self.catalog().rows))

    def test_new_review_invalidates_frozen_preview(self):
        self.context()
        old=self.save('requires_clarification','old')
        p=self.prepare(ks=('annotation:'+old['annotation_id'],))
        self.save('context_documented','updated',old['annotation_id'])
        with self.assertRaises(ValueError):p.publish()
        self.assertFalse(p.target.exists())

    def test_exact_legacy_object_attestation_and_scope(self):
        # Synthetic standalone projection, no access to original XML.
        digest='a'*64
        model={'archive_parts':[{'archive_part':{'system_id':'A'}}],
               'delivery_validation':{'version':'5.0','complete':True,'source_sha256':digest}}
        record={'annotation_type':'question','target':{'view_id':'analysis','target_type':'noark5_object_property',
                'target_id':'analysis-a5:'+json.dumps([digest,1,'mappe'],separators=(',',':'))+':property:"tittel"'},
                'assessment':{'model':projection.OBJECT_MODEL,'version':'5.0','property':'tittel',
                'source_sha256':digest,'status':'requires_clarification'}}
        self.assertEqual(projection._verify(record,model,{},None)[1],'unassigned')
        record['assessment']['part']='A'
        self.assertEqual(projection._verify(record,model,{},None)[1],'part:A')
        record['assessment']['part']='B'
        with self.assertRaises(ValueError):projection._verify(record,model,{},None)
        model['delivery_validation']['source_sha256']='b'*64
        with self.assertRaises(ValueError):projection._verify(record,model,{},None)

    def test_ambiguous_scope_never_resolves_to_extract(self):
        model={'archive_parts':[{'archive_part':{'system_id':'A'}}]*2}
        with self.assertRaises(ValueError):projection._scope('A',model)
        self.assertEqual(projection._scope('',model),'extract')


@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
class ButtonRoles(unittest.TestCase):
    def test_roles_do_not_change_behavior(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication, QPushButton
        from gui_qt.action_priority_v031_a20 import emphasize
        app=QApplication.instance() or QApplication([])
        b=QPushButton('Neste')
        b.setDisabled(True);b.setAutoDefault(False)
        emphasize(b,'primary')
        self.assertFalse(b.isEnabled())
        self.assertFalse(b.autoDefault())
        self.assertEqual(b.property('dwmActionPriority'),'primary')
        self.assertIn(':enabled',b.styleSheet())
