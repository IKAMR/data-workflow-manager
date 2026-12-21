"""Real Qt keyboard, start/pause/resume and partial result test in isolation."""
from pathlib import Path
import os
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]


class DocumentGuiTests(unittest.TestCase):
    def test_native_document_checkpoint_controls(self):
        result=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--native'],cwd=ROOT,
            env=dict(os.environ,QT_QPA_PLATFORM='offscreen',PYTHONFAULTHANDLER='1'),capture_output=True,timeout=120)
        output=(result.stdout+result.stderr).decode('utf-8',errors='replace')
        if result.returncode==77: self.skipTest('Native PySide6 is not installed')
        self.assertEqual(result.returncode,0,output)
        self.assertIn('A53_NATIVE_OK',output)


def native():
    sys.path.insert(0,str(ROOT))
    try:
        from PySide6.QtWidgets import QApplication,QMessageBox,QPushButton
    except ModuleNotFoundError as exc:
        if exc.name=='PySide6': return 77
        raise
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from unittest.mock import patch
    from hashlib import sha256
    import tempfile,time
    from test_v027_a52_portable_insight import Fixture
    from app import document_index_v027_a53 as ix
    from gui_qt.document_index_v027_a53 import DocumentIndexDialog
    app=QApplication([]); app.setQuitOnLastWindowClosed(False)
    errors=[]; sys.excepthook=lambda typ,value,tb:(errors.append(str(value)),sys.__excepthook__(typ,value,tb))
    def until(predicate):
        deadline=time.monotonic()+25
        while not predicate():
            app.processEvents()
            if errors: raise AssertionError(errors)
            if time.monotonic()>deadline: raise AssertionError('Timeout')
            time.sleep(.005)
        app.processEvents(); assert not errors,errors
    with tempfile.TemporaryDirectory() as temp:
        f=Fixture(temp); ctx=f.open(with_source=True)
        (f.documents/'a.txt').write_text('Første styrehonorar',encoding='utf-8')
        (f.documents/'b.txt').write_text('Andre styrehonorar',encoding='utf-8')
        plan=ix.make_plan(ctx); calls=[]; slow=True
        def fake(ctx,entry,cancel,heartbeat,*,limits=None):
            calls.append(entry.relative)
            if len(calls)>1 and slow:
                while not cancel(): heartbeat(); time.sleep(.02)
                raise ix.Paused('Avbrutt i test')
            return 'indexed','Styrehonorar '+entry.relative,sha256((ctx.source_root/entry.relative).read_bytes()).hexdigest(),'Test'
        with patch.object(ix,'_copy_extract',side_effect=fake), \
             patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes), \
             patch.object(QMessageBox,'warning',side_effect=lambda _p,title,text:errors.append(str(title)+': '+str(text))):
            d=DocumentIndexDialog(plan,ix.status(plan)); d.show()
            try:
                assert all(not b.autoDefault() and not b.isDefault() for b in d.findChildren(QPushButton))
                assert d.start.isEnabled() and not d.find.isEnabled() and not d.pause.isEnabled()
                QTest.mouseClick(d.start,Qt.MouseButton.LeftButton)
                until(lambda:len(calls)>1 and d.pause.isEnabled())
                assert not d.start.isEnabled()
                QTest.mouseClick(d.pause,Qt.MouseButton.LeftButton)
                until(lambda:d.worker is None)
                assert d.state['state']=='paused' and d.state['indexed']==1 and d.state['pending']>0
                assert d.start.isEnabled() and d.find.isEnabled()
                d.query.setText('styrehonorar'); d.query.setFocus(); QTest.keyClick(d.query,Qt.Key.Key_Return)
                until(lambda:d.table.rowCount()==1)
                assert 'DELVIS' in d.hits.text() and d.worker is None
                first=calls[0]; slow=False
                QTest.mouseClick(d.start,Qt.MouseButton.LeftButton)
                until(lambda:d.worker is None and d.state['state']=='finished')
                assert calls.count(first)==1 and not d.start.isEnabled()
                d.query.setFocus(); QTest.keyClick(d.query,Qt.Key.Key_Enter,Qt.KeyboardModifier.KeypadModifier)
                until(lambda:d.table.rowCount()==d.state['indexed'])
                assert not errors
            finally:
                if d.worker is not None:
                    d.worker.requestInterruption(); d.worker.wait(); app.processEvents()
                d.reject()
    print('A53_NATIVE_OK'); return 0


if __name__=='__main__' and '--native' in sys.argv:
    raise SystemExit(native())
