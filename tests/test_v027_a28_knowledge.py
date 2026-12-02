"""A28 regression: advisory filters, catalogue and exact scoped reuse."""
from __future__ import annotations

import ast
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from app.dakm_consumer import build_bundle
from app.dakm_consumer.contract import digest
from app.knowledge_v027_a27 import BundleCache, KnowledgeError, LookupTarget, PATH_KEY, LANGUAGE_KEY, format_target
from app.knowledge_v027_a28 import KnowledgeView, known_version, matches_status, save_reuse, MAX_REUSE_TARGETS
from test_v027_a27_knowledge import reference, catalog, assessment, store, V31, V50

ROOT = Path(__file__).resolve().parents[1]
PDF = LookupTarget('fmt/354')
XML = LookupTarget('x-fmt/280')
OTHER = LookupTarget('fmt/17')
MID5 = LookupTarget('M053', V50)
MID31 = LookupTarget('M053', V31)


def catalogue():
    cat = catalog()
    cat['references'].extend([
        reference('pronom.format.fmt/17', 'pronom'),
        reference('test.arkade5.N5.47', 'tests', (V31, V50)),
        reference('test.kdrs.c01', 'tests', (V31, V50)),
        reference('noark.5.valueset.synthetic', 'valuesets', (V50,)),
        reference('review.synthetic', 'review'),
        reference('test.dwm.control.xpath', 'tests', (V50,)),
    ])
    cat['revision'] = digest({k: v for k, v in cat.items() if k != 'revision'})
    return cat


def bundle(*, text='Shared advisory', version=V50):
    common = assessment('common-1', 'pronom.format.fmt/354', text=text,
                        related=('pronom.format.fmt/17',))
    common['additional_targets'] = ['pronom.format.x-fmt/280']
    # Same wording does not create a shared assessment.
    other = assessment('other-1', 'pronom.format.fmt/17', text=text)
    m = assessment('meta-1', 'noark.5.meta.M053', version=version)
    test = assessment('test-1', 'test.arkade5.N5.47', version=V50)
    nn = assessment('nn-1', 'test.arkade5.N5.47', version=V50, lang='nn-NO')
    draft = assessment('draft-1', 'review.synthetic', status='draft')
    empty = assessment('empty-1', 'test.dwm.control.xpath', version=V50, text='  ')
    empty['translations']['nb-NO']['recommended_action'] = ''
    return build_bundle(catalogue(), store(common, other, m, test, nn, draft, empty))


class KnowledgeOverviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'knowledge-common.json'
        self.cache = BundleCache()
        self.write(bundle())
        self.config = {PATH_KEY: str(self.path), LANGUAGE_KEY: 'NO-BM'}
        self.view = self.load()

    def write(self, value):
        self.path.write_text(json.dumps(value), encoding='utf-8')

    def load(self, language='NO-BM', *, force=False):
        return KnowledgeView({PATH_KEY: str(self.path), LANGUAGE_KEY: language}, cache=self.cache, force=force)

    def test_available_and_missing_are_not_the_same(self):
        self.assertEqual(self.view.availability(PDF).count, 1)
        self.assertEqual(self.view.availability(XML).status, 'available')
        self.assertEqual(self.view.availability(LookupTarget('fmt/999999')).status, 'missing')
        self.assertEqual(self.view.availability(LookupTarget('UNKNOWN')).status, 'empty')
        self.assertEqual(self.view.format_status('__ambiguous__').status, 'unsupported')
        self.assertEqual(self.view.format_status('__error__').status, 'unsupported')

    def test_unconfigured_and_invalid_package_are_not_empty(self):
        self.assertEqual(KnowledgeView({}).availability(PDF).status, 'disabled')
        self.path.unlink()
        unavailable = self.load()
        self.assertEqual(unavailable.availability(PDF).status, 'offline')
        self.assertIsNone(unavailable.bundle)
        self.assertFalse(matches_status('offline', 'empty'))
        self.assertFalse(matches_status('disabled', 'empty'))

    def test_language_no_fallback(self):
        nn = self.load('NO-NN')
        self.assertEqual(nn.availability(PDF).status, 'empty')
        target = nn.target_for_reference('test.arkade5.N5.47', '5.0')
        self.assertEqual(nn.availability(target).count, 1)
        self.assertIn('nn-NO', nn.choices(target)[0].item.provenance)

    def test_versions_are_never_guessed(self):
        self.assertEqual(known_version('5.0'), V50)
        self.assertEqual(known_version(V31), V31)
        for raw in (None, '', '5', '6.0', [], {}):
            self.assertIsNone(known_version(raw))
        self.assertEqual(self.view.availability(MID5).status, 'available')
        self.assertEqual(self.view.availability(MID31).status, 'empty')
        self.assertEqual(self.view.analysis_status('metadata', {'metadata_id': 'M053', 'version': ''}).status, 'version')
        self.assertEqual(self.view.analysis_status('metadata', {'metadata_id': 'M619', 'version': '5.0'}).status, 'version')

    def test_filter_classes_are_disjoint(self):
        for state in ('available', 'empty', 'missing', 'version', 'unsupported', 'offline', 'disabled'):
            self.assertTrue(matches_status(state, 'all'))
            self.assertEqual(sum(matches_status(state, f) for f in ('available','empty','unresolved','unavailable')), 1)

    def test_browse_exact_test_ids_valuesets_review_and_control(self):
        self.assertEqual(len(self.view.rows('tests')), 3)
        self.assertEqual(self.view.rows('valuesets')[0]['reference'], 'noark.5.valueset.synthetic')
        self.assertEqual(self.view.rows('review')[0]['reference'], 'review.synthetic')
        self.assertEqual(len(self.view.rows('tests', 'N5.47')), 1)
        self.assertIsNone(self.view.target_for_reference('N5.47', V50))
        self.assertEqual(self.view.target_for_reference('test.arkade5.N5.47', V50).version, V50)
        with self.assertRaises(KnowledgeError):
            self.view.target_for_reference('test.arkade5.N5.47')
        value = self.view.target_for_reference('noark.5.valueset.synthetic', V31)
        self.assertEqual(self.view.availability(value).status, 'version')

    def test_draft_or_empty_translation_not_usable(self):
        for reference, version in (('review.synthetic', None), ('test.dwm.control.xpath', V50)):
            target = self.view.target_for_reference(reference, version)
            self.assertEqual(self.view.availability(target).status, 'empty')
            self.assertEqual(self.view.choices(target), ())

    def test_scope_and_reference_dataset_are_not_inferred(self):
        self.assertEqual(self.view.analysis_status('part', 1).status, 'unsupported')
        self.assertEqual(self.view.analysis_status('year', '2000').status, 'unsupported')
        self.assertEqual(self.view.format_status('__unidentified__').status, 'empty')

    def test_reload_new_snapshot_and_old_view_stays_immutable(self):
        old = self.view.choices(PDF)[0]
        self.write(bundle(text='Changed text'))
        latest = self.load(force=True)
        self.assertNotEqual(latest.stamp, self.view.stamp)
        self.assertNotEqual(latest.choices(PDF)[0].key, old.key)
        self.assertEqual(self.view.choices(PDF)[0], old)
        self.assertEqual(latest.compatible(old, [PDF, XML]), {})

    def test_bundle_file_is_never_modified_by_browsing_or_reuse(self):
        before = self.path.read_bytes()
        self.view.rows()
        save_reuse(self.view, self.view.choices(PDF)[0], [PDF, XML], 'Edited', lambda t, n: None)
        self.assertEqual(before, self.path.read_bytes())

    def test_explicit_additional_target_only_not_related_or_same_words(self):
        source = self.view.choices(PDF)[0]
        matched = self.view.compatible(source, [PDF, XML, OTHER, MID5])
        self.assertEqual(set(matched), {PDF, XML})
        self.assertEqual(matched[XML].item.text, source.item.text)
        self.assertNotEqual(matched[XML].item.provenance, source.item.provenance)
        self.assertIn('pronom.format.x-fmt/280', matched[XML].item.provenance)

    def test_wrong_language_cannot_reuse_choice(self):
        source = self.view.choices(PDF)[0]
        self.assertEqual(self.load('NO-NN').compatible(source, [PDF, XML]), {})

    def test_version_specific_choice_not_reused_on_old_version(self):
        source = self.view.choices(MID5)[0]
        self.assertEqual(set(self.view.compatible(source, [MID5, MID31])), {MID5})

    def test_preflight_checks_all_before_writing(self):
        written = []
        source = self.view.choices(PDF)[0]
        with self.assertRaises(KnowledgeError):
            save_reuse(self.view, source, [PDF, OTHER], 'note', lambda *x: written.append(x))
        self.assertEqual(written, [])

    def test_duplicate_empty_too_many_or_blank_rejected(self):
        source = self.view.choices(PDF)[0]
        for selected, text in (([], 'note'), ([PDF, PDF], 'note'), ([PDF] * (MAX_REUSE_TARGETS+1), 'note'), ([PDF], ' ')):
            with self.subTest(selected=selected), self.assertRaises(KnowledgeError):
                save_reuse(self.view, source, selected, text, lambda *x: self.fail('unexpected write'))

    def test_save_separate_provenance_per_target_after_edit(self):
        written = []
        source = self.view.choices(PDF)[0]
        result = save_reuse(self.view, source, [PDF, XML], 'My own text', lambda *x: written.append(x))
        self.assertEqual(result.saved, (PDF, XML))
        self.assertIsNone(result.failed)
        self.assertTrue(all(note.startswith('My own text') for _, note in written))
        self.assertIn('pronom.format.fmt/354', written[0][1])
        self.assertIn('pronom.format.x-fmt/280', written[1][1])
        self.assertIn(self.view.revision, written[1][1])

    def test_partial_save_is_explicit_and_never_retried(self):
        calls = []
        def fail(target, note):
            calls.append(target)
            if target == XML:
                raise OSError('disk unavailable')
        result = save_reuse(self.view, self.view.choices(PDF)[0], [PDF, XML], 'note', fail)
        self.assertEqual(result.saved, (PDF,))
        self.assertEqual(result.failed, XML)
        self.assertEqual(result.remaining, ())
        self.assertEqual(result.error, 'disk unavailable')
        self.assertEqual(calls, [PDF, XML])

    def test_partial_save_stops_before_later_targets(self):
        calls = []
        def fail(target, note):
            calls.append(target)
            raise OSError('failure')
        result = save_reuse(self.view, self.view.choices(PDF)[0], [PDF, XML], 'note', fail)
        self.assertEqual(calls, [PDF])
        self.assertEqual(result.remaining, (XML,))


class WiringTests(unittest.TestCase):
    def test_entrypoint_preserves_a27_and_guards_a28(self):
        text = (ROOT/'gui_qt/__main__.py').read_text(encoding='utf-8')
        ast.parse(text)
        self.assertLess(text.index('install_analysis_workspace_v27(window)'), text.index('install_analysis_workspace_v28(window)'))
        self.assertIn('if getattr(window, "_analysis_v027_a27_installed", False):', text)
        self.assertIn('install_knowledge_setup()', text)

    def test_a28_keeps_existing_ledger_and_neutral_multi_use(self):
        source = (ROOT/'gui_qt/knowledge_v027_a28.py').read_text(encoding='utf-8')
        ast.parse(source)
        self.assertIn('class Noark5ControlWorkspaceV28(Noark5ControlWorkspaceV27)', source)
        self.assertIn('class AnalysisWorkspaceDialogV28(AnalysisWorkspaceDialogV27)', source)
        self.assertIn("assessment='', kind='note'", source)
        self.assertIn("save_comment(self.snapshot, ids[target], labels[target], note, 'note', user)", source)
        self.assertNotIn('def _copy_selected', source)
        self.assertNotIn('run_job(', source)
        self.assertIn("self.level.currentData() == 'area'", source)

    def test_version_consistency_and_changelog(self):
        import tomllib
        from version import VERSION
        with (ROOT/'pyproject.toml').open('rb') as f:
            self.assertEqual(tomllib.load(f)['project']['version'], VERSION.replace('-a', 'a'))
        text = (ROOT/'CHANGELOG.md').read_text(encoding='utf-8')
        self.assertIn('## v0.2.7-a28', text)
        self.assertLess(text.index('## v0.2.7-a28'), text.index('## v0.2.7-a27'))


if __name__ == '__main__':
    unittest.main()
