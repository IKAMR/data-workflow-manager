"""A43: accurate step-3 status label on Simple Mode overview.

No runner modification, file reads, or additional timer. Uses the A39
snapshot already obtained from the Work-backed UI API.
"""
from __future__ import annotations

from app.overview_status_v027_a43 import run_card_status


LIGHT = {'error': '#A11B25', 'warning': '#985700', 'running': '#195D91',
         'success': '#176B40'}
DARK = {'error': '#FFB4BD', 'warning': '#F2C16B', 'running': '#91CFFF',
        'success': '#97E6B3'}


def extend_overview_status_a43(base):
    """Add a read-only status projection to the existing A42 window class."""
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

        def _a43_update_run_card(self):
            status_labels = getattr(self, '_a2_overview_statuses', None) or {}
            label = status_labels.get('run')
            if label is None:
                return
            details = self._a39_details()
            if details is None:
                # Existing readiness text still applies to an unsaved draft.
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
            # Qt import only after a real status card is available.
            from PySide6.QtGui import QPalette
            dark = label.palette().color(QPalette.ColorRole.Base).lightness() < 128
            color = (DARK if dark else LIGHT).get(tone, '')
            desired = 'font-weight: 700; color: ' + color + ';'
            if label.styleSheet() != desired:
                label.setStyleSheet(desired)
            label._a43_status_style = True

    return DwmMainWindowV43
