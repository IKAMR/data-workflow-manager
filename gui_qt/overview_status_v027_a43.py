"""A43 status projection plus A44 safe primary action in Simple overview.

Presentation and navigation only; no runner, Work or history data changes.
No extra timer. A44 reuses the existing Basic Start signal binding.
"""
from __future__ import annotations

from app.overview_status_v027_a43 import run_card_status
from app.overview_action_v027_a44 import overview_action
from app.basic_status_v027_a39 import classify_status

LIGHT = {'error': '#A11B25', 'warning': '#985700', 'running': '#195D91',
         'success': '#176B40'}
DARK = {'error': '#FFB4BD', 'warning': '#F2C16B', 'running': '#91CFFF',
        'success': '#97E6B3'}


def extend_overview_status_a43(base):
    """Decorate the actual Qt window; headless startup doubles remain safe."""
    if getattr(base, '_a43_overview_status', False):
        return base
    if not (getattr(base, '_a42_presentation', False)
            and callable(getattr(base, '_a39_details', None))
            and callable(getattr(base, '_a39_refresh', None))):
        return base

    class DwmMainWindowV43(base):
        _a43_overview_status = True

        def _a2_refresh_overview(self, *args, **kwargs):
            result = super()._a2_refresh_overview(*args, **kwargs)
            self._a43_update_run_card()
            return result

        def _a39_refresh(self):
            result = super()._a39_refresh()
            self._a43_update_run_card()
            return result

        def _a44_action(self):
            details = self._a39_details()
            job = getattr(details, 'job', None)
            if job is None:
                return overview_action(None)
            _, tone = classify_status(getattr(job, 'status', ''))
            allowed = False
            if tone == 'error':
                try:
                    option = self.api.resume_option_for_job(self._active_id)
                    allowed = bool(getattr(option, 'allowed', False))
                except (AttributeError, KeyError, RuntimeError, ValueError):
                    pass
            return overview_action(getattr(job, 'status', ''), resume_allowed=allowed)

        def _start_basic_control(self):
            """Same Qt signal target, but never re-run a completed main job."""
            _text, action, _enabled = self._a44_action()
            if action == 'results':
                return self._a12_open_result_center()
            if action == 'continue':
                return self._continue_job()
            if action == 'busy':
                return None
            return super()._start_basic_control()

        def _a44_update_primary_action(self):
            button = getattr(self, '_a2_overview_start', None)
            if button is None:
                return
            title, action, enabled = self._a44_action()
            if button.text() != title:
                button.setText(title)
            # Preserve the base's readiness/preflight gate for START only.
            # Results remain available for a completed/failed job, even when
            # the actual run inputs are locked.
            busy = (getattr(self, '_worker', None) is not None
                    or bool(getattr(self.api, 'running', False)))
            if action == 'start':
                if button.toolTip() in (
                        'Åpner lagrede kontrollresultater uten ny kjøring.',
                        'Fortsetter den avbrutte kontrollen fra lagret posisjon.',
                        'En kontroll kjøres allerede.'):
                    button.setToolTip('')
                return
            allowed = enabled and not busy
            if button.isEnabled() != allowed:
                button.setEnabled(allowed)
            tooltip = ('Åpner lagrede kontrollresultater uten ny kjøring.' if action == 'results'
                       else 'Fortsetter den avbrutte kontrollen fra lagret posisjon.' if action == 'continue'
                       else 'En kontroll kjøres allerede.')
            if button.toolTip() != tooltip:
                button.setToolTip(tooltip)

        def _a43_update_run_card(self):
            # This runs on existing A39 refreshes, including when the overview
            # isn't the visible page. Always synchronize the primary button.
            self._a44_update_primary_action()
            status_labels = getattr(self, '_a2_overview_statuses', None) or {}
            label = status_labels.get('run')
            if label is None:
                return
            details = self._a39_details()
            if details is None:
                if getattr(label, '_a43_status_style', False):
                    label.setStyleSheet('font-weight: 600;')
                    label._a43_status_style = False
                return
            job = getattr(details, 'job', None)
            if job is None:
                return
            text, tone = run_card_status(getattr(job, 'status', ''),
                                         getattr(details, 'operations', ()))
            if text is None:
                return
            if label.text() != text:
                label.setText(text)
            from PySide6.QtGui import QPalette
            dark = label.palette().color(QPalette.ColorRole.Base).lightness() < 128
            color = (DARK if dark else LIGHT).get(tone, '')
            desired = 'font-weight: 700; color: ' + color + ';'
            if label.styleSheet() != desired:
                label.setStyleSheet(desired)
            label._a43_status_style = True

    return DwmMainWindowV43
