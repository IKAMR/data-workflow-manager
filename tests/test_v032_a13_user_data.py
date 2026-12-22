"""Filesystem migration and optional native Qt storage contract."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import importlib.util

from app import user_data_v032_a13 as migration
from app.depot_profiles_v022_a1 import DepotProfile, DepotProfileSet, save_depot_profiles, load_depot_profiles
from app.reusable_profiles_v032_a11 import ReportProfiles, standards


class UserDataMigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.env = {'LOCALAPPDATA': str(self.base / 'Local'), 'APPDATA': str(self.base / 'Roaming')}
        self.root = migration.data_root(self.env)
        self.sources = dict(migration.legacy_roots(self.env))

    def write(self, root, name, content):
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
        return p

    def migrate(self, **kwargs):
        return migration.migrate(env=self.env, **kwargs)

    def backups(self, rel):
        return list((self.root / '_migration/legacy').glob('*/source/' + rel))

    def test_all_legacy_roots_retired_and_originals_verified(self):
        for index, root in enumerate(self.sources.values()):
            self.write(root, f'folder/item{index}.json', str(index).encode())
        self.write(self.root, 'already.json', b'current')
        self.assertEqual(self.migrate(), self.root)
        for index, root in enumerate(self.sources.values()):
            rel = f'folder/item{index}.json'
            self.assertFalse(root.exists())
            self.assertEqual((self.root/rel).read_bytes(), str(index).encode())
            self.assertEqual(self.backups(rel)[0].read_bytes(), str(index).encode())
        self.assertEqual((self.root/'already.json').read_bytes(), b'current')
        before = list((self.root/'_migration/legacy').iterdir())
        (self.root/'folder/item0.json').unlink()
        self.migrate()
        self.assertFalse((self.root/'folder/item0.json').exists())
        self.assertEqual(before, list((self.root/'_migration/legacy').iterdir()))

    def test_config_and_conflicting_unknown_bytes(self):
        old = self.sources['local-noark']
        repo = self.write(self.base, 'repo/config.json', b'{"repo":7,"nested":{"a":9,"b":8}}')
        self.write(self.root, 'config.json', b'{"nested":{"a":1},"active":true}')
        self.write(old, 'data.sqlite', b'legacy')
        self.write(self.root, 'data.sqlite', b'current')
        self.migrate(repo_config=repo)
        self.assertEqual(json.loads((self.root/'config.json').read_bytes()),
                         {'nested':{'a':1,'b':8},'active':True,'repo':7})
        self.assertEqual(self.backups('config.json')[0].read_bytes(), repo.read_bytes())
        self.assertEqual(self.backups('data.sqlite')[0].read_bytes(), b'legacy')
        self.assertEqual((self.root/'data.sqlite').read_bytes(), b'current')
        self.assertEqual(migration.migration_summary(self.root), (2,1,1))

    def test_profiles_and_logo_conflicts(self):
        old = self.sources['local-noark']
        ident = 'depot-'+'a'*32
        asset = b'logo data'
        digest = hashlib.sha256(asset).hexdigest()
        rel = f'depot-profile-assets/{digest}.png'
        self.write(old, rel, asset)
        self.write(self.root, rel, b'bad copy')
        for root, name in ((old,'Old'),(self.root,'Current')):
            profile = DepotProfile(ident, name, name, logo_ref=f'assets/{digest}.png')
            save_depot_profiles(DepotProfileSet(ident,(profile,)),path=root/'depot-profiles.json')
        for root, name in ((old,'Old'),(self.root,'Current')):
            store = ReportProfiles(root/'report-profiles')
            data = dict(standards()['standard:medium'][1],depot_name=name)
            store.save('Custom',data)
        self.migrate()
        profiles = load_depot_profiles(path=self.root/'depot-profiles.json')
        self.assertEqual(profiles.active_profile_id, ident)
        self.assertEqual({p.organization_name for p in profiles.custom_profiles}, {'Old','Current'})
        self.assertEqual((self.root/rel).read_bytes(), asset)
        self.assertEqual(self.backups(rel)[0].read_bytes(), asset)
        rows, errors = ReportProfiles(self.root/'report-profiles').list()
        self.assertFalse(errors)
        self.assertEqual({d['depot_name'] for key, (_,d) in rows.items() if key.startswith('custom:')}, {'Current','Old'})

    def test_resume_after_directory_rename(self):
        old = self.sources['local-dwm']
        self.write(old, 'diagnostics/log.txt', b'log')
        with patch.object(migration,'_copy_new',side_effect=OSError('interrupted')):
            with self.assertRaises(OSError):
                self.migrate()
        self.assertFalse(old.exists())
        self.assertEqual(self.backups('diagnostics/log.txt')[0].read_bytes(), b'log')
        self.migrate()
        self.assertEqual((self.root/'diagnostics/log.txt').read_bytes(), b'log')

    def test_resume_after_repo_backup_directory_created(self):
        repo = self.write(self.base,'repo/config.json',b'{"x":1}')
        with patch.object(migration,'_copy_new',side_effect=OSError('interrupted')):
            with self.assertRaises(OSError):
                self.migrate(repo_config=repo)
        self.migrate(repo_config=repo)
        self.assertEqual((self.root/'config.json').read_bytes(), repo.read_bytes())

    def test_locked_or_cross_volume_source_not_deleted(self):
        old = self.sources['local-noark']
        self.write(old,'profile.json',b'original')
        with patch.object(migration.os,'rename',side_effect=OSError('locked')):
            with self.assertRaises(migration.MigrationError):
                self.migrate()
        self.assertEqual((old/'profile.json').read_bytes(), b'original')
        self.migrate()
        self.assertFalse(old.exists())

    def test_link_not_followed(self):
        old = self.sources['local-dwm']
        old.mkdir(parents=True)
        external = self.write(self.base,'outside.txt',b'outside')
        try:
            (old/'link').symlink_to(external)
        except OSError:
            self.skipTest('Symlink not available')
        with self.assertRaises(migration.MigrationError):
            self.migrate()
        self.assertEqual(external.read_bytes(), b'outside')
        self.assertTrue(old.exists())

    def test_test_override(self):
        env = dict(self.env, DWM_TEST_APPDATA_ROOT=str(self.base/'test'))
        root=migration.data_root(env)
        self.assertEqual(root,self.base/'test/IKAMR/DataWorkflowManager')
        self.assertTrue(all(p.is_relative_to(self.base/'test') for _,p in migration.legacy_roots(env)))

    @unittest.skipUnless(importlib.util.find_spec('PySide6'), 'PySide6 unavailable')
    def test_qt_namespaces_in_separate_process(self):
        code = """
from pathlib import Path
import sys
from PySide6.QtCore import QSettings, QByteArray, QCoreApplication
from gui_qt.user_data_v032_a13 import configure_qt_storage, NAMESPACES
base=Path(sys.argv[1]); root=base/'root'
app=QCoreApplication([]); app.setOrganizationName('IKAMR'); app.setApplicationName('Data Workflow Manager')
ini=QSettings.Format.IniFormat
def old(fmt, ns):
    return QSettings(str(base/(str(fmt.value)+'-'+ns+'.ini')),ini)
for ns in NAMESPACES:
    s=old(QSettings.Format.NativeFormat,ns)
    s.setValue('geometry',QByteArray(b'123')); s.setValue('list',['a','b']); s.setValue('flag',False); s.setValue('num',17); s.sync()
    t=old(ini,ns); t.setValue('extra','old'); t.sync()
info=configure_qt_storage(root,source_factory=old)
assert info['copied'] >= 12, info
s=QSettings('IKAMR','DWM-Qt'); s.setFallbacksEnabled(False)
assert Path(s.fileName()).is_relative_to(root/'qt'),s.fileName()
assert s.value('geometry')==QByteArray(b'123')
assert s.value('list')==['a','b']
assert s.value('extra')=='old'
assert s.value('flag',type=bool) is False
assert s.value('num',type=int)==17
s.remove('extra'); s.sync()
configure_qt_storage(root,source_factory=old)
assert not s.contains('extra')
"""
        result=subprocess.run([sys.executable,'-c',code,str(self.base)],capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_system_settings_union_and_named_conflict(self):
        from gui_qt.user_data_v032_a13 import SYSTEM_LABELS, merged_system_profiles
        from noark5_workflow.reporting.report_process_v030_a23 import system_description_key
        key=system_description_key('WebSak')
        key2=system_description_key('CosDoc')
        current={SYSTEM_LABELS:'{"WebSak":true}',key:'current'}
        old={SYSTEM_LABELS:'{"WebSak":true,"CosDoc":true}',key:'legacy',key2:'other'}
        result=merged_system_profiles(current,old)
        labels=json.loads(result[SYSTEM_LABELS])
        self.assertIn('CosDoc',labels)
        copy=next(label for label in labels if label.startswith('WebSak (migrert'))
        self.assertEqual(result[system_description_key(copy)],'legacy')
        self.assertNotIn(key,result)
        self.assertEqual(merged_system_profiles({**current, **result},old),result)

    def test_template_and_local_practice_merge_preserves_distinct_entries(self):
        old=self.sources['local-noark']
        rel='metadata_templates.json'
        for root,name in ((old,'Old'),(self.root,'Current')):
            self.write(root,rel,json.dumps([{'name':'Same','fields':{'name':name}}]).encode())
        practice='noark5/experience/local_practice.json'
        for root,case in ((old,'A'),(self.root,'B')):
            self.write(root,practice,json.dumps(dict(schema_version='1.0',catalog_type='dwm_noark5_local_practice',overrides=[{'case_id':case,'suggested_note':case}])).encode())
        self.migrate()
        rows=json.loads((self.root/rel).read_bytes())
        self.assertEqual(len(rows),2)
        self.assertEqual({r['fields']['name'] for r in rows},{'Old','Current'})
        self.assertEqual({r['case_id'] for r in json.loads((self.root/practice).read_bytes())['overrides']},{'A','B'})

    def test_all_active_storage_entrypoints_use_canonical_root(self):
        from app.user_profile import user_data_dir, profile_path
        from app.depot_profiles_v022_a1 import depot_profiles_path
        from app.noark_experience_v0114_a7 import local_catalog_path
        from app.run_request_audit_v018_a9 import default_diagnostic_path
        from app.tool_health_v024_a5 import user_health_file
        from noark5_workflow.reporting.metadata_templates import template_path
        from noark5_workflow.reporting.report_recovery_a203 import _report_state_root
        from settings import config_path
        with patch.dict(os.environ,{'DWM_TEST_APPDATA_ROOT':str(self.base/'isolated')}):
            root=user_data_dir()
            self.assertEqual(root,self.base/'isolated/IKAMR/DataWorkflowManager')
            for path in (profile_path(), depot_profiles_path(), ReportProfiles().directory,
                         local_catalog_path(), default_diagnostic_path(), user_health_file(),
                         template_path(), _report_state_root(), config_path()):
                self.assertTrue(path.is_relative_to(root),path)


    def test_absolute_legacy_logo_path_rebased_without_touching_external(self):
        old=self.sources['local-noark']
        path=self.write(old,'custom-logo.jpg',b'old logo')
        self.write(self.root,'custom-logo.jpg',b'current logo')
        external=self.write(self.base,'external-logo.jpg',b'outside')
        self.migrate()
        result=Path(migration.resolve_legacy_file_reference(self.root,str(path)))
        self.assertEqual(result.read_bytes(),b'old logo')
        self.assertTrue(result.is_relative_to(self.root))
        self.assertEqual(migration.resolve_legacy_file_reference(self.root,str(external)),str(external))
