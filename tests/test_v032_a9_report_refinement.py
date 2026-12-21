"""a9: presentation changes do not rewrite source registers."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from lxml import html
from noark5_workflow.reporting import report_composition_v032_a8 as composition
from noark5_workflow.reporting.report_presentation_v032_a7 import enhance_main, status_label
import test_v030_a23_report_process as fixture
import test_v032_a7_report_integrity as prior

class ReportRefinementTests(TestCase):
    setUp=fixture.ProcessTests.setUp
    prepare=fixture.ProcessTests.prepare
    note=fixture.ProcessTests.note
    check_links=prior.FinalReportTests.check_links

    def test_lego_details_both_recipients_and_mandatory_register(self):
        for scope in ('ks','depot'):
            full=self.prepare(scope,system_description='Synthetic generic',detail_modules=composition.DETAIL_MODULES)
            self.addCleanup(full.close)
            subset=self.prepare(scope,system_description='Synthetic generic',detail_modules=())
            self.addCleanup(subset.close)
            root=subset.folder
            self.check_links(subset)
            m=json.loads((root/'evidensmanifest.json').read_text())
            self.assertEqual(m['report_modules']['detail_selected'],[])
            text=(root/(scope+'-rapport-utkast.html')).read_text()
            self.assertNotIn('Synthetic generic',text)
            self.assertNotIn(scope+'-vedlegg-d-perioder.html',subset.files)
            for suffix in ('-funn.csv','-funn.jsonl','-faglige-vurderinger.jsonl'):
                self.assertEqual((root/(scope+suffix)).read_bytes(),(full.folder/(scope+suffix)).read_bytes())
            self.assertIn('Samlet faglig vurdering av uttrekket',text)
            self.assertIn('Komplett funnregister',text)
            self.assertIn('Faglige restpunkter',text)

    def test_restpoints_and_exact_populations(self):
        with TemporaryDirectory() as t:
            root=Path(t);rows=[]
            for n,(value,selected) in enumerate((('Synthetic A',True),('Synthetic B',False))):
                lines=[10+n*10,11+n*10]
                rows.append(dict(source='Arkade 5',test_id='N5.22',message=f'Journalstatus: {value} - Antall: 2',
                     file='arkivstruktur.xml',severity='ERROR',lines=lines,professional_status='Ikke vurdert'))
                for line in lines:
                    rows.append(dict(source='DWM avleveringskontroll',test_id='DWM-AVLEVERING-M053',
                       metadata_id='M053',value=value,delivery_value=False,severity='ERROR',file='arkivstruktur.xml',
                       noark_version='5.0',lines=[line],review_group_id='g' if selected else '',
                       professional_status='context_documented' if selected else 'Ikke vurdert',
                       review_selected_for_report=selected))
            rows.append(dict(source='DWM',test_id='info',severity='INFORMATION',professional_status='Ikke vurdert',requires_review=False))
            (root/'ks-faglige-vurderinger.jsonl').write_text('')
            (root/'ks-funn.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
            data=composition.report_counts(root,'ks')
            self.assertEqual(sum(data['rest'].values()),4)
            self.assertEqual(data['information'],1)
            self.assertEqual(len(data['matches']),2)
            self.assertEqual(len(data['suggestions']),1)
            ref=data['suggestions'][0][3]
            result=composition.restpoint_html(data,'ks',10,{ref:'group-anchor'})
            self.assertIn('href="#group-anchor"',result)
            self.assertIn('Til samlet vurdering',result)

    def test_numbered_hierarchy_and_status(self):
        result=enhance_main('<html><head></head><body><h2>Rapportmottaker og avsender</h2><div class="dwm-toc-marker"></div><h2>One</h2><h3>Sub</h3><h2>Two</h2></body></html>','ks',())
        doc=html.fromstring(result)
        self.assertEqual([h.text_content() for h in doc.xpath('//h2|//h3')],['Rapportmottaker og avsender','1. One','1.1 Sub','2. Two'])
        for link in doc.xpath('//a[starts-with(@href,"#")]'):
            self.assertEqual(len(doc.xpath('//*[@id=$id]',id=link.get('href')[1:])),1)
        self.assertEqual(result.count('<b>Datagrunnlag:</b>'),1)
        for target in ('ks-funn.csv','ks-funn.jsonl','evidensmanifest.json'):
            self.assertEqual(len(doc.xpath('//a[@href=$target]',target=target)),1)
        self.assertEqual(status_label('error'),'FEIL')
        self.assertEqual(status_label('INFORMATION'),'INFORMASJON')


    def test_partial_registration_and_unknown_volume(self):
        from noark5_workflow.reporting.report_package_a16 import _yearly_section
        from noark5_workflow.reporting.yearly_volume_a16 import METRICS
        a={'archive_part':{'system_id':'synthetic-a'},'yearly_volume':{m:{'2000':2} for m in METRICS}}
        b={'archive_part':{'system_id':'synthetic-b'},'yearly_volume':{m:{'2000':1} for m in METRICS}}
        a['yearly_volume']['registration']={'2000':2}
        text=_yearly_section(None,{'archive_parts':[a,b]})
        self.assertIn('delvis dokumentert (1 av 2 arkivdeler)',text)
        self.assertIn('ingen samlet registreringsserie beregnet',text)

    def test_native_report_splitter(self):
        import importlib.util
        if importlib.util.find_spec('PySide6') is None:self.skipTest('native Qt required')
        import subprocess,os,sys
        with TemporaryDirectory() as tmp:
            result=subprocess.run([sys.executable,'-c',"""
from pathlib import Path
import sys
from PySide6.QtCore import QSettings,Qt
from PySide6.QtWidgets import QApplication
from gui_qt.report_process_v030_a23 import FrozenReportDialog
app=QApplication([])
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,sys.argv[1])
work=Path(sys.argv[1])
d=FrozenReportDialog(None,work,{}, {},None,{},last_folder=work)
d.show();app.processEvents()
assert d.split.orientation()==Qt.Orientation.Vertical
assert d.parameter_area.isVisible() and d.parameter_area.maximumHeight()>420
assert len(d.split.sizes())==2
d.split.moveSplitter(round(d.split.height()*.4),1);app.processEvents()
fraction=d._parameter_fraction
assert 0<fraction<1
d.parameter_toggle.setChecked(False);app.processEvents()
assert d.parameter_area.isHidden()
d.parameter_toggle.setChecked(True);app.processEvents()
assert d.parameter_area.isVisible()
assert abs(d._parameter_fraction-fraction)<.05
d.reject()
""",tmp],cwd=Path(__file__).resolve().parents[1],env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
