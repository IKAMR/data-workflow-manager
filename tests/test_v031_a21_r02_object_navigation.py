"""Practical object-browser regression: exact level, leaf classes, scoped navigation."""
import os
import unittest
from importlib.util import find_spec
from unittest.mock import patch

from app.noark_navigation_v027_a37 import empty_object_message
from app.validation_workspace_v030_a1 import CODES
import test_v027_a37_navigation as fixture


class ObjectNavigation(unittest.TestCase):
    setUp = fixture.A37NavigationTests.setUp
    page = fixture.A37NavigationTests.page
    by_id = fixture.A37NavigationTests.by_id

    def test_global_each_level_and_real_children(self):
        for kind in CODES[:8]:
            with self.subTest(kind=kind):
                rows = self.page(parent_id=None, kind=kind)['rows']
                self.assertTrue(rows)
                self.assertTrue(all(row['kind']==kind for row in rows))
        parent = self.by_id('klasse-1')
        for kind in CODES[4:8]:
            rows = self.page(parent_id=parent['id'])['rows']
            self.assertTrue(rows)
            self.assertTrue(all(row['kind']==kind for row in rows))
            parent=rows[0]

    def test_empty_diagnostic_does_not_inherit_whole_extract_count(self):
        report={'summary': {'folder_count': 55}, 'archive_parts': [
            {'archive_part': {'system_id':'part-a'}, 'folder_count':3},
            {'archive_part': {'system_id':'part-b'}, 'folder_count':0}]}
        count={'counts_by_kind':{'mappe':0}}
        for part in ('', 'part-a'):
            msg=empty_object_message(report,count,'mappe',part,whole=True,filtered=False)
            self.assertIn('lagret rapport', msg)
            self.assertIn('55' if not part else '3',msg)
        for part in ('part-b','missing'):
            msg=empty_object_message(report,count,'mappe',part,whole=True,filtered=False)
            self.assertNotIn('55',msg)
            self.assertNotIn('lagret rapport',msg)
        self.assertNotIn('lagret rapport',empty_object_message(report,count,'mappe',whole=True,filtered=True))
        self.assertIn('direkte underobjekter',empty_object_message(report,count,'mappe',whole=False,filtered=False))


@unittest.skipUnless(find_spec('PySide6'), 'PySide6 ikke installert')
class NativeObjectNavigation(unittest.TestCase):
    def setUp(self):
        fixture.A37NavigationTests.setUp(self)
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication
        self.app=QApplication.instance() or QApplication([])
        self.snapshot.job_id='JOB-TEST'

    def browser(self, kind, part=''):
        from gui_qt.workshop_v027_a37 import ObjectBrowserV37
        # Exercise real Qt and real paged SQLite data without scheduling IO.
        with patch('gui_qt.noark_object_browser_v027_a5.QTimer.singleShot'):
            d=ObjectBrowserV37(self.snapshot, initial_kind=kind, archive_part=part)
        self.addCleanup(d.close)
        d._completed(self.meta)
        return d

    def test_selected_level_entry_5_to_8(self):
        for kind in CODES[4:8]:
            with self.subTest(kind=kind):
                d=self.browser(kind,'del-1')
                self.assertEqual(d.kind.currentData(),kind)
                self.assertTrue(d.global_scope.isChecked())
                self.assertTrue(d._items)
                self.assertTrue(all(x['kind']==kind for x in d._items))
                d.close()

    def test_class_drilldown_back_and_independent_next(self):
        d=self.browser('klasse','del-1')
        self.assertEqual(d._chosen()['kind'],'klasse')
        d._enter()
        self.assertEqual(d.kind.currentData(),'')
        self.assertFalse(d.global_scope.isChecked())
        self.assertEqual(d._chosen()['kind'],'mappe')
        d._back()
        self.assertTrue(d.global_scope.isChecked())
        self.assertEqual(d.kind.currentData(),'klasse')
        d.next_kind.click()
        self.assertEqual(d.kind.currentData(),'mappe')
        for kind in CODES[5:8]:
            d.next_kind.click()
            self.assertEqual(d.kind.currentData(),kind)
            self.assertTrue(all(x['kind']==kind for x in d._items))
        self.assertFalse(d.next_kind.isEnabled())

    def test_empty_level_does_not_fall_back_to_class(self):
        d=self.browser('mappe','del-2')
        self.assertEqual(d.kind.currentData(),'mappe')
        self.assertEqual(d._items,[])
        self.assertIn('ingen indekserte objekter',d.details.toPlainText())
        d.next_kind.click()
        self.assertEqual(d.kind.currentData(),'registrering')
        self.assertEqual(d._chosen()['native_id'],'reg-2')
