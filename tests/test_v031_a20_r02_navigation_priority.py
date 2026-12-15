"""Role symmetry, contrasting appearance and Qt state preservation."""
import importlib.util
import os
import unittest
from pathlib import Path

from app.palette_presets_v0110_a3 import ANCHORS, contrast
from gui_qt.action_priority_v031_a20 import role_colors


class NavigationColors(unittest.TestCase):
    def test_all_named_profiles_and_states(self):
        for profile, modes in ANCHORS.items():
            for mode, palette in modes.items():
                with self.subTest(profile=profile, mode=mode):
                    ordinary = palette['button']
                    normal, hover, pressed, text = role_colors('navigation', profile, ordinary)
                    self.assertGreaterEqual(contrast(normal, ordinary), 1.4)
                    self.assertNotEqual(normal, pressed)
                    for color in (normal, hover, pressed):
                        self.assertGreaterEqual(contrast(color, text), 4.5)
                    if profile == 'forest':
                        self.assertEqual(normal, '#315e88')

    def test_custom_native_and_primary_contrast(self):
        for profile in ('custom', 'system', 'forest', 'sand', 'ocean'):
            for ordinary in ('#ffffff', '#000000', '#888888', '#315e88', '#237050', '#7951a6'):
                for role in ('navigation', 'primary', 'destructive'):
                    with self.subTest(profile=profile, ordinary=ordinary, role=role):
                        normal, hover, pressed, text = role_colors(role, profile, ordinary)
                        self.assertGreaterEqual(min(contrast(c, text) for c in (normal,hover,pressed)),4.5)
                        self.assertNotEqual(normal, ordinary)

    def test_existing_pairs_are_explicitly_registered(self):
        root = Path(__file__).resolve().parents[1] / 'gui_qt'
        for fname, expected in {
            'basic_main_v0113_a2.py': "emphasize(self._a3_next_button,'navigation')",
            'professional_review_v031_a6.py': 'self.prev_level,self.next_level,self.prev,self.next',
            'combined_review_v031_a16.py': "(self.previous,'navigation'),(self.next,'navigation')",
            'professional_workshop_v027_a32.py': "emphasize(self.next,'navigation')",
            'noark5_document_workbench_v027_a6.py': "emphasize(self.next,'navigation')",
            'document_references_v031_a3.py': "emphasize(self.next,'navigation')",
            'report_process_v030_a23.py': 'self.raw_prev,self.raw_next',
            'ks_paged_v023_a12.py': 'emphasize_navigation(self.a12_back,self.a12_forward)',
            'ks_guided_v023_a4.py': 'emphasize_navigation(self.guided_previous,self.guided_next)',
            'noark_object_browser_v027_a5.py': 'emphasize_navigation(self.prev_button,self.next_button)',
            'noark5_format_overview_v027_a7.py': 'emphasize_navigation(self.level_up,self.level_down)',
            'structure_review_v031_a8.py': 'emphasize_navigation(self.prev,self.next)',
            'metadata_distribution_v027_a47.py': 'emphasize_navigation(self.prev,self.next)',
            'detail_viewer_v027_a48.py': 'emphasize_navigation(self.tree_prev,self.tree_next)',
            'professional_status_v027_a33.py': 'emphasize_navigation(self.previous,self.next)',
            'validation_workspace_v030_a1.py': 'emphasize_navigation(self.find_prev,self.find_next)',
            'document_index_v027_a53.py': 'emphasize_navigation(self.prev,self.next)',
            'portable_insight_v027_a52.py': 'emphasize_navigation(self.previous,self.next)',
            'collection_workspace_v027_a31.py': 'emphasize_navigation(self.prev,self.next)',
            'dwm_format_registry_v030_a12.py': 'emphasize_navigation(self.prev,self.next)',
            'volume_registry_v030_a24.py': 'emphasize_navigation(prev,nxt)',
            'insight_search_v027_a54.py': 'emphasize_navigation(self.prev,self.next)',
            'insight_preparation_v027_a52.py': 'emphasize_navigation(self.prev,self.next)',
            'multijob_analysis_v027_a34.py': 'emphasize_navigation(self.previous,self.next)',
            'workshop_v027_a37.py': 'emphasize_navigation(self.prev,self.next)',
        }.items():
            with self.subTest(file=fname):
                self.assertIn(expected, (root/fname).read_text(encoding='utf-8'))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'PySide6 ikke installert')
class NativeNavigation(unittest.TestCase):
    def test_switch_profiles_with_same_pair_and_disabled_state(self):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication, QPushButton
        from gui_qt.appearance_v0110_a3 import apply_appearance
        from gui_qt.action_priority_v031_a20 import navigation, emphasize
        app = QApplication.instance() or QApplication([])
        a,b = QPushButton('Forrige'),QPushButton('Neste')
        a.setEnabled(False); b.setAutoDefault(False)
        try:
            apply_appearance(app,dict(appearance_mode='dark',qt_palette_preset='forest'))
            navigation(a,b)
            self.assertEqual(a.styleSheet(), b.styleSheet())
            self.assertIn('#315e88', b.styleSheet())
            old = b.styleSheet()
            apply_appearance(app,dict(appearance_mode='light',qt_palette_preset='lavender'))
            self.assertNotEqual(b.styleSheet(),old)
            self.assertEqual(a.styleSheet(),b.styleSheet())
            self.assertEqual(b.styleSheet().count('dwm-action-priority begin'),1)
            emphasize(b,'navigation')
            self.assertEqual(a.styleSheet(),b.styleSheet())
            self.assertFalse(a.isEnabled())
            self.assertFalse(b.autoDefault())
            self.assertEqual(a.property('dwmActionPriority'),'navigation')
            self.assertEqual(b.property('dwmActionPriority'),'navigation')
            self.assertIn(':enabled',b.styleSheet())
        finally:
            a.close(); b.close()
            apply_appearance(app,dict(appearance_mode='system'))
