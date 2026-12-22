"""Mandatory registration, stable identities and startup ordering."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace, ModuleType
from unittest import TestCase
from unittest.mock import Mock, patch
import ast
import json
import sys

from app import user_profile as user
from app.user_data_v032_a13 import data_root
from gui_qt.startup_user_profile_v032_a22 import require_startup_registration


class StartupRegistrationTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name).resolve() / 'user-profile.json'

    def save(self, **kwargs):
        return user.save_user_profile('Synthetic User', 'synthetic', 'user@example.invalid',
                                      path=self.path, **kwargs)

    def full(self):
        return self.save(organization='Synthetic organization', organization_short_name='SO')

    def register(self):
        self.full()
        return True

    def gate(self, callback):
        return user.require_registered_profile(callback, path=self.path)

    def test_first_launch_requires_persisted_registration(self):
        self.assertFalse(self.path.exists())
        callback = Mock(side_effect=self.register)
        self.assertTrue(self.gate(callback))
        callback.assert_called_once_with()
        saved = user.load_user_profile(self.path)
        self.assertTrue(saved.registration_complete)
        self.assertEqual(saved.organization_short_name, 'SO')
        # All subsequent launches (including safe mode) bypass the editor.
        callback.reset_mock()
        self.assertTrue(self.gate(callback))
        callback.assert_not_called()

    def test_cancel_first_launch_never_creates_profile(self):
        self.assertFalse(self.gate(lambda: False))
        self.assertFalse(self.path.exists())

    def test_acceptance_without_save_stops_startup(self):
        with self.assertRaises(OSError):
            self.gate(lambda: True)
        self.assertFalse(self.path.exists())

    def test_legacy_profile_prefilled_and_id_preserved(self):
        old = self.save()
        self.assertTrue(old.is_complete)
        self.assertFalse(old.registration_complete)
        self.assertFalse(self.gate(lambda: False))
        self.assertEqual(user.load_user_profile(self.path), old)
        self.assertTrue(self.gate(self.register))
        new = user.load_user_profile(self.path)
        self.assertEqual(new.user_id, old.user_id)
        self.assertEqual((new.name,new.username,new.email), (old.name,old.username,old.email))
        self.assertTrue(new.registration_complete)

    def test_partial_organization_preserves_identity(self):
        old = self.save()
        raw = json.loads(self.path.read_text(encoding='utf-8'))
        raw['profile']['organization'] = 'Synthetic organization'
        self.path.write_text(json.dumps(raw), encoding='utf-8')
        incomplete = user.load_user_profile(self.path)
        self.assertEqual(incomplete.user_id, old.user_id)
        self.assertEqual(incomplete.organization, 'Synthetic organization')
        self.assertFalse(incomplete.registration_complete)
        self.assertTrue(self.gate(self.register))
        self.assertEqual(user.load_user_profile(self.path).user_id, old.user_id)

    def test_invalid_existing_profile_is_not_replaced(self):
        self.path.write_bytes(b'broken profile')
        callback = Mock(side_effect=self.register)
        with self.assertRaises(ValueError):
            self.gate(callback)
        callback.assert_not_called()
        self.assertEqual(self.path.read_bytes(), b'broken profile')

    def test_all_five_fields_required_in_new_gui_save(self):
        for organization, short in (('', 'SO'), ('Synthetic organization', '')):
            with self.subTest(organization=organization, short=short):
                with self.assertRaises(ValueError):
                    self.save(organization=organization, organization_short_name=short)
        self.assertFalse(self.path.exists())

    def test_save_error_preserves_existing_bytes(self):
        first = self.full()
        old = self.path.read_bytes()
        with patch('app.user_data_v032_a13.os.replace', side_effect=OSError('Synthetic write failure')):
            with self.assertRaises(OSError):
                user.save_user_profile('New User', 'synthetic', 'user@example.invalid',
                                       path=self.path, organization='Other', organization_short_name='O')
        self.assertEqual(self.path.read_bytes(),old)
        self.assertEqual(user.load_user_profile(self.path),first)

    def test_runtime_provider_loads_registered_identity(self):
        from app.identity_provider import LocalUserProfileIdentityProvider
        self.assertTrue(self.gate(self.register))
        with patch.object(user,'profile_path',return_value=self.path):
            provider=LocalUserProfileIdentityProvider()
        saved=user.load_user_profile(self.path)
        identity=provider.current_identity()
        self.assertEqual(identity.user_id,saved.user_id)
        self.assertEqual(identity.username,saved.username)

    def test_windows_accounts_have_distinct_roots(self):
        root = self.path.parent
        first = data_root({'LOCALAPPDATA':str(root/'account-a')},home=root)
        second = data_root({'LOCALAPPDATA':str(root/'account-b')},home=root)
        self.assertNotEqual(first,second)
        self.assertEqual(first.name,'DataWorkflowManager')
        self.assertEqual(second.name,'DataWorkflowManager')


class QtStartupAdapterTests(TestCase):
    # Test the actual adapter without native Qt via the same pure persistence.
    setUp = StartupRegistrationTests.setUp
    save = StartupRegistrationTests.save
    full = StartupRegistrationTests.full
    register = StartupRegistrationTests.register
    def test_adapter_uses_editor_and_restores_quit_policy(self):
        qt = ModuleType('PySide6.QtWidgets')
        qt.QDialog = SimpleNamespace(DialogCode=SimpleNamespace(Accepted=1))
        qt.QMessageBox = SimpleNamespace(critical=Mock())
        app = Mock()
        app.quitOnLastWindowClosed.return_value = True
        editor = Mock()
        dialog = editor.return_value
        dialog.exec_policy.side_effect = lambda: 1 if self.register() else 0
        review = ModuleType('gui_qt.depot_review_v019_a2')
        review.ReviewUserProfileDialog = editor
        with patch.dict(sys.modules, {'PySide6.QtWidgets':qt,'gui_qt.depot_review_v019_a2':review}), \
             patch.object(user,'profile_path',return_value=self.path):
            self.assertTrue(require_startup_registration(app))
            editor.assert_called_once_with(startup=True)
            self.assertTrue(user.load_user_profile(self.path).registration_complete)
            app.setQuitOnLastWindowClosed.assert_any_call(False)
            self.assertEqual(app.setQuitOnLastWindowClosed.call_args.args,(True,))
            editor.reset_mock()
            self.assertTrue(require_startup_registration(app))
            editor.assert_not_called()
            qt.QMessageBox.critical.assert_not_called()

    def test_adapter_cancel_or_invalid_never_opens_work(self):
        qt = ModuleType('PySide6.QtWidgets')
        qt.QDialog = SimpleNamespace(DialogCode=SimpleNamespace(Accepted=1))
        qt.QMessageBox = SimpleNamespace(critical=Mock())
        app = Mock()
        app.quitOnLastWindowClosed.return_value=True
        editor=Mock()
        editor.return_value.exec_policy.return_value=0
        review=ModuleType('gui_qt.depot_review_v019_a2')
        review.ReviewUserProfileDialog=editor
        with patch.dict(sys.modules, {'PySide6.QtWidgets':qt,'gui_qt.depot_review_v019_a2':review}), \
             patch.object(user,'profile_path',return_value=self.path):
            self.assertFalse(require_startup_registration(app))
            self.assertFalse(self.path.exists())
            editor.reset_mock()
            self.path.write_bytes(b'broken')
            self.assertFalse(require_startup_registration(app))
            editor.assert_not_called()
            qt.QMessageBox.critical.assert_called_once()
            self.assertEqual(app.setQuitOnLastWindowClosed.call_args.args,(True,))


class WiringTests(TestCase):
    def test_registration_precedes_api_window_joblist_and_tools(self):
        source= (Path(__file__).resolve().parents[1]/'gui_qt'/'__main__.py').read_text(encoding='utf-8')
        main=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='main')
        calls={}
        for node in ast.walk(main):
            if isinstance(node,ast.Call):
                name=ast.unparse(node.func)
                if name in ('configure_qt_storage','require_startup_registration','DwmWorkbenchAPI',
                            'DwmMainWindow','window.show','window.open_job_list','schedule_tool_check'):
                    calls.setdefault(name,[]).append(node.lineno)
        gate=calls['require_startup_registration'][0]
        self.assertLess(calls['configure_qt_storage'][0],gate)
        for name in ('DwmWorkbenchAPI','DwmMainWindow','window.show','window.open_job_list','schedule_tool_check'):
            self.assertLess(gate,min(calls[name]),name)
        self.assertIn('if not require_startup_registration(application):\n            return 0',source)
        # Safe mode cannot bypass registration.
        statement=next(n for n in main.body if isinstance(n,ast.If) and
                       'require_startup_registration(application)' in ast.unparse(n))
        self.assertEqual(ast.unparse(statement.test),"hasattr(application, 'aboutToQuit')")
