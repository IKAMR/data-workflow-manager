"""A27: DAKM bundle round-trip, exact advisory scope and optional Setup wiring."""
from __future__ import annotations

import ast
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from threading import RLock
from types import ModuleType
import unittest
from unittest.mock import patch

from app.dakm_consumer import build_bundle
from app.dakm_consumer.contract import digest, COMMON
from app.knowledge_v027_a27 import (
    BundleCache, KnowledgeError, LookupTarget, PATH_KEY, LANGUAGE_KEY,
    analysis_target, bundle_summary, format_target, lookup, note_with_provenance,
    preferences, suggestion,
)

ROOT = Path(__file__).resolve().parents[1]
V31, V50 = 'noark.5.3.1', 'noark.5.5.0'


def reference(key, dataset, versions=()):
    return dict(reference=key, dataset=dataset, name=key, version='',
                category='', mime='', available_versions=list(versions),
                sources=['urn:test:source'], definitions={v: {'name': key,
                    'description': 'Synthetic fixture', 'details': {}}
                    for v in versions or ('general',)})


def catalog():
    value = dict(schema_version=1, references=[
        reference('pronom.format.fmt/354', 'pronom'),
        reference('pronom.format.x-fmt/280', 'pronom'),
        reference('noark.5.meta.M053', 'metadata', (V31, V50)),
        reference('noark.5.meta.M619', 'metadata', (V31,)),
        reference('identification.status.unknown', 'identification'),
    ], sources={}, source_revisions={k: 'a'*40 for k in ('pronom', 'dwm', 'noark_reference')})
    value['revision'] = digest(value)
    return value


def assessment(identifier, key, *, lang='nb-NO', status='approved',
               version=None, text='Faglig forslag', related=()):
    return dict(id=identifier, reference=key, revision=2, review_status=status,
                scope='selected' if version else 'all',
                applicable_versions=[version] if version else [],
                additional_targets=[], related_references=list(related),
                merge_mode='append', translations={lang: dict(comment=text,
                    recommended_action='Undersok', revision=3, review_status=status)})


def store(*entries, profile=COMMON):
    return dict(schema_version=2, revision=1, profile=profile, assessments=list(entries))


def common_bundle():
    return build_bundle(catalog(), store(
        assessment('puid-approved', 'pronom.format.fmt/354', text='PDF/A-forslag'),
        assessment('puid-draft', 'pronom.format.fmt/354', status='draft'),
        assessment('metadata-5', 'noark.5.meta.M053', version=V50),
        assessment('metadata-31', 'noark.5.meta.M053', version=V31, text='Eldre versjon'),
        assessment('metadata-nn', 'noark.5.meta.M053', version=V50, lang='nn-NO', text='Nynorsk framlegg'),
    ))


class KnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'knowledge-common.json'
        self.cache = BundleCache()
        self.bundle = common_bundle()
        self.write(self.bundle)
        self.settings = {PATH_KEY: str(self.path), LANGUAGE_KEY: 'NO-BM'}

    def write(self, bundle):
        self.path.write_text(json.dumps(bundle, ensure_ascii=False), encoding='utf-8')

    def test_pinned_consumer_loads_real_bundle_contract(self):
        kb = self.cache.load(str(self.path))
        self.assertEqual(kb.profile, COMMON)
        self.assertEqual(kb.revision, self.bundle['bundle_revision'])
        self.assertEqual(len(kb.refs), 5)
        self.assertEqual(len(kb.common['assessments']), 4)
        self.assertIs(self.cache.load(str(self.path)), kb)

    def test_lookup_returns_only_approved_matching_language(self):
        result = lookup(format_target('fmt/354'), self.settings)
        self.assertTrue(result['advisory_only'])
        self.assertEqual([e['id'] for e in result['entries']], ['puid-approved'])
        nn = lookup(format_target('fmt/354'), {**self.settings, LANGUAGE_KEY: 'NO-NN'})
        self.assertTrue(nn['found'])
        self.assertEqual(nn['entries'], [])

    def test_catalog_only_bundle_is_usable_without_approved_text(self):
        self.write(build_bundle(catalog(), store(assessment('draft', 'pronom.format.fmt/354', status='draft'))))
        kb = self.cache.load(str(self.path))
        self.assertTrue(kb.lookup('fmt/354')['found'])
        self.assertEqual(kb.lookup('fmt/354')['entries'], [])
        self.assertIn('0 vurderinger', bundle_summary(kb, 'NO-BM'))

    def test_metadata_version_and_language_are_exact(self):
        target = analysis_target('metadata', {'metadata_id': 'M053', 'version': '5.0'})
        self.assertEqual(target.version, V50)
        bm = lookup(target, self.settings)
        nn = lookup(target, {**self.settings, LANGUAGE_KEY: 'NO-NN'})
        self.assertEqual([e['id'] for e in bm['entries']], ['metadata-5'])
        self.assertEqual([e['id'] for e in nn['entries']], ['metadata-nn'])
        old = lookup(LookupTarget('M053', V31), self.settings)
        self.assertEqual([e['id'] for e in old['entries']], ['metadata-31'])
        mismatch = lookup(LookupTarget('M619', V50), self.settings)
        self.assertFalse(mismatch['applicable'])
        self.assertEqual(mismatch['entries'], [])

    def test_unknown_metadata_version_never_assumed(self):
        for version in (None, '', '6.0', '5', 'Noark 5'):
            with self.subTest(version=version), self.assertRaises(KnowledgeError):
                analysis_target('metadata', {'metadata_id': 'M053', 'version': version})
        self.assertIsNone(analysis_target('metadata', {'metadata_id': 'not M053', 'version': '5.0'}))
        self.assertIsNone(analysis_target('part', 1))

    def test_puid_and_unknown_are_not_conflated(self):
        self.assertEqual(format_target('x-fmt/280').reference, 'x-fmt/280')
        self.assertEqual(format_target('__unidentified__').reference, 'UNKNOWN')
        for value in ('__ambiguous__', '__error__', 'fmt/354 fmt/17', 'PDF', '', None):
            self.assertIsNone(format_target(value))
        self.assertFalse(lookup(LookupTarget('fmt/999999'), self.settings)['found'])

    def test_suggestion_provenance_survives_user_edit(self):
        result = lookup(format_target('fmt/354'), self.settings)
        s = suggestion(result, 0)
        self.assertIn('PDF/A-forslag', s.text)
        self.assertIn('Anbefalt tiltak:', s.text)
        self.assertIn('puid-approved', s.provenance)
        self.assertIn('rev. 2/3', s.provenance)
        self.assertIn(self.bundle['bundle_revision'], s.provenance)
        final = note_with_provenance('Min tilpassede tekst', [s, s])
        self.assertTrue(final.startswith('Min tilpassede tekst'))
        self.assertEqual(final.count(s.provenance), 1)
        self.assertEqual(note_with_provenance('Vanlig merknad', []), 'Vanlig merknad')
        self.assertEqual(note_with_provenance(' ', [s]), '')
        self.assertNotIn('accepted', s.provenance)

    def test_bundle_is_never_modified_by_lookup(self):
        before = self.path.read_bytes()
        result = lookup(format_target('fmt/354'), self.settings)
        result['entries'][0]['translation']['comment'] = 'attempted change'
        self.assertNotEqual(lookup(format_target('fmt/354'), self.settings)['entries'][0]['translation']['comment'], 'attempted change')
        self.assertEqual(self.path.read_bytes(), before)

    def test_reload_and_no_stale_fallback_after_tampering(self):
        first = self.cache.load(str(self.path))
        new = build_bundle(catalog(), store(assessment('new', 'pronom.format.fmt/354', text='New version')))
        self.write(new)
        second = self.cache.load(str(self.path), force=True)
        self.assertNotEqual(first.revision, second.revision)
        self.assertEqual(second.lookup('fmt/354')['entries'][0]['id'], 'new')
        new['catalog']['references'][0]['name'] = 'tampered'
        self.write(new)
        with self.assertRaises(KnowledgeError):
            self.cache.load(str(self.path), force=True)
        self.assertIsNone(self.cache._bundle)

    def test_missing_and_malformed_bundles_do_not_leave_stale_data(self):
        self.cache.load(str(self.path))
        self.path.unlink()
        with self.assertRaises(KnowledgeError):
            self.cache.load(str(self.path))
        self.assertIsNone(self.cache._bundle)
        self.path.write_text('{invalid', encoding='utf-8')
        with self.assertRaises(KnowledgeError):
            self.cache.load(str(self.path))
        for malformed in ([], None, {'bundle_schema_version': 2}):
            self.write(malformed)
            with self.assertRaises(KnowledgeError):
                self.cache.load(str(self.path), force=True)

    def test_invalid_definition_rejected_even_if_digests_match(self):
        from app.dakm_consumer import catalogue_report
        bundle = deepcopy(self.bundle)
        bundle['catalog']['references'][0]['definitions']['general'] = ['bad']
        bundle['catalog']['revision'] = digest({k:v for k,v in bundle['catalog'].items() if k!='revision'})
        bundle['coverage'] = catalogue_report(bundle['catalog'])
        bundle['bundle_revision'] = digest({k:v for k,v in bundle.items() if k!='bundle_revision'})
        self.write(bundle)
        with self.assertRaisesRegex(KnowledgeError, 'definisjon'):
            self.cache.load(str(self.path))

    def test_private_bundle_rejected_even_if_digest_valid(self):
        private = build_bundle(catalog(), store(), store(profile='profile.depot.ikamr'), profile='ikamr')
        self.write(private)
        with self.assertRaisesRegex(KnowledgeError, 'felles'):
            self.cache.load(str(self.path))

    def test_unapproved_content_cannot_be_injected_with_new_digest(self):
        bundle = deepcopy(self.bundle)
        bundle['common']['assessments'][0]['translations']['nb-NO']['review_status'] = 'draft'
        bundle['bundle_revision'] = digest({k:v for k,v in bundle.items() if k!='bundle_revision'})
        self.write(bundle)
        with self.assertRaises(KnowledgeError):
            self.cache.load(str(self.path))

    def test_setup_preferences_empty_optional_and_explicit_language(self):
        self.assertEqual(preferences({}), ('', 'NO-BM'))
        self.assertEqual(preferences(self.settings), (str(self.path), 'NO-BM'))
        for bad in ({PATH_KEY: 'relative.json'}, {PATH_KEY: str(self.path.with_suffix('.xlsx'))},
                    {LANGUAGE_KEY: 'NO-NB'}, {PATH_KEY: None}):
            with self.subTest(bad=bad), self.assertRaises(KnowledgeError):
                preferences(bad)


class SetupApiTests(unittest.TestCase):
    def setUp(self):
        class Base:
            def __init__(self):
                self.settings = {}
                self._guard = RLock()
                self.events = []
            def _assert_idle(self):
                pass
            def _emit(self, *args, **kwargs):
                self.events.append('emit')
            def save_setup(self, changes):
                self.events.append(('ordinary', changes))
                self.settings.update(changes)
                return dict(self.settings)
        previous = ModuleType('app.workbench_api_v024_a3')
        previous.DwmWorkbenchAPI = Base
        spec = importlib.util.spec_from_file_location('a27_api_test', ROOT/'app/workbench_api_v027_a27.py')
        self.module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {previous.__name__: previous}):
            spec.loader.exec_module(self.module)
        self.api = self.module.DwmWorkbenchAPI()

    def test_unconfigured_setup_has_same_ordinary_save(self):
        with patch.object(self.module, 'save_config') as save:
            self.api.save_setup({PATH_KEY: '', LANGUAGE_KEY: 'NO-BM', 'ordinary': 'x'})
            save.assert_not_called()
        self.assertEqual(self.api.events, [('ordinary', {'ordinary':'x'})])

    def test_invalid_new_package_rejected_before_existing_setup_save(self):
        with tempfile.TemporaryDirectory() as root:
            path = str(Path(root)/'missing.json')
            with patch.object(self.module, 'save_config') as save, self.assertRaises(KnowledgeError):
                self.api.save_setup({PATH_KEY:path, 'ordinary':'x'})
            save.assert_not_called()
        self.assertEqual(self.api.events, [])

    def test_offline_unchanged_path_does_not_block_other_setup(self):
        with tempfile.TemporaryDirectory() as root:
            path = str(Path(root)/'offline.json')
            self.api.settings.update({PATH_KEY:path, LANGUAGE_KEY:'NO-BM'})
            self.api.save_setup({PATH_KEY:path, LANGUAGE_KEY:'NO-BM', 'ordinary':'x'})
        self.assertEqual(self.api.events, [('ordinary', {'ordinary':'x'})])

    def test_valid_bundle_and_language_persist_through_existing_api(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/'knowledge.json'
            path.write_text(json.dumps(common_bundle()), encoding='utf-8')
            with patch.object(self.module, 'save_config', side_effect=lambda x: dict(x)) as save:
                result = self.api.save_setup({PATH_KEY:str(path), LANGUAGE_KEY:'NO-NN', 'ordinary':'x'})
                save.assert_called_once_with({PATH_KEY:str(path), LANGUAGE_KEY:'NO-NN'})
                self.assertEqual(result[LANGUAGE_KEY], 'NO-NN')
                self.assertEqual(self.api.settings[PATH_KEY], str(path))
        self.assertEqual(self.api.events, [('ordinary', {'ordinary':'x'}), 'emit'])


class WiringTests(unittest.TestCase):
    def test_a27_does_not_replace_previous_a9_or_a26(self):
        main = (ROOT/'gui_qt/__main__.py').read_text(encoding='utf-8')
        gui = (ROOT/'gui_qt/knowledge_v027_a27.py').read_text(encoding='utf-8')
        ast.parse(main)
        ast.parse(gui)
        self.assertLess(main.index('install_analysis_workspace_v9(window)'),
                        main.index('install_analysis_workspace_v27(window)'))
        self.assertIn('install_canonical_results_menu(window)', main)
        self.assertIn('AnalysisWorkspaceDialogV9', gui)
        self.assertIn('Noark5ControlWorkspaceV9', gui)
        self.assertIn('save_format_annotation(self.snapshot, self.meta, puid', gui)
        self.assertNotIn('def _copy_selected', gui)
        self.assertNotIn('run_job(', gui)

    def test_settings_registered_and_version_metadata_consistent(self):
        import tomllib
        from settings import DEFAULT_CONFIG
        from version import VERSION
        self.assertEqual(DEFAULT_CONFIG[PATH_KEY], '')
        self.assertEqual(DEFAULT_CONFIG[LANGUAGE_KEY], 'NO-BM')
        self.assertEqual(tomllib.loads((ROOT/'pyproject.toml').read_text(encoding='utf-8'))['project']['version'],
                         VERSION.replace('-a', 'a'))


if __name__ == '__main__':
    unittest.main()
