"""Profile-bound layouts, actual reordered reports and draft letter templates."""
from copy import deepcopy
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,skipUnless
import json

from app import report_layout_v032_a27 as layout
from app import report_profiles_v032_a12 as rp
from app import reusable_profiles_v032_a11 as profiles
from app import report_text_resources_v032_a25 as texts
from app.depot_profiles_v022_a1 import new_profile
from test_v032_a25_text_resources import sample
import test_v032_a20_content_reports as unified
import test_v032_a26_text_resolution as a26


def row(label,module,body):
    return texts.make(label,owner='Synthetic depot',body=body,module=module)


class LayoutTests(TestCase):
    def test_legacy_standard_variant_unchanged_and_invalid_layout_rejected(self):
        for level in rp.LEVELS:
            saved=rp.defaults(level)
            self.assertNotIn('layout',saved)
            self.assertEqual(rp.validate_variant(saved),saved)
        base=layout.defaults()
        for change in ({'order':['R17']},{'order':list(layout.GROUPS)+['R17']},
                       {'template':'approved'},{'template':[]},{'texts':[{'resource_id':'x'}]},
                       {'job_id':'private'}):
            with self.subTest(change=change),self.assertRaises(ValueError):
                layout.validate(dict(base,**change))

    def test_profile_resource_exact_portability_and_missing(self):
        r=sample();ref=layout.reference(r)
        config=dict(layout.defaults(),texts=[ref],template='letter',order=list(reversed(layout.GROUPS)))
        v=rp.validate_variant(dict(rp.defaults('medium'),layout=config))
        with TemporaryDirectory() as tmp:
            root=Path(tmp); store=texts.TextResources(root/'texts')
            store.save(r)
            newer=store.revise(r,label='Synthetic v2',owner='Synthetic',body='Changed',
                               module='R05',category='system',language='nb-NO')
            self.assertEqual(layout.load_references([ref],store),([r],[]))
            self.assertNotEqual(layout.reference(newer),ref)
            self.assertEqual(layout.load_references([ref],texts.TextResources(root/'other')),([],[ref]))
            wrong=dict(ref,sha256='a'*64)
            self.assertEqual(layout.load_references([wrong],store),([],[wrong]))
            with self.assertRaises(ValueError):layout.validate(dict(config,texts=[ref,layout.reference(newer)]))
            p=replace(new_profile(name='Synthetic depot'),report_variants={'faglig:medium':v})
            path=root/'depot.json'
            env=profiles.envelope('depot',p.profile_name,rp.portable(p,path=path))
            profiles.write(path,env,'depot')
            imported=rp.import_portable(profiles.read(path,'depot')['data'],path=root/'other-depot.json')
            self.assertEqual(rp.variant(imported,'faglig','medium'),v)
            # Portable named profiles preserve the complete a12 variant too.
            old=profiles.standards()['standard:medium'][1]
            old.update({k:v[k] for k in ('header','sections','detail_modules','formats','pdf_full_findings')})
            custom=profiles.envelope('report','Synthetic custom',dict(old,variant=v))
            profiles.write(root/'report.json',custom,'report')
            self.assertEqual(rp.from_a11(profiles.read(root/'report.json','report')['data']),v)
            with self.assertRaises(ValueError):profiles.report_payload(dict(old,variant=dict(v,header='small')))


class ReportLayoutTests(TestCase):
    setUp=unified.UnifiedTests.setUp
    prepare=unified.UnifiedTests.prepare

    @skipUnless(all(find_spec(n) for n in ('pypdf','docx','lxml','reportlab')), 'document dependencies')
    def test_actual_letter_and_reordered_html_pdf_docx(self):
        from pypdf import PdfReader
        from docx import Document
        from lxml import html
        rows=[row('System text','R05','SYS-SYNTHETIC'),row('Migration text','R08','MIG-SYNTHETIC'),
              row('Second system text','R06','SECOND-SYNTHETIC')]
        cfg=dict(order=list(reversed(layout.GROUPS)),texts=layout.references(rows),template='letter')
        v=rp.validate_variant(dict(rp.defaults('medium'),formats=['pdf','docx'],annexes=['A','C'],
            editable_full_findings=False,pdf_full_findings=False,layout=cfg))
        p=self.prepare(data=v,text_resources=rows)
        m=json.loads((p.folder/'evidensmanifest.json').read_text(encoding='utf-8'))
        self.assertEqual(m['report_layout'],cfg)
        self.assertEqual(m['report_front_page'],'letter')
        self.assertEqual(m['report_profile']['effective']['layout'],cfg)
        doc=html.fromstring((p.folder/p.entry).read_text(encoding='utf-8'))
        body=doc.text_content()
        for a,b in [('Faglig brevutkast','Samlet faglig vurdering av uttrekket'),
                    ('Kildebelegg og integritet','Teknisk valideringsstatus'),
                    ('Teknisk valideringsstatus','Komplett funnstatus'),
                    ('MIG-SYNTHETIC','SYS-SYNTHETIC'),('SYS-SYNTHETIC','SECOND-SYNTHETIC')]:
            self.assertLess(body.index(a),body.index(b))
        self.assertIn('Rapportidentitet og aktører',body)
        self.assertTrue(any('faglig-funn.csv' in x for x in doc.xpath('//a/@href')))
        reader=PdfReader(p.folder/'faglig-rapport-utkast.pdf')
        first=reader.pages[0].extract_text()
        self.assertIn('Faglig brevutkast',first);self.assertIn('UTKAST',first)
        self.assertNotIn('SYS-SYNTHETIC',first)
        pdf='\n'.join(page.extract_text() for page in reader.pages[1:])
        word='\n'.join(par.text for par in Document(p.folder/'faglig-rapport-utkast.docx').paragraphs)
        for content in (pdf,word):
            self.assertLess(content.index('MIG-SYNTHETIC'),content.index('SYS-SYNTHETIC'))
            self.assertLess(content.index('SYS-SYNTHETIC'),content.index('SECOND-SYNTHETIC'))
        p.verify()
        altered=deepcopy(m);altered['report_layout']['order'].reverse()
        with self.assertRaises(ValueError):layout.verify_manifest(altered)
        self.assertIn('faglig-vedlegg-a-uttrekk.html',p.files)
        self.assertIn('faglig-vedlegg-c-avvik.html',p.files)

    def test_mismatched_reference_and_profile_rejected_before_stage(self):
        r=sample()
        cfg=dict(layout.defaults(),texts=layout.references([r]))
        with self.assertRaisesRegex(ValueError,'tekstrevisjoner'):
            self.prepare(report_layout=cfg)
        self.assertFalse(self.f.target.exists())
        v=rp.validate_variant(dict(rp.defaults('medium'),formats=[],layout=cfg))
        with self.assertRaisesRegex(ValueError,'profilavtrykket'):
            self.prepare(data=v,report_layout=layout.defaults(),text_resources=[r])
        self.assertFalse(self.f.target.exists())


class DynamicLayoutTests(TestCase):
    setUp=a26.ReportResolutionTests.setUp
    prepare=a26.ReportResolutionTests.prepare
    proposals=a26.ReportResolutionTests.proposals

    def test_omitted_and_included_rule_texts_under_layout(self):
        from app import report_text_resolution_v032_a26 as res
        chosen=row('Dynamic','R05','{{system_name}}')
        omitted=row('Omitted','R08','PRIVATE-SYNTHETIC {{system_version}}')
        rows=[chosen,omitted]
        cfg=dict(layout.defaults(),texts=layout.references(rows),order=list(layout.GROUPS))
        proposals=self.proposals(rows)
        p=self.prepare(report_layout=cfg,text_resources=rows,
            text_decisions=[res.decision(proposals[0],'include','CONFIRMED-SYNTHETIC'),
                            res.decision(proposals[1],'omit')],
            report_created_at=a26.WHEN,system_name='Synthetic <System>')
        m=json.loads((p.folder/'evidensmanifest.json').read_text())
        main=(p.folder/p.entry).read_text(encoding='utf-8')
        self.assertIn('CONFIRMED-SYNTHETIC',main)
        self.assertNotIn('PRIVATE-SYNTHETIC',main+json.dumps(m))
        self.assertEqual(m['report_layout']['texts'],cfg['texts'])
        self.assertIn('omitted',m['report_text_resolution'][1]);p.verify()


@skipUnless(find_spec('PySide6'),'Native Qt not installed')
class LayoutDialogTests(TestCase):
    def test_dialog_order_and_template(self):
        import os,sys,subprocess
        script=r"""
from PySide6.QtWidgets import QApplication,QWidget
from gui_qt.report_layout_v032_a27 import LayoutDialog
from app import report_layout_v032_a27 as model
app=QApplication([])
parent=QWidget()
d=LayoutDialog(parent,model.defaults())
assert d.parent() is parent
d.ordered.setChecked(True)
d.chapters.insertItem(0,d.chapters.takeItem(d.chapters.count()-1))
d.template.setCurrentIndex(d.template.findData('letter'))
d.finish()
assert d.data['order'][0]==list(model.GROUPS)[-1]
assert d.data['template']=='letter'
"""
        subprocess.run([sys.executable,'-c',script],check=True,timeout=25,
                       env=dict(os.environ,QT_QPA_PLATFORM='offscreen'))
