"""A39: status visibility and consistent Simple Mode navigation.

Presentation only: the existing resume handlers, confirmation dialogs, Work
state and shared batch scheduler are untouched.
"""
from __future__ import annotations

import re

from app.basic_status_v027_a39 import make_status, single_continue_label


_PALETTE = {
    'error': ('#a32323', '#fff0f0', '#8c2424', '#ffdddd'),
    'warning': ('#8c5200', '#fff4de', '#f4b75a', '#433016'),
    'running': ('#195f91', '#edf6ff', '#80c4ff', '#102e47'),
    'success': ('#17633a', '#e9f8ef', '#7bd9a0', '#143f2a'),
    'neutral': ('#444444', '#f3f4f5', '#aaaaaa', '#303030'),
}


def status_styles(tone, *, dark=False):
    fg, bg, dark_fg, dark_bg = _PALETTE.get(tone, _PALETTE['neutral'])
    if dark:
        fg, bg = dark_fg, dark_bg
    return ('QLabel { border: 2px solid ' + fg + '; background-color: ' + bg +
            '; color: ' + fg + '; border-radius: 5px; padding: 12px; '
            'font-weight: 700; font-size: 14px; }')


def visible_batch_button(job_count, count, *, busy=False):
    return job_count > 1 and count > 0 and not busy


def extend_basic_status_v39(base):
    """Wrap real Qt window class; headless startup doubles stay unchanged."""
    if (getattr(base, '_a39_basic_status', False)
            or not callable(getattr(base, '_a2_refresh_overview', None))
            or not callable(getattr(base, '_v025_a3_update_actions', None))):
        return base

    class DwmMainWindowV39(base):
        _a39_basic_status = True

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            timer = getattr(self, '_basic_timer', None)
            if timer is not None and hasattr(timer, 'timeout'):
                # Runs after earlier Basic status and compact-layout callbacks.
                timer.timeout.connect(self._a39_refresh)
            self._a39_refresh()

        def _a2_refresh_overview(self, *_args):
            result = super()._a2_refresh_overview(*_args)
            if hasattr(self, '_a2_overview_page'):
                self._a39_refresh()
            return result

        def _v025_a3_update_actions(self):
            result = super()._v025_a3_update_actions()
            self._a39_continue_buttons()
            return result

        def _a39_details(self):
            if (getattr(self, '_v022_draft', False)
                    or getattr(self, '_basic_selection_edited', False)):
                return None
            jid = getattr(self, '_active_id', None)
            if not jid:
                return None
            try:
                return self.api.job_details(jid)
            except (AttributeError, KeyError, OSError, RuntimeError, ValueError):
                return None

        def _a39_refresh(self):
            page = getattr(self, '_a2_overview_page', None)
            if page is None or not hasattr(page, 'layout'):
                return
            from PySide6.QtWidgets import QLabel
            from PySide6.QtGui import QPalette
            banner = getattr(self, '_a39_overview_banner', None)
            if banner is None:
                banner = QLabel(page)
                banner.setObjectName('a39_overview_job_status')
                banner.setWordWrap(True)
                banner.setMinimumWidth(0)
                banner.setTextInteractionFlags(
                    __import__('PySide6.QtCore', fromlist=['Qt']).Qt.TextInteractionFlag.TextSelectableByMouse)
                page.layout().insertWidget(0, banner)
                self._a39_overview_banner = banner
            details = self._a39_details()
            if details is None:
                banner.setVisible(False)
            else:
                job = details.job
                job_id = str(getattr(job, 'job_id', '') or getattr(self, '_active_id', ''))
                name = str(getattr(job, 'name', '') or '')
                snapshot = make_status(job_id, name, getattr(job, 'status', ''),
                                       getattr(details, 'operations', ()))
                lines = [snapshot.title, snapshot.detail]
                if snapshot.progress:
                    lines.append(snapshot.progress)
                if snapshot.pending:
                    lines.append(snapshot.pending)
                if snapshot.tone == 'error':
                    lines.append('Se Kjøredetaljer og kjørelogg for feilmelding.')
                if snapshot.tone in ('success', 'warning'):
                    lines.append('Teknisk fullført betyr ikke faglig godkjent uttrekk.')
                content = '\n'.join(lines)
                if banner.text() != content:
                    banner.setText(content)
                dark = banner.palette().color(QPalette.ColorRole.Base).lightness() < 128
                style = status_styles(snapshot.tone, dark=dark)
                if banner.styleSheet() != style:
                    banner.setStyleSheet(style)
                banner.setVisible(True)
                registration = getattr(self, 'v022_registration_status', None)
                if registration is not None:
                    # Keep the original information, only emphasize severity.
                    fg = _PALETTE[snapshot.tone][2 if dark else 0]
                    registration.setStyleSheet('font-weight: 700; color: ' + fg + ';')
            buttons = getattr(self, '_a2_step_buttons', {})
            overview = buttons.get('overview')
            if overview is not None and overview.text() != '4. Oversikt':
                overview.setText('4. Oversikt')
            self._a39_continue_buttons(details)

        def _a39_continue_buttons(self, details=None):
            try:
                count = len(self.api.workspace().jobs)
            except (AttributeError, RuntimeError, ValueError):
                return
            button = getattr(self, 'v025_a3_basic_button', None)
            busy = (getattr(self, '_worker', None) is not None
                    or bool(getattr(self.api, 'running', False)))
            if button is not None:
                match = re.search(r'\((\d+)\)', button.text())
                eligible = int(match.group(1)) if match else 0
                show = visible_batch_button(count, eligible, busy=busy)
                if button.isVisible() != show:
                    button.setVisible(show)
            if count != 1:
                return
            if details is None:
                details = self._a39_details()
            if details is None:
                return
            try:
                option = self.api.resume_option_for_job(getattr(self, '_active_id', ''))
            except (AttributeError, KeyError, RuntimeError, ValueError):
                option = None
            label = single_continue_label(option)
            for name in ('basic_continue_button', 'overview_continue'):
                control = getattr(self, name, None)
                if control is not None and control.text() != label:
                    control.setText(label)

    return DwmMainWindowV39
