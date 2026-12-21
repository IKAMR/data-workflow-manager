"""Native Qt regression in a fresh process, independent of headless test doubles."""
from pathlib import Path
import os
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]

class DetailGuiTests(unittest.TestCase):
    def test_native_viewer_load_search_structure_close(self):
        result=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--native'],cwd=ROOT,
            env=dict(os.environ,QT_QPA_PLATFORM='offscreen',PYTHONFAULTHANDLER='1'),capture_output=True,timeout=90)
        output=(result.stdout+result.stderr).decode('utf-8',errors='replace')
        if result.returncode==77: self.skipTest('Native PySide6 is not installed')
        self.assertEqual(result.returncode,0,output)
        self.assertIn('A48_NATIVE_OK',output)


    def test_qdialog_done_method_is_not_shadowed(self):
        # Independent of the installed Qt version: Python attributes must not
        # replace QDialog.done(), which is called by the dialog lifecycle.
        import ast
        path = ROOT / 'gui_qt/detail_viewer_v027_a48.py'
        tree = ast.parse(path.read_text(encoding='utf-8'))
        dialog = next(n for n in tree.body if isinstance(n, ast.ClassDef)
                      and n.name == 'DetailDialog')
        shadowed = [n.lineno for n in ast.walk(dialog)
                    if isinstance(n, ast.Attribute) and n.attr == 'done'
                    and isinstance(n.value, ast.Name) and n.value.id == 'self'
                    and isinstance(n.ctx, (ast.Store, ast.Del))]
        self.assertEqual(shadowed, [], 'QDialog.done() must remain callable')

    def test_native_viewer_close_paths(self):
        result = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), '--native-close-paths'],
            cwd=ROOT, env=dict(os.environ, QT_QPA_PLATFORM='offscreen',
                              PYTHONFAULTHANDLER='1'),
            capture_output=True, timeout=120)
        output = (result.stdout + result.stderr).decode('utf-8', errors='replace')
        if result.returncode == 77:
            self.skipTest('Native PySide6 is not installed')
        self.assertEqual(result.returncode, 0, output)
        self.assertIn('A48_CLOSE_PATHS_OK', output)


def native():
    sys.path.insert(0,str(ROOT))
    try:
        from PySide6.QtWidgets import QApplication
    except ModuleNotFoundError as exc:
        if exc.name=='PySide6': return 77
        raise
    from app.detail_viewer_v027_a48 import work_ref
    from gui_qt.detail_viewer_v027_a48 import DetailDialog
    import tempfile,time,hashlib
    from PySide6.QtCore import QSettings
    with tempfile.TemporaryDirectory() as temp:
        # QSettings must not affect the actual operator's local preferences.
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.NativeFormat,QSettings.Scope.UserScope,temp)
        QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,temp)
        app=QApplication([]); app.setQuitOnLastWindowClosed(False)
        errors=[]; sys.excepthook=lambda typ,value,tb:(errors.append(str(value)),sys.__excepthook__(typ,value,tb))
        def until(condition):
            deadline=time.monotonic()+25
            while not condition():
                app.processEvents()
                assert not errors,errors
                if time.monotonic()>deadline: raise AssertionError('Timeout')
                time.sleep(.005)
            app.processEvents(); assert not errors,errors
        p=Path(temp)/'example.xml'; raw=('<root>\n'+'<item>Treff</item>\n'*150+'</root>\n').encode(); p.write_bytes(raw)
        d=DetailDialog(work_ref(Path(temp),p.name,hashlib.sha256(raw).hexdigest()),line=2); d.show()
        try:
            until(lambda:d.worker is None)
            assert d.index and d.index.lines==152,d.status.text()
            assert d.segment==2
            d.query.setText('Treff'); d._new_search(); until(lambda:d.worker is None)
            assert d.match_total==150 and d.match==0
            d._find(2); until(lambda:d.worker is None)
            assert d.match==149 and d.segment==151
            d.tabs.setCurrentIndex(1); d._tree(0,0); d._enter()
            assert d.tree.topLevelItemCount()==100
            d._tree(d.tree_parent,1); assert d.tree.topLevelItemCount()==50
            cache=Path(d.index.folder.name); d.reject(); assert not cache.exists()
            assert not d.isVisible() and callable(d.done)
            assert p.read_bytes()==raw
        finally:
            if d.worker is not None:
                d.worker.requestInterruption(); d.worker.wait(); app.processEvents()
            d.reject()
        print('A48_NATIVE_OK')
        return 0

def native_close_paths():
    """Exercise real modal closure, late worker results and cleanup."""
    sys.path.insert(0, str(ROOT))
    try:
        from PySide6.QtWidgets import QApplication, QDialog, QPushButton
    except ModuleNotFoundError as exc:
        if exc.name == 'PySide6':
            return 77
        raise
    from PySide6.QtCore import QSettings, Qt, QTimer
    from PySide6.QtTest import QTest
    from app import detail_viewer_v027_a48 as data
    from gui_qt.detail_viewer_v027_a48 import DetailDialog
    from threading import Event
    from unittest.mock import patch
    import hashlib
    import tempfile
    import time

    with tempfile.TemporaryDirectory() as temp:
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, temp)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, temp)
        app = QApplication([])
        app.setQuitOnLastWindowClosed(False)
        errors = []
        sys.excepthook = lambda typ, value, tb: (errors.append(str(value)),sys.__excepthook__(typ,value,tb))

        def until(condition):
            deadline = time.monotonic() + 15
            while not condition():
                app.processEvents()
                assert not errors, errors
                if time.monotonic() > deadline:
                    raise AssertionError('Timeout in detail viewer lifecycle')
                time.sleep(.005)
            app.processEvents()
            assert not errors, errors

        def close_by(dialog, action):
            if action == 'button':
                next(b for b in dialog.findChildren(QPushButton)
                     if b.text() == 'Lukk').click()
            elif action == 'window':
                dialog.close()  # close event used by the window X button
            elif action == 'escape':
                QTest.keyClick(dialog, Qt.Key.Key_Escape)
            else:
                raise AssertionError(action)

        def assert_closed(dialog, finished, cache):
            until(lambda: dialog.worker is None and not dialog.isVisible())
            assert callable(dialog.done), 'QDialog.done() is shadowed'
            assert dialog.index is None
            assert not cache.exists(), 'Temporary inspection not removed'
            assert finished == [int(QDialog.DialogCode.Rejected)], finished
            assert path.read_bytes() == original

        def cleanup(dialog):
            if dialog.worker is not None:
                dialog.worker.requestInterruption()
                assert dialog.worker.wait(15000), 'Worker did not finish'
                app.processEvents()
            if dialog.isVisible() or dialog.index is not None:
                dialog.reject()
            app.processEvents()

        path = Path(temp) / 'master-results.json'
        original = b'{"tests": [{"name": "synthetic", "result": "PASS"}]}'
        path.write_bytes(original)
        ref = data.work_ref(Path(temp), path.name, hashlib.sha256(original).hexdigest())

        # Close a loaded JSON viewer through each real GUI route. exec() must
        # return Rejected, not merely remove the temporary reading index.
        for action in ('button', 'window', 'escape'):
            d = DetailDialog(ref)
            finished = []
            d.finished.connect(finished.append)
            try:
                assert callable(d.done), 'QDialog.done() is shadowed during loading'
                until(lambda: d.worker is None)
                assert d.index is not None, d.status.text()
                cache = Path(d.index.folder.name)
                assert callable(d.done), 'QDialog.done() is shadowed after loading'
                QTimer.singleShot(0, lambda d=d, action=action: close_by(d, action))
                assert d.exec() == int(QDialog.DialogCode.Rejected)
                assert_closed(d, finished, cache)
            finally:
                cleanup(d)

        # Make an active worker deterministic, including the race where the
        # completed inspection is returned after cancellation was requested.
        real_prepare = data.prepare
        for action in ('button', 'window', 'escape', 'cancel_only'):
            ready, release = Event(), Event()
            caches = []

            def delayed_prepare(file_ref, *, cancelled, progress, **kwargs):
                inspection = real_prepare(file_ref, progress=progress, **kwargs)
                caches.append(Path(inspection.folder.name))
                ready.set()
                if not release.wait(15):
                    inspection.close()
                    raise RuntimeError('Test worker release timed out')
                return inspection

            with patch.object(data, 'prepare', delayed_prepare):
                d = DetailDialog(ref)
                finished = []
                d.finished.connect(finished.append)
                d.show()
                try:
                    until(ready.is_set)
                    assert callable(d.done), 'QDialog.done() is shadowed by callback'
                    assert d.worker is not None
                    if action == 'cancel_only':
                        d.cancel.click()
                    else:
                        close_by(d, action)
                    assert d.worker.isInterruptionRequested()
                    assert d.isVisible() and not finished
                    assert d.closing == (action != 'cancel_only')
                    release.set()
                    if action == 'cancel_only':
                        until(lambda: d.worker is None)
                        assert d.isVisible() and not finished
                        assert d.index is None and not caches[0].exists()
                        close_by(d, 'button')
                    assert_closed(d, finished, caches[0])
                finally:
                    release.set()
                    cleanup(d)

        # Closing during search must keep the existing reading index alive
        # until the worker has released it, then close it exactly once.
        d = DetailDialog(ref)
        finished = []
        d.finished.connect(finished.append)
        d.show()
        ready, release = Event(), Event()
        real_search = data.search

        def delayed_search(index, needle, position, *, cancelled):
            ready.set()
            if not release.wait(15):
                raise RuntimeError('Test search release timed out')
            return real_search(index, needle, position)

        try:
            until(lambda: d.worker is None)
            assert d.index is not None, d.status.text()
            cache = Path(d.index.folder.name)
            with patch.object(data, 'search', delayed_search):
                d.query.setText('synthetic')
                d._new_search()
                until(ready.is_set)
                assert callable(d.done)
                close_by(d, 'window')
                assert d.closing and d.worker.isInterruptionRequested()
                assert cache.exists() and d.isVisible() and not finished
                release.set()
                assert_closed(d, finished, cache)
        finally:
            release.set()
            cleanup(d)

        assert not errors, errors
        print('A48_CLOSE_PATHS_OK')
        return 0


if __name__=='__main__':
    if '--native-close-paths' in sys.argv: sys.exit(native_close_paths())
    if '--native' in sys.argv: sys.exit(native())
    unittest.main()
