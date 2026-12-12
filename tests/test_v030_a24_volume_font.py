"""Synthetic a24 regressions; no real disk mapping or Source modifications."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import unittest

from app.volume_registry_v030_a24 import Registry,Volume
from gui_qt.font_scale_v030_a24 import clamp,scale_size,scale_stylesheet


class RegistryTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.disk=self.root/'disk';self.disk.mkdir()
        self.other=self.root/'other';self.other.mkdir()
        self.delivery=self.disk/'delivery';self.delivery.mkdir()
        (self.delivery/'sample.bin').write_bytes(b'synthetic')
        self.registry=Registry(self.root/'registry'/'database.sqlite')
        self.volume=Volume(str(self.disk),'client-a','guid:client-a:volume','1234','Sample','NTFS',1024,512,'available','fixed')

    def test_letter_not_authority_and_disconnected(self):
        vid=self.registry.observe(self.volume)
        self.assertEqual(self.registry.observe(replace(self.volume,root=str(self.other))),vid)
        self.assertIsNone(self.registry.observe(replace(self.volume,status='unavailable')))
        self.assertEqual(next(r['status'] for r in self.registry.mounts() if r['root']==str(self.disk)),'unavailable')
        different=replace(self.volume,identity='guid:client-a:other')
        self.assertNotEqual(self.registry.observe(different),vid)
        self.assertIsNone(self.registry.observe(replace(different,identity='')))

    def test_cross_client_only_explicit_identity_confirmation(self):
        vid=self.registry.observe(self.volume)
        did=self.registry.register(self.volume,self.delivery,'Synthetic')
        candidate=replace(self.volume,client='client-b',root=str(self.other),identity='guid:client-b:new')
        self.assertNotEqual(self.registry.observe(candidate),vid)
        self.assertIn(vid,{r['id'] for r in self.registry.candidates(candidate)})
        self.assertEqual(self.registry.confirm_identity(candidate,vid),vid)
        self.assertEqual(self.registry.observe(candidate),vid)
        self.assertEqual(self.registry.deliveries(vid)[0]['id'],did)

    def test_conflicting_delivery_links_not_merged(self):
        vid=self.registry.observe(self.volume)
        candidate=replace(self.volume,identity='guid:client-b:new',client='client-b',root=str(self.other))
        self.registry.register(candidate,self.other,'Other')
        with self.assertRaises(ValueError):self.registry.confirm_identity(candidate,vid)
        self.assertNotEqual(self.registry.observe(candidate),vid)

    def test_inventory_append_only_and_hash(self):
        did=self.registry.register(self.volume,self.delivery,'Synthetic')
        first=self.registry.inventory(did,self.volume)
        second=self.registry.inventory(did,self.volume,hash_files=True)
        self.assertEqual((first['count'],first['bytes'],first['errors']),(1,9,0))
        self.assertEqual(len(self.registry.history(did)),2)
        self.assertIsNone(self.registry.page(first['id'])[0]['sha256'])
        self.assertEqual(self.registry.page(second['id'])[0]['sha256'],hashlib.sha256(b'synthetic').hexdigest())
        self.assertEqual((self.delivery/'sample.bin').read_bytes(),b'synthetic')
        with self.assertRaises(InterruptedError):self.registry.inventory(did,self.volume,cancelled=lambda:True)
        self.assertEqual(len(self.registry.history(did)),2)
        # Explicitly prove database handle cleanup on Windows.
        self.registry.path.unlink()

    def test_no_inventory_from_wrong_volume_or_outside_root(self):
        did=self.registry.register(self.volume,self.delivery,'Synthetic')
        with self.assertRaises(ValueError):self.registry.register(self.volume,self.other,'Wrong')
        with self.assertRaises(ValueError):
            self.registry.inventory(did,replace(self.volume,identity='guid:client-a:other'))

    def test_transfer_catalog_no_mount_or_inventory_import(self):
        vid=self.registry.observe(self.volume)
        did=self.registry.register(self.volume,self.delivery,'Synthetic')
        self.registry.inventory(did,self.volume)
        path=self.registry.export_catalog()
        dest=Registry(self.root/'other-registry'/'data.sqlite')
        self.assertEqual(dest.import_catalog(path),(1,1))
        self.assertEqual(dest.import_catalog(path),(1,1))
        self.assertEqual(dest.mounts()[0]['status'],'unavailable')
        self.assertEqual(dest.deliveries(vid)[0]['id'],did)
        self.assertEqual(dest.history(did),[])
        data=json.loads(path.read_text(encoding='utf-8'))
        data['deliveries'][0]['relative']='../escape'
        bad=self.root/'bad.json';bad.write_text(json.dumps(data),encoding='utf-8')
        with self.assertRaises(ValueError):dest.import_catalog(bad)
        self.assertEqual(dest.deliveries(vid)[0]['id'],did)

    def test_unknown_volume_cannot_register(self):
        with self.assertRaises(ValueError):
            self.registry.register(replace(self.volume,identity=''),self.delivery,'Unknown')


class FontTests(unittest.TestCase):
    def test_legacy_bounds_and_restore(self):
        self.assertEqual((clamp(-999),clamp(999),clamp('broken')),(-3,8,0))
        self.assertEqual(scale_size(10,2),12)
        self.assertEqual(scale_size(10,0),10)
        self.assertEqual(scale_size(10,-3),8)

    def test_only_font_css_changes(self):
        css='QLabel {font-size: 12pt; padding: 12px; color: red;} QMenu {font-size: 15px;}'
        self.assertEqual(scale_stylesheet(css,3),'QLabel {font-size: 15pt; padding: 12px; color: red;} QMenu {font-size: 19px;}')
        self.assertEqual(scale_stylesheet(css,0),css)


if __name__=='__main__':unittest.main()
