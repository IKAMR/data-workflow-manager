"""Native Qt smoke test in its own process, independent of headless doubles."""
from pathlib import Path
import os
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PortableGuiTests(unittest.TestCase):
    def test_native_portable_search_navigation_and_readonly(self):
        result=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--native'],cwd=ROOT,
            env=dict(os.environ,QT_QPA_PLATFORM='offscreen',PYTHONFAULTHANDLER='1'),capture_output=True,timeout=90)
        output=(result.stdout+result.stderr).decode('utf-8',errors='replace')
        if result.returncode==77: self.skipTest('Native PySide6 is not installed')
        self.assertEqual(result.returncode,0,output)
        self.assertIn('A52_NATIVE_OK',output)


def native():
    sys.path.insert(0,str(ROOT))
    try:
        from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QPushButton
    except ModuleNotFoundError as exc:
        if exc.name=='PySide6': return 77
        raise
    from PySide6.QtCore import QSettings, Qt
    from PySide6.QtTest import QTest
    from app import portable_insight_v027_a52 as access
    from app import insight_preparation_v027_a52 as prep
    from gui_qt.insight_preparation_v027_a52 import MetadataDialog
    from gui_qt.portable_insight_v027_a52 import AccessDialog, PortableDetail
    from test_v027_a52_portable_insight import Fixture, inventory
    from unittest.mock import patch
    import tempfile,time
    with tempfile.TemporaryDirectory() as temp:
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.NativeFormat,QSettings.Scope.UserScope,temp)
        QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,temp)
        app=QApplication([]); app.setQuitOnLastWindowClosed(False)
        errors=[]; sys.excepthook=lambda typ,value,tb:errors.append(str(value))
        def until(predicate):
            deadline=time.monotonic()+20
            while not predicate():
                app.processEvents()
                if errors: raise AssertionError(errors)
                if time.monotonic()>deadline: raise AssertionError('Timeout')
                time.sleep(.005)
            app.processEvents(); assert not errors,errors
        f=Fixture(temp); ctx=f.open(with_source=True)
        (f.source/'loependeJournal.xml').write_text('<loependeJournal><tittel>Ålesund</tittel></loependeJournal>',encoding='utf-8')
        meta_index,_=prep.prepare_metadata(ctx)
        before=inventory(f.root)
        with patch.object(QMessageBox,'warning',side_effect=lambda _p,title,text:errors.append(str(title)+': '+str(text))):
            d=AccessDialog(ctx); d.show()
            try:
                until(lambda:d.result_data is not None)
                assert d.result_data['total']==len(f.rows)
                d.query.setText('ÅLESUND'); assert d._pending and not d.table.isEnabled()
                # Exercise actual Return/Enter key events, not merely the slot.
                # No default button may open the Source picker or another action.
                assert all(not b.autoDefault() and not b.isDefault() for b in d.findChildren(QPushButton))
                with patch.object(QFileDialog,'getOpenFileName',return_value=('', '')) as picker, \
                     patch.object(access,'search_page',wraps=access.search_page) as searches:
                    d.query.setFocus()
                    QTest.keyClick(d.query,Qt.Key.Key_Return)
                    app.processEvents()
                    assert searches.call_count==1 and d.result_data['total']==2
                    assert d.current['id']==f.folder_a and d.isVisible()
                    QTest.keyClick(d.query,Qt.Key.Key_Enter,Qt.KeyboardModifier.KeypadModifier)
                    app.processEvents()
                    assert searches.call_count==2 and d.result_data['total']==2
                    assert not picker.called, 'Return/Enter opened Source chooser'
                d.table.selectRow(1); d.table.setCurrentCell(1,0)
                assert d.current['id']==f.folder_b
                d._drill(); assert d.spec.scope=='children' and d.result_data['total']==1
                d._back(); assert d.query.text()=='ÅLESUND' and d.result_data['total']==2 and d.current['id']==f.folder_b
                d.query.setText('DOKUMENTER/sub/test.pdf'); d.field.setCurrentIndex(d.field.findData('file')); d._apply()
                assert d.result_data['total']>=2
                assert d.current['kind']=='dokumentobjekt'
                assert d.document.isEnabled()
                d._detach(); assert not d.document.isEnabled() and not d.xml.isEnabled()
                d.query.setText('NO_SUCH_OBJECT'); d._apply(); assert d.current is None and not d.history.isEnabled()
            finally:
                d.reject()
            metadata=MetadataDialog(meta_index); metadata.show()
            try:
                assert all(not b.autoDefault() and not b.isDefault() for b in metadata.findChildren(QPushButton))
                with patch.object(QFileDialog,'getOpenFileName',return_value=('', '')) as picker, \
                     patch.object(prep,'search_metadata',wraps=prep.search_metadata) as searches:
                    metadata.text.setText('ÅLESUND'); metadata.text.setFocus()
                    QTest.keyClick(metadata.text,Qt.Key.Key_Return)
                    app.processEvents()
                    assert searches.call_count==1
                    assert metadata.table.rowCount()==1 and metadata.rows[0]['file']=='loependejournal.xml'
                    metadata.field.setFocus()
                    QTest.keyClick(metadata.field,Qt.Key.Key_Enter,Qt.KeyboardModifier.KeypadModifier)
                    app.processEvents()
                    assert searches.call_count==2 and metadata.table.rowCount()==1
                    assert metadata.isVisible() and not picker.called
                assert metadata.xml.isEnabled()
                metadata.text.setText('NO_SUCH_VALUE')
                assert not metadata.xml.isEnabled() and metadata.table.rowCount()==0
                metadata._search(); assert metadata.table.rowCount()==0
                assert not errors,errors
            finally:
                metadata.reject()
            # A48 is reused, but its external editor is not a portable action.
            view=PortableDetail(ctx.xml_ref(),line=1); view.show()
            try:
                until(lambda:view.worker is None)
                assert view.index is not None
                assert view.external.isHidden() and not view.external.isEnabled()
            finally:
                if view.worker is not None:
                    view.worker.requestInterruption(); view.worker.wait(); app.processEvents()
                view.reject()
        after=inventory(f.root)
        # QSettings is local to temp and may create its own file; verify only
        # preserved roots, never treat ordinary local preferences as Work.
        assert {k:v for k,v in before.items() if k.startswith(('Work/','Source/'))}=={k:v for k,v in after.items() if k.startswith(('Work/','Source/'))}
        assert not errors,errors
        print('A52_NATIVE_OK')
    return 0


if __name__=='__main__':
    if '--native' in sys.argv: sys.exit(native())
    unittest.main()
