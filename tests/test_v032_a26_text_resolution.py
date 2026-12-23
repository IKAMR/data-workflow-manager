"""Rule-based standard text; actual frozen report and historical compatibility."""
from copy import deepcopy
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless
import json

from app import report_text_resources_v032_a25 as texts
from app import report_text_resolution_v032_a26 as res
from app import reusable_profiles_v032_a11 as profiles
from noark5_workflow.reporting import professional_report_v027_a32 as professional
from noark5_workflow.reporting import report_process_v030_a23 as process
import test_v032_a20_content_reports as unified
from test_v032_a25_text_resources import sample

WHEN='2026-12-23T09:10:11+01:00'
ACTORS=dict(archive_creator='Synthetic creator',archive_owner='Synthetic owner',
            depot='Synthetic depot',reviewer='Synthetic reviewer')


def rule(field,operator,value=''):
    return dict(field=field,operator=operator,value=value)


def ctx(**kw):
    args=dict(actors=ACTORS,system_name='Synthetic <System>',system_vendor='Synthetic supplier',
              system_version='',target_name='SYNTHETIC-REPORT',generated_at=WHEN,
              catalog_revision='a'*64,delivery_metadata_sha256='')
    args.update(kw)
    return res.context({'work_identity':{'job_id':'SYNTHETIC-JOB','job_name':'Synthetic archive'},
                        'dwm_technical':{'status':'error'}},
                       {'job_uid':'synthetic-uid','depot_sha256':'b'*64},**args)


class ResolutionTests(TestCase):
    def test_allowlist_and_single_pass(self):
        row=sample('{{system_name}} / {{report_date}} / {{report_id}} / {{technical_status}}')
        p=res.proposals([row],ctx(system_name='{{archive_owner}}'))[0]
        self.assertEqual(p['suggested_text'],'{{archive_owner}} / 2026-12-23 / SYNTHETIC-REPORT / error')
        self.assertEqual(p['fields']['system_name']['source'],res.SOURCES['system_name'])
        self.assertEqual(p['sha256'],texts.digest(row))
        self.assertNotIn('archive_owner',p['fields'])
        with self.assertRaises(ValueError):sample('{{unknown_field}}')
        with self.assertRaises(ValueError):sample('x',rule=rule('system_name','eval','abc'))
        with self.assertRaises(ValueError):sample('x',rule=rule('unknown_field','present'))
        with self.assertRaises(ValueError):sample('x',rule=rule('system_name','missing','abc'))
        with self.assertRaises(ValueError):ctx(generated_at='2026-12-23T09:10:11')

    def test_rule_outcomes_and_missing(self):
        for field,op,value,expected in [
            ('system_name','equals','Synthetic <System>','match'),
            ('system_name','equals','synthetic <System>','no_match'),
            ('system_name','not_equals','other','match'),
            ('system_version','equals','9','unknown'),
            ('system_version','not_equals','9','unknown'),
            ('system_version','missing','','match'),
            ('system_version','present','','no_match')]:
            with self.subTest(op=op,value=value):
                p=res.proposals([sample('Literal synthetic text',rule=rule(field,op,value))],ctx())[0]
                self.assertEqual(p['rule_result'],expected)
                self.assertEqual(p['suggested_text'] is not None,expected=='match')
        p=res.proposals([sample('Version {{system_version}}')],ctx())[0]
        self.assertEqual(p['missing_fields'],['system_version'])
        self.assertIsNone(p['suggested_text'])
        with self.assertRaises(ValueError):res.decision(p,'include','Manual replacement')
        self.assertEqual(res.decision(p,'omit')['action'],'omit')

    def test_confirm_exact_edit_and_reject_stale(self):
        row=sample('System: {{system_name}}')
        p=res.proposals([row],ctx())[0]
        d=res.decision(p,'include','Reviewed synthetic text')
        frozen,items=res.resolve([row],ctx(),[d])
        self.assertEqual(frozen,[])
        self.assertEqual(items[0]['decision']['text'],'Reviewed synthetic text')
        self.assertEqual(items[0]['proposal']['suggested_text'],'System: Synthetic <System>')
        with self.assertRaisesRegex(ValueError,'endret'):
            res.resolve([row],ctx(system_name='Different'),[d])
        with self.assertRaisesRegex(ValueError,'endret'):
            res.resolve([row],ctx(target_name='Different report'),[d])
        with self.assertRaises(ValueError):res.resolve([row],ctx(),[])
        d['text']='Changed after confirmation'
        with self.assertRaises(ValueError):res.resolve([row],ctx(),[d])

    def test_omitted_minimal_and_duplicate_selection(self):
        r=sample('PRIVATE SYNTHETIC {{system_name}}')
        p=res.proposals([r],ctx())[0]
        _,items=res.resolve([r],ctx(),[res.decision(p,'omit')])
        self.assertNotIn('PRIVATE SYNTHETIC',json.dumps(items))
        self.assertNotIn('Synthetic <System>',json.dumps(items))
        self.assertEqual(items[0]['omitted']['resource_id'],r['data']['resource_id'])
        with self.assertRaises(ValueError):res.proposals([r,r],ctx())

    def test_portable_rules_and_revision(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);store=texts.TextResources(root/'texts')
            old=sample();store.save(old)
            new=store.revise(old,label='Synthetic',owner='Synthetic',body='{{system_name}}',
                category='system',language='nb-NO',module='R05',rule=rule('system_name','present'))
            self.assertNotIn('rule',store.list()[0][texts.key(old)]['data'])
            path=root/'profile.json';profiles.write(path,new,texts.KIND)
            self.assertEqual(profiles.read(path,texts.KIND),new)
            self.assertEqual(new['data']['revision'],2)
            self.assertEqual(texts.freeze([old])[0]['resource'],old)


class ReportResolutionTests(TestCase):
    setUp=unified.UnifiedTests.setUp
    prepare=unified.UnifiedTests.prepare

    def proposals(self,rows,system_name='Synthetic <System>'):
        cat=professional.load_catalog(self.work,self.snapshot,self.index)
        c=res.context(self.snapshot,self.index,actors=ACTORS,system_name=system_name,
            system_vendor='',system_version='',target_name=self.f.target.name,
            generated_at=WHEN,catalog_revision=cat.revision,delivery_metadata_sha256='')
        return res.proposals(rows,c)

    def test_backend_rejects_stale_and_unconfirmed_before_stage(self):
        row=sample('System: {{system_name}}')
        d=res.decision(self.proposals([row])[0],'include','Test')
        for opts in ({},{'text_decisions':[d],'system_name':'Changed'}):
            with self.assertRaises(ValueError):
                self.prepare(text_resources=[row],report_created_at=WHEN,**opts)
            self.assertFalse(self.f.target.exists())
            self.assertFalse(any(self.f.target.parent.glob('.dwm-a23-private-*')))

    @skipUnless(all(find_spec(n) for n in ('pypdf','docx','lxml','reportlab')), 'document dependencies')
    def test_actual_report_formats_and_frozen_manifest(self):
        from pypdf import PdfReader
        from docx import Document
        rows=[sample('System: {{system_name}}',rule=rule('system_name','present')),
              sample('STATIC-SYNTHETIC'),
              sample('OMITTED-SYNTHETIC {{system_version}}')]
        proposals=self.proposals(rows)
        decisions=[res.decision(proposals[0],'include','REVIEWED-SYNTHETIC <literal> & text'),
                   res.decision(proposals[1],'omit')]
        p=self.prepare(text_resources=rows,text_decisions=decisions,report_created_at=WHEN,
                       system_name='Synthetic <System>',formats=('pdf','docx'))
        m=json.loads((p.folder/'evidensmanifest.json').read_text(encoding='utf-8'))
        self.assertEqual(m['report_identity']['generated_at'],WHEN)
        items=m['report_text_resolution']
        self.assertEqual(items[0]['proposal']['suggested_text'],'System: Synthetic <System>')
        self.assertEqual(items[0]['decision'],decisions[0])
        self.assertIn('omitted',items[1])
        self.assertNotIn('OMITTED-SYNTHETIC',json.dumps(m))
        main=(p.folder/p.entry).read_text(encoding='utf-8')
        self.assertIn('REVIEWED-SYNTHETIC &lt;literal&gt; &amp; text',main)
        self.assertIn('STATIC-SYNTHETIC',main)
        self.assertNotIn('OMITTED-SYNTHETIC',main)
        self.assertNotIn('{{system_name}}',main)
        pdf='\n'.join(page.extract_text() for page in PdfReader(p.folder/'faglig-rapport-utkast.pdf').pages)
        word='\n'.join(par.text for par in Document(p.folder/'faglig-rapport-utkast.docx').paragraphs)
        for content in (pdf,word):
            self.assertIn('REVIEWED-SYNTHETIC',content)
            self.assertIn('STATIC-SYNTHETIC',content)
            self.assertNotIn('OMITTED-SYNTHETIC',content)
        p.verify()
        changed=deepcopy(items);changed[0]['decision']['text']='Changed'
        with self.assertRaises(ValueError):res.verify_resolved(changed,m['report_text_resources'],m)
        changed=deepcopy(items);changed[0]['proposal']['binding']['report_id']='Changed'
        with self.assertRaises(ValueError):res.verify_resolved(changed,m['report_text_resources'],m)
        changed=deepcopy(items);changed[1]['omitted']['rule_result']='match' if items[1]['omitted']['rule_result']!='match' else 'unknown'
        with self.assertRaises(ValueError):res.verify_resolved(changed,m['report_text_resources'],m)


@skipUnless(find_spec('PySide6'),'Native Qt not installed')
class ProposalDialogTests(TestCase):
    def test_rule_editor_and_explicit_choices(self):
        import os,sys,subprocess
        script=r"""
from PySide6.QtWidgets import QApplication,QWidget,QPushButton,QDialog
from gui_qt.report_text_resources_v032_a25 import TextEditor
from gui_qt.report_text_resolution_v032_a26 import ProposalDialog
from app import report_text_resolution_v032_a26 as res
from app import report_text_resources_v032_a25 as texts
app=QApplication([])
parent=QWidget()
editor=TextEditor(parent,'Synthetic')
editor.title.setText('Synthetic')
editor.body.setPlainText('System {{system_name}}')
editor.rule_field.setCurrentText('system_name')
editor.rule_op.setCurrentIndex(editor.rule_op.findData('present'))
row=texts.make(**editor.values())
assert row['data']['rule']=={'field':'system_name','operator':'present','value':''}
args=dict(actors={'archive_creator':'','archive_owner':'','depot':'','reviewer':''},
          system_name='Synthetic',system_vendor='',system_version='',target_name='SYNTHETIC',
          generated_at='2026-12-23T09:10:11+01:00',catalog_revision='a'*64,delivery_metadata_sha256='')
index={'job_uid':'synthetic','depot_sha256':'b'*64}
proposal=res.proposals([row],res.context({},index,**args))[0]
def button(dialog,label):
    return next(b for b in dialog.findChildren(QPushButton) if b.text()==label)
dialog=ProposalDialog(parent,proposal,1,1)
assert dialog.parent() is parent
assert dialog.result_decision is None
dialog.body.setPlainText('Edited')
button(dialog,'Bekreft og ta med').click()
assert dialog.result()==QDialog.DialogCode.Accepted
assert dialog.result_decision==res.decision(proposal,'include','Edited')
args['system_name']=''
unresolved=res.proposals([row],res.context({},index,**args))[0]
dialog=ProposalDialog(parent,unresolved,1,1)
assert not button(dialog,'Bekreft og ta med').isEnabled()
button(dialog,'Utelat teksten').click()
assert dialog.result_decision==res.decision(unresolved,'omit')
dialog=ProposalDialog(parent,proposal,1,1)
button(dialog,'Avbryt rapportgenerering').click()
assert dialog.result()==QDialog.DialogCode.Rejected and dialog.result_decision is None
"""
        subprocess.run([sys.executable,'-c',script],env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),
                       check=True,timeout=25)
