"""Reusable report composition and typed configuration exchange (synthetic)."""
import base64
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from importlib.util import find_spec

from app import reusable_profiles_v032_a11 as profiles
import test_v030_a23_report_process as fixture


class ProfileTests(TestCase):
    def test_presets_independent_of_recipient_and_revision(self):
        presets=profiles.standards()
        self.assertEqual(len(presets),3)
        short=presets['standard:short'][1];medium=presets['standard:medium'][1];full=presets['standard:full'][1]
        self.assertLess(len(short['sections']),len(medium['sections']))
        self.assertTrue(full['pdf_full_findings'])
        self.assertFalse(medium['pdf_full_findings'])
        for forbidden in ('recipient','work','selection','local_system_history','folder'):
            self.assertNotIn(forbidden,full)
        short['sections'].clear()
        self.assertTrue(profiles.standards()['standard:short'][1]['sections'])

    def test_portable_custom_logo_and_conflicts(self):
        from PIL import Image
        from io import BytesIO
        with TemporaryDirectory() as td:
            root=Path(td);a=profiles.ReportProfiles(root/'a');b=profiles.ReportProfiles(root/'b')
            data=profiles.standards()['standard:medium'][1]
            logo=BytesIO();Image.new('RGB',(200,50),'navy').save(logo,format='PNG')
            data.update(depot_name='Synthetic depot',logo=base64.b64encode(logo.getvalue()).decode())
            key=a.save('My profile',data)
            with self.assertRaises(FileExistsError):a.save('MY PROFILE',data)
            with self.assertRaises(ValueError):a.save('Kort – standard',data)
            path=root/'portable.json'
            profiles.write(path,profiles.envelope('report','My profile',a.list()[0][key][1]),'report')
            loaded=profiles.read(path,'report');self.assertEqual(b.save(loaded['name'],loaded['data']),key)
            self.assertEqual(a.list(),b.list())
            a.delete(key);self.assertNotIn(key,a.list()[0]);self.assertIn(key,b.list()[0])
            self.assertTrue(profiles.logo_bytes(loaded['data']['logo']))
            with self.assertRaises(ValueError):a.delete('standard:medium')
            with self.assertRaises(ValueError):profiles.read(path,'system')

    def test_invalid_or_job_specific_data_rejected(self):
        data=profiles.standards()['standard:medium'][1]
        for change in ({'sections':['unknown']},{'formats':['pdf','pdf']},{'logo':'../local.jpg'},
                       {'formats':[],'pdf_full_findings':True},{'recipient':'depot'},
                       {'folder':'/work'},{'header':'invalid'}):
            with self.assertRaises(ValueError):profiles.envelope('report','Test',{**data,**change})
        with TemporaryDirectory() as td:
            p=Path(td)/'profile.json';p.write_text('{"model":"unknown"}')
            with self.assertRaises(ValueError):profiles.read(p,'report')
            p.write_bytes(b'x'*(profiles.MAX_BYTES+1))
            with self.assertRaises(ValueError):profiles.read(p,'report')

    def test_system_profile_exchange_excludes_local_history(self):
        with TemporaryDirectory() as td:
            p=Path(td)/'system.json'
            value=profiles.envelope('system','100 Synthetic',dict(description='Generic system',name='Synthetic',vendor='Vendor'))
            profiles.write(p,value,'system')
            self.assertEqual(value,profiles.read(p,'system'))
            with self.assertRaises(ValueError):profiles.envelope('system','Synthetic',{**value['data'],'local_history':'local'})


class FrozenProfileTests(TestCase):
    setUp=fixture.ProcessTests.setUp
    prepare=fixture.ProcessTests.prepare
    def test_preset_modules_frozen_all_recipients(self):
        from PIL import Image
        from io import BytesIO
        logo=BytesIO();Image.new('RGB',(100,30),'navy').save(logo,format='PNG')
        for scope in ('ks','depot','internal'):
            data=profiles.standards()['standard:short'][1]
            data.update(logo=base64.b64encode(logo.getvalue()).decode())
            prepared=self.prepare(scope,sections=data['sections'],detail_modules=data['detail_modules'],
                                  header=data['header'],logo_data=profiles.logo_bytes(data['logo']))
            manifest=json.loads((prepared.folder/'evidensmanifest.json').read_text())
            self.assertEqual(manifest['report_modules']['selected'],sorted(data['sections']))
            self.assertTrue(manifest['depot_logo']['embedded'])
            for r in ('ks','depot') if scope=='internal' else (scope,):
                self.assertIn(r+'-funn.jsonl',prepared.files)
                self.assertNotIn(r+'-vedlegg-b-arkivdeler.html',prepared.files)
            before={rel:(prepared.folder/rel).read_bytes() for rel in prepared.files}
            prepared.verify()
            self.assertEqual(before,{rel:(prepared.folder/rel).read_bytes() for rel in prepared.files})
            prepared.close()

    @skipUnless(find_spec('PySide6'), 'Native Qt required')
    def test_native_profile_application_preserves_job_fields(self):
        import os,subprocess,sys
        with TemporaryDirectory() as td:
            result=subprocess.run([sys.executable,'-c',"""
from pathlib import Path
import sys
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from gui_qt.report_process_v030_a23 import FrozenReportDialog
from app.reusable_profiles_v032_a11 import ReportProfiles
app=QApplication([])
QSettings.setDefaultFormat(QSettings.Format.IniFormat)
QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,sys.argv[1])
root=Path(sys.argv[1])
d=FrozenReportDialog(None,root,{}, {},None,{},last_folder=root)
d.profile_store=ReportProfiles(root/'profiles')
d.archive_creator.setText('Synthetic archive creator')
d.archive_owner.setText('Synthetic archive owner')
d.reviewer.setText('Synthetic reviewer')
d.local_history.setPlainText('Local history')
d.report_profile.setCurrentIndex(d.report_profile.findData('standard:full'))
d.apply_selected_profile()
assert d.pdf.isChecked() and d.word.isChecked() and d.full_findings.isChecked()
assert d.odt.isChecked()==d._libreoffice_available()
assert d.html_format.isChecked() and not d.html_format.isEnabled()
d.show()
app.processEvents()
d.parameter_toggle.setChecked(False)
app.processEvents()
assert all(c.isVisible() for c in (d.html_format,d.pdf,d.word,d.odt))
d.pdf.setChecked(False)
d.word.setChecked(False)
d.odt.setChecked(False)
assert not d.full_findings.isEnabled() and not d.full_findings.isChecked()
assert not d.editable_e.isEnabled() and not d.editable_e.isChecked()
d.parameter_toggle.setChecked(True)
d.apply_selected_profile()
assert d.archive_creator.text()=='Synthetic archive creator' and d.archive_owner.text()=='Synthetic archive owner'
assert d.reviewer.text()=='Synthetic reviewer' and d.local_history.toPlainText()=='Local history'
assert d.folder.text()==str(root)
key=d.profile_store.save('Custom',d.current_report_payload())
d.refresh_report_profiles(key)
d.apply_selected_profile()
assert d.header.currentData()=='full'
d.report_profile.setCurrentIndex(d.report_profile.findData('standard:short'))
d.apply_selected_profile()
assert not d.full_findings.isChecked()
assert d.open_folder.isEnabled() and d.direct_build.isEnabled()
d.reject()
""",td],cwd=Path(__file__).resolve().parents[1],env=dict(os.environ,QT_QPA_PLATFORM='offscreen',XDG_DATA_HOME=td),capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
