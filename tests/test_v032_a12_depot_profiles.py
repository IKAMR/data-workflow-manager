"""Depot-owned report variants and frozen report compositions."""
import json
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from app import report_profiles_v032_a12 as rp
from app import reusable_profiles_v032_a11 as portable
from app.depot_profiles_v022_a1 import (
    new_profile, store_logo_bytes, upsert_profile, DepotProfileSet,
    save_depot_profiles, load_depot_profiles,
)
import test_v030_a23_report_process as fixture_module
import test_v032_a7_report_integrity as prior

class ProfileTests(TestCase):
    def test_defaults_and_scope_independence(self):
        a=rp.defaults('short'); a['top'].clear()
        self.assertTrue(rp.defaults('short')['top'])
        p=new_profile(name='Test eget depot')
        p=replace(p,report_variants={'ks:medium':rp.validate_variant(dict(rp.defaults('medium'),intro='KS ingress'))})
        self.assertEqual(rp.variant(p,'ks','medium')['intro'],'KS ingress')
        self.assertEqual(rp.variant(p,'depot','medium')['intro'],'')
        self.assertNotEqual(rp.defaults('short')['annexes'],rp.defaults('full')['annexes'])
    def test_portable_two_logos_and_revision(self):
        with TemporaryDirectory() as a, TemporaryDirectory() as b:
            one=Path(a)/'profiles.json';two=Path(b)/'profiles.json'
            logo=rp.default_logo()
            p=replace(new_profile(name='Test depot'),logo_ref=store_logo_bytes(logo,path=one),
                      compact_logo_ref=store_logo_bytes(logo,path=one),
                      report_variants={'depot:full':rp.defaults('full')})
            store=upsert_profile(DepotProfileSet(),p)
            save_depot_profiles(store,path=one)
            p=load_depot_profiles(path=one).get(p.profile_id)
            env=portable.envelope('depot',p.profile_name,rp.portable(p,path=one))
            decoded=portable.validate(json.loads(json.dumps(env)),'depot')
            q=rp.import_portable(decoded['data'],path=two)
            self.assertEqual(rp.logos(p,path=one),rp.logos(q,path=two))
            self.assertEqual(p.report_variants,q.report_variants)
            revised=upsert_profile(store,replace(p,footer_text='revised')).get(p.profile_id)
            self.assertGreater(revised.profile_revision,p.profile_revision)
            with self.assertRaises(ValueError):
                rp.validate_portable(dict(decoded['data'],profile=dict(decoded['data']['profile'],logo_ref='C:/private.png')))
    def test_reject_invalid_modules_and_e(self):
        for changes in ({'top':['job','job']},{'annexes':['X']},{'term':'approved'},{'formats':[],'editable_full_findings':True}):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                rp.validate_variant(dict(rp.defaults('medium'),**changes))

class CompositionTests(TestCase):
    def setUp(self):
        fixture=fixture_module.ProcessTests('test_preview_exact_bytes_and_recipient_isolation')
        fixture.setUp();self.addCleanup(fixture.doCleanups);self.f=fixture
    def generate(self,scope):
        data=rp.validate_variant(dict(rp.defaults('medium'),formats=[],pdf_full_findings=False,
          editable_full_findings=False,annexes=['B'],top=['counts','sender'],intro='Egen <ingress>',term='approval'))
        presentation=rp.presentation(None,scope,'medium',data)
        return self.f.prepare(scope,header=data['header'],sections=data['sections'],detail_modules=data['detail_modules'],
            formats=data['formats'],depot_name='Test depot',recipient_name='Test arkivskaper',
            logo_data=rp.default_logo(),presentation=presentation)
    def test_all_scopes_manifest_and_no_dangling_annex(self):
        for scope in ('ks','depot','internal'):
            with self.subTest(scope=scope):
                p=self.generate(scope)
                m=json.loads((p.folder/'evidensmanifest.json').read_text())
                self.assertEqual(m['report_profile']['scope'],scope)
                self.assertTrue(m['report_profile']['modified'])
                for recipient in (('ks','depot') if scope=='internal' else (scope,)):
                    html=(p.folder/f'{recipient}-rapport-utkast.html').read_text()
                    self.assertIn('Egen &lt;ingress&gt;',html)
                    self.assertIn('dwm-ingress',html)
                    self.assertIn('UTKAST',html)
                    self.assertIn(f'{recipient}-vedlegg-b-arkivdeler.html',p.files)
                    for annex in ('a','c','d'):
                        self.assertFalse(any(x.startswith(f'{recipient}-vedlegg-{annex}-') for x in p.files))
                self.assertFalse(m['automatic_approval'])
                prior.FinalReportTests.check_links(self,p)
                p.verify()
                p.close()
