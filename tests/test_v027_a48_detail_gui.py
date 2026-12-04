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
        errors=[]; sys.excepthook=lambda typ,value,tb:errors.append(str(value))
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
            assert p.read_bytes()==raw
        finally:
            if d.worker is not None:
                d.worker.requestInterruption(); d.worker.wait(); app.processEvents()
            d.reject()
        print('A48_NATIVE_OK')
        return 0

if __name__=='__main__':
    if '--native' in sys.argv: sys.exit(native())
    unittest.main()
