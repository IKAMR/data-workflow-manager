"""Synthetic delivery/profile/ownership regressions, without personal data."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from importlib.util import find_spec
from types import SimpleNamespace
from hashlib import sha256
import json
import os
import subprocess
import sys

from app import report_context_v032_a21 as ctx
from app import user_profile
from app import reusable_profiles_v032_a11 as portable
from noark5_workflow.reporting import report_process_v030_a23 as core
from noark5_workflow.reporting import professional_report_v027_a32 as professional
from gui_qt.dialog_ownership_v032_a21 import centered_frame
import test_v030_a23_report_process as fixture


class ContextTests(TestCase):
    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve(strict=True)
        self.work=self.root/'repository_operations'/'dwm'/'a01'
        self.work.mkdir(parents=True)
        self.path=self.work/ctx.METADATA_REL
        self.path.parent.mkdir()
        self.snapshot={'work_identity':{'job_id':'SYN-1','job_uid':'synthetic'},
                       'reported_identity':{'archive_creators_from_canonical':['Canonical creator'],
                                            'archive_owner_from_canonical':'Canonical owner'}}
        (self.work/'job.json').write_text(json.dumps({'job':{'source_root':str(self.root/'source'),
                                                            'output_root':str(self.work)}}),encoding='utf-8')

    def write(self,current,imports=(),**extra):
        data=dict(file_type='dwm-depot-metadata',format_version=3,job_id='SYN-1',
                  current=current,source_imports=list(imports),**extra)
        self.path.write_text(json.dumps(data),encoding='utf-8')
        return ctx.read_delivery_context(self.work,self.snapshot)

    def test_current_delivery_takes_precedence_and_is_read_only(self):
        r=self.write(dict(archive_creators='Local creator',owner_org='Local owner',recipient='Local depot',
                          system='Synthetic system',system_version='42',delivery_information='Local history'),
                     [{'kind':'dias-mets','fields':{'owner_org':'Old owner'}}])
        self.assertEqual((r['archive_creator'],r['archive_owner'],r['depot'],r['system_name'],r['system_version'],r['local_history']),
                         ('Local creator','Local owner','Local depot','Synthetic system','42','Local history'))
        self.assertEqual(r['sha256'],sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual(ctx.read_delivery_context(self.work,self.snapshot),r)

    def test_missing_and_foreign_metadata_not_guessed(self):
        self.assertEqual(ctx.read_delivery_context(self.work,self.snapshot)['archive_creator'],'Canonical creator')
        r=self.write({'owner_org':'Foreign'},job_uid='other')
        self.assertEqual(r['archive_owner'],'Canonical owner')
        self.assertFalse(r['sha256']);self.assertTrue(r['warning'])
        r=self.write({'producer_org':'Producer','creator_org':'Metadata generator'})
        self.assertEqual(r['archive_creator'],'Canonical creator')
        self.snapshot['reported_identity']={}
        r=self.write({'producer_org':'Producer','creator_org':'Metadata generator'})
        self.assertEqual(r['archive_creator'],'')
        r=self.write({'archivist_org':'Archive-responsible organization'})
        self.assertEqual(r['archive_creator'],'Archive-responsible organization')
        self.assertIn('kontroller rollen',r['warning'])

    def test_imports_unique_and_conflicting(self):
        def imported(owner):return {'kind':'dias-mets','fields':{'owner_org':owner,'system':'A'}}
        r=self.write({},[imported('Owner'),imported('Owner')])
        self.assertEqual(r['archive_owner'],'Owner')
        r=self.write({},[imported('Owner'),imported('Other')])
        self.assertEqual(r['archive_owner'],'Canonical owner')
        self.assertTrue(r['warning'])
        self.assertEqual(r['system_name'],'A')

    def test_existing_user_profile_id_preserved_and_local_organization(self):
        path=self.root/'user-profile.json'
        first=user_profile.save_user_profile('Synthetic reviewer','reviewer','reviewer@example.invalid',path=path)
        self.assertFalse(first.organization_complete)
        second=user_profile.save_user_profile('Synthetic reviewer','reviewer','reviewer@example.invalid',path=path,
                                               organization='Synthetic depot',organization_short_name='SD')
        third=user_profile.save_user_profile('Updated reviewer','reviewer','reviewer@example.invalid',path=path)
        self.assertEqual(first.user_id,second.user_id)
        self.assertEqual(second.user_id,third.user_id)
        self.assertEqual(third,user_profile.load_user_profile(path))
        self.assertTrue(third.organization_complete)
        self.assertEqual(third.organization_short_name,'SD')
        with self.assertRaises(ValueError):
            user_profile.save_user_profile('Synthetic reviewer','reviewer','reviewer@example.invalid',path=path,
                                           organization='Other',organization_short_name='')

    def test_depot_conflict_and_explicit_short_name(self):
        u=SimpleNamespace(organization='Synthetic depot',organization_short_name='SD')
        p=SimpleNamespace(organization_name='Synthetic depot')
        self.assertEqual(ctx.depot_context({'depot':'SD'},u,p),'SD')
        self.assertEqual(ctx.depot_disagreements({'depot':'SD'},u,p,'Synthetic depot'),[])
        self.assertEqual(ctx.depot_context({},u,p),'Synthetic depot')
        self.assertEqual(len(ctx.depot_disagreements({'depot':'Other'},u,p,'Other')),2)

    def test_register_import_and_unique_matching(self):
        row=portable.envelope('system','42',dict(name='System X',vendor='Vendor',description='General description'))
        path=self.root/'register.json'
        def register(rows):
            path.write_text(json.dumps({'model':ctx.REGISTER_MODEL,'profiles':rows}),encoding='utf-8')
            return ctx.load_system_register(path)
        profiles=register([row])
        self.assertEqual(ctx.select_system_profile(profiles,system_id='42',system_name='System X'),'42')
        self.assertEqual(ctx.select_system_profile(profiles,system_name='system x'),'42')
        self.assertIsNone(ctx.select_system_profile(profiles,system_name='System'))
        self.assertIsNone(ctx.select_system_profile(dict(profiles,other=profiles['42']),system_name='System X'))
        with self.assertRaises(ValueError):register([row,row])

    def test_report_target_creates_only_canonical_sibling(self):
        base=self.root/'repository_operations'/'report'
        self.assertEqual(core.report_target_suggestion(self.work),base)
        self.assertFalse(base.exists())
        self.assertEqual(core.ensure_report_target_parent(self.work,base/'test-package'),base/'test-package')
        self.assertTrue(base.is_dir())
        with self.assertRaises(Exception):core.ensure_report_target_parent(self.work,self.work/'test-package')
        with self.assertRaises(ValueError):core.ensure_report_target_parent(self.work,self.root/'missing'/'test-package')
        self.assertFalse((self.root/'missing').exists())

    def test_report_target_accepts_equivalent_parent_spelling(self):
        canonical=self.root/'repository_operations'/'report'
        alias=self.work.parent/'..'/'report'
        self.assertNotEqual(alias,canonical)
        self.assertFalse(canonical.exists())
        actual=core.ensure_report_target_parent(self.work,alias/'test-package')
        self.assertEqual(actual,canonical/'test-package')
        self.assertTrue(canonical.is_dir())

    def test_centering_and_negative_monitor(self):
        self.assertEqual(centered_frame((-1800,100,900,600),(-1920,0,1920,1080),(400,200)),(-1550,300))
        self.assertEqual(centered_frame((-1900,0,80,60),(-1920,0,1920,1080),(400,200)),(-1920,0))


class FrozenContextTests(TestCase):
    setUp=fixture.ProcessTests.setUp

    def test_delivery_revision_frozen_through_export(self):
        path=self.work/ctx.METADATA_REL
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({'file_type':'dwm-depot-metadata','format_version':3,
            'job_id':self.snapshot['work_identity']['job_id'],'current':{'owner_org':'Synthetic owner'}}),encoding='utf-8')
        r=ctx.read_delivery_context(self.work,self.snapshot)
        c=professional.load_catalog(self.work,self.snapshot,self.index)
        sel=professional.Selection(c.revision,report=())
        p=core.prepare_report(self.work,self.snapshot,self.index,self.f.target,selection=sel,
                              archive_owner=r['archive_owner'],system_version='42',delivery_metadata_sha256=r['sha256'])
        self.addCleanup(p.close)
        manifest=json.loads((p.folder/'evidensmanifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['report_delivery_metadata_sha256'],r['sha256'])
        self.assertEqual(manifest['report_system_version'],'42')
        p.verify()
        path.write_text('{}',encoding='utf-8')
        with self.assertRaises(ValueError):p.publish()
        self.assertFalse(p.target.exists())


@skipUnless(find_spec('PySide6'),'Native Qt not installed')
class DialogOwnershipTests(TestCase):
    def test_nested_modal_and_nonmodal_policy(self):
        script=r"""
from PySide6.QtWidgets import QApplication, QWidget, QDialog, QMessageBox
from PySide6.QtCore import Qt, QTimer
from gui_qt.dialog_ownership_v032_a21 import install_dialog_ownership
app=QApplication([])
install_dialog_ownership(app)
parent=QWidget();parent.resize(500,350);parent.move(100,100);parent.show()
app.processEvents()
results=[]
child=QDialog(parent);child.resize(260,150)
def nested():
    msg=QMessageBox(child);msg.setText('Synthetic')
    def check():
        ref=getattr(msg,'_dwm_a21_owner',lambda:None)
        results.append(ref() is child)
        results.append(not bool(msg.windowFlags() & Qt.WindowType.WindowStaysOnTopHint))
        msg.accept()
    QTimer.singleShot(80,check);msg.exec();child.accept()
QTimer.singleShot(80,nested);child.exec()
tool=QDialog(parent);tool.show();app.processEvents()
results.append(not hasattr(tool,'_dwm_a21_owner'))
assert all(results),results
"""
        env=dict(os.environ,QT_QPA_PLATFORM='offscreen')
        subprocess.run([sys.executable,'-c',script],env=env,check=True,timeout=20)
