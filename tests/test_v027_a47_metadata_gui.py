"""Native Qt regression: opening a47 must survive indexing and table fill.

Run in a fresh subprocess: older headless tests install simulated PySide6
modules, which must not be mistaken for a native GUI regression test.
"""
from pathlib import Path
import os
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


class MetadataGuiTests(unittest.TestCase):
    def test_native_index_to_values_and_occurrences(self):
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen', PYTHONFAULTHANDLER='1')
        run = subprocess.run([sys.executable, str(Path(__file__).resolve()), '--native'],
                             cwd=ROOT, env=env, capture_output=True, timeout=120)
        output = (run.stdout + run.stderr).decode('utf-8', errors='replace')
        if run.returncode == 77:
            self.skipTest('Native PySide6 is not installed')
        self.assertEqual(run.returncode, 0, output)
        self.assertIn('A47_NATIVE_OK', output)


def _native():
    # Keep repository imports and Qt independent of the parent test process.
    sys.path.insert(0, str(ROOT))
    try:
        from PySide6.QtCore import Qt, QThread
        from PySide6.QtWidgets import QApplication, QTreeWidgetItem
    except ModuleNotFoundError as exc:
        if exc.name == 'PySide6':
            return 77
        raise
    import time
    from unittest.mock import patch
    from test_v027_a47_metadata_distribution import MetadataTests, TAGS, PARENTS
    from app import metadata_distribution_v027_a47 as data
    from gui_qt.metadata_distribution_v027_a47 import MetadataDialog, OccurrencesDialog, Table

    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    errors = []
    sys.excepthook = lambda typ, value, tb: errors.append(str(value))

    def until(condition):
        deadline = time.monotonic() + 20
        while not condition():
            app.processEvents()
            if errors:
                raise AssertionError(errors)
            if time.monotonic() >= deadline:
                raise AssertionError('Timed out waiting for metadata view')
            time.sleep(0.005)
        app.processEvents()

    # Sorting must use native typed items and retain the exact payload.
    table = Table(('Name', 'Count'), (100, 100), None)
    table.sortByColumn(1, Qt.SortOrder.AscendingOrder)
    table.fill([(('ten', 10), {'id': 10}), (('two', 2), {'id': 2}),
                (('hundred', 100), {'id': 100})])
    assert [table.topLevelItem(i).data(1, Qt.ItemDataRole.DisplayRole)
            for i in range(3)] == [2, 10, 100]
    assert type(table.topLevelItem(0)) is QTreeWidgetItem
    table.setCurrentItem(table.topLevelItem(0))
    assert table.selected() == {'id': 2}
    table.clear()
    assert table.selected() is None

    fixture = MetadataTests('test_occurrences_owners_and_missing_are_distinct')
    fixture.setUp()
    fixture.snapshot.parts = fixture.doc['archive_parts']
    fixture.snapshot.job_name = 'GUI test'
    original_prepare = data.prepare_index

    def prepare(snapshot, **kwargs):
        return original_prepare(snapshot, resolver=lambda *_: fixture.xml,
                                structure=(TAGS, PARENTS), **kwargs)

    class CheckedDialog(MetadataDialog):
        def _prepared(self, index):
            assert QThread.currentThread() == app.thread()
            super()._prepared(index)

        def _fields_loaded(self, result):
            assert QThread.currentThread() == app.thread()
            super()._fields_loaded(result)

        def _groups_loaded(self, result):
            assert QThread.currentThread() == app.thread()
            super()._groups_loaded(result)

    dialog = occurrences = None
    try:
        with patch.object(data, 'prepare_index', side_effect=prepare):
            dialog = CheckedDialog(fixture.snapshot)
            dialog.show()
            until(lambda: dialog.worker is None)
            assert dialog.fields.topLevelItemCount() > 0, dialog.status.text()
            dialog.search.setText('journalstatus')
            dialog._new_fields()
            until(lambda: dialog.worker is None)
            item = next(dialog.fields.topLevelItem(i)
                        for i in range(dialog.fields.topLevelItemCount())
                        if dialog.fields.topLevelItem(i).text(2) == 'journalstatus')
            assert item.text(0) == 'M053'
            dialog.search.setText('M053')
            dialog._new_fields()
            until(lambda: dialog.worker is None)
            assert dialog.fields.topLevelItemCount() == 1
            item = dialog.fields.topLevelItem(0)
            assert item.text(0) == 'M053' and item.text(2) == 'journalstatus'
            dialog.fields.setCurrentItem(item)
            until(lambda: dialog.worker is None)
            assert dialog.group_result['owners'] == 5
            assert dialog.group_result['missing'] == 1
            group = next(dialog.values.topLevelItem(i)
                         for i in range(dialog.values.topLevelItemCount())
                         if dialog.values.topLevelItem(i).text(0) == 'Journalført')
            dialog.values.setCurrentItem(group)
            row = dialog.values.selected()
            assert row['occurrences'] == 2
            occurrences = OccurrencesDialog(dialog.index, 'registrering', dialog.field_id, '',
                                            dialog.group_result, row['state'], row['value'],
                                            dialog, sample=row['sample'])
            occurrences.show()
            until(lambda: occurrences.worker is None)
            assert occurrences.table.topLevelItemCount() == 2
            occurrences.reject()
            # A display callback failure must be contained in the dialog, and
            # a subsequent query must work, rather than kill the whole GUI.
            with patch.object(dialog.fields, 'fill', side_effect=RuntimeError('render test')):
                dialog._new_fields()
                until(lambda: dialog.worker is None)
                assert 'render test' in dialog.status.text()
            dialog._new_fields()
            until(lambda: dialog.worker is None)
            assert dialog.fields.topLevelItemCount() > 0
            # Cancellation must win even when completion is already queued.
            dialog._new_fields()
            dialog._cancel()
            until(lambda: dialog.worker is None)
            assert 'avbrutt' in dialog.status.text().lower()
            dialog.reject()
            assert not errors, errors
    finally:
        # Do not leave QThread objects alive if an assertion failed.
        for widget in (occurrences, dialog):
            if widget is not None and widget.worker is not None:
                widget.worker.requestInterruption()
                widget.worker.wait()
                app.processEvents()
        fixture.doCleanups()
    print('A47_NATIVE_OK')
    return 0


if __name__ == '__main__':
    if '--native' in sys.argv:
        sys.exit(_native())
    unittest.main()
