"""A25: one compact, responsive clock card for all live run views.

No timer, filesystem access, runner or independent progress estimation.  The
card consumes the existing A23 LiveSnapshot; colours describe *message age*,
not whether an external process is alive.  Native widgets are constructed
lazily so headless imports of the A23 presenter remain supported.
"""
from __future__ import annotations

from dataclasses import dataclass
import re


CLOCK_HELP = (
    'Tid siden siste faktiske kjøremelding mottatt i denne økten. '
    'Grønn: under 1 min; blå: 1–5 min; oransje: 5–30 min; '
    'lilla: fra 30 min. Rød brukes bare ved eksplisitt meldt teknisk feil '
    'under kjøringen; etter avslutning gjelder jobbens og deljobbens feilstatus. '
    'Lang tid uten melding betyr ikke at en ekstern prosess har stoppet. '
    'Målbar fremdrift er økning i rapportert antall eller prosent. Første måling er utgangspunkt. '
    'Anslått gjenstående filbehandling gjelder ikke hele arbeidsflyten eller sluttkontrollen.'
)


@dataclass(frozen=True)
class ClockTone:
    key: str
    background: str
    foreground: str
    description: str


# White text on these dark, saturated surfaces is readable in either app theme.
START = ClockTone('start', '#35465B', '#FFFFFF', 'Starttid')
ELAPSED = ClockTone('elapsed', '#174B83', '#FFFFFF', 'Medgått kjøretid')
UNKNOWN = ClockTone('unknown', '#475569', '#FFFFFF', 'Ingen melding ennå')
RECENT = ClockTone('recent', '#166534', '#FFFFFF', 'Under 1 min')
NORMAL = ClockTone('normal', '#1D4E89', '#FFFFFF', '1–5 min')
QUIET = ClockTone('quiet', '#8A4B08', '#FFFFFF', '5–30 min')
LONG = ClockTone('long', '#653A94', '#FFFFFF', '30 min eller mer')
FAILED = ClockTone('failed', '#A51D2D', '#FFFFFF', 'Teknisk feil meldt')


def clock_seconds(value: str) -> int | None:
    """Parse the A23 clock, including multi-day runs (hours need not be <24)."""
    if not re.fullmatch(r'[0-9]+:[0-5][0-9]:[0-5][0-9]', str(value)):
        return None
    hours, minutes, seconds = map(int, value.split(':'))
    return hours * 3600 + minutes * 60 + seconds


def signal_tone(value: str, *, failed: bool = False) -> ClockTone:
    if failed:
        return FAILED
    age = clock_seconds(value)
    if age is None:
        return UNKNOWN
    if age < 60:
        return RECENT
    if age < 300:
        return NORMAL
    if age < 1800:
        return QUIET
    return LONG


def column_count(width: int) -> int:
    """Responsive layout: do not force a wide window just to show clocks."""
    return 3 if width >= 560 else 2 if width >= 360 else 1


def create_status_card(parent, name):
    """Create a native card, or None for the historical minimal Qt doubles."""
    try:
        # Reject minimal QtWidgets doubles before loading another native Qt
        # extension: a real QtGui import with fake QtCore can crash Python.
        from PySide6.QtWidgets import QFrame, QGridLayout, QLabel, QSizePolicy, QVBoxLayout
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QFont, QFontDatabase
    except ImportError:
        return None

    class Tile(QFrame):
        def __init__(self, parent, key, title, tone, *, large=True):
            super().__init__(parent)
            self.setObjectName(name + key)
            self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(12, 7, 12, 7)
            layout.setSpacing(2)
            self.caption = QLabel(title, self)
            self.caption.setWordWrap(True)
            self.caption.setTextFormat(Qt.TextFormat.PlainText)
            self.caption.setStyleSheet('background: transparent; color: white; font-weight: 600; font-size: 12px;')
            self.value = QLabel('--:--:--', self)
            self.value.setTextFormat(Qt.TextFormat.PlainText)
            self.value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
            self._digit_px = 28 if large else 24
            font.setPixelSize(self._digit_px)
            font.setWeight(QFont.Weight.Bold)
            self.value.setFont(font)
            self._value_px = 0
            self._set_digit_size(self._digit_px)
            self.value.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            self.detail = QLabel('', self)
            self.detail.setTextFormat(Qt.TextFormat.PlainText)
            self.detail.setWordWrap(True)
            self.detail.setStyleSheet('background: transparent; color: white; font-size: 12px;')
            for item in (self.caption, self.value, self.detail):
                layout.addWidget(item)
            self._tone = None
            self.set_tone(tone)

        def set_tone(self, tone):
            if tone == self._tone:
                return
            self._tone = tone
            self.setStyleSheet(f'QFrame#{self.objectName()} {{background-color: {tone.background}; border: none; border-radius: 7px;}}')
            self.detail.setText(tone.description if tone.key not in ('start', 'elapsed') else ' ')

        def _set_digit_size(self, pixels):
            if self._value_px != pixels:
                self._value_px = pixels
                self.value.setStyleSheet('background: transparent; color: white; '
                                         f'font-size: {pixels}px; font-weight: 700;')

        def set_value(self, value):
            # Keep normal clocks stable; shrink only for very long runs so
            # 100+ hour values fit the same card instead of widening the window.
            self._set_digit_size(min(self._digit_px, max(16, 224 // max(8, len(value)))))
            if self.value.text() != value:
                self.value.setText(value)

    class StatusCard(QFrame):
        def __init__(self):
            super().__init__(parent)
            self.setObjectName(name)
            self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            self.setToolTip(CLOCK_HELP)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 3, 0, 3)
            layout.setSpacing(4)
            self.heading = QLabel('', self)
            self.heading.setWordWrap(True)
            self.heading.setTextFormat(Qt.TextFormat.PlainText)
            self.heading.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.heading.setStyleSheet('font-weight: 600;')
            layout.addWidget(self.heading)
            self.grid = QGridLayout()
            self.grid.setContentsMargins(0, 0, 0, 0)
            self.grid.setSpacing(5)
            layout.addLayout(self.grid)
            self.tiles = (
                Tile(self, 'Start', 'Start deljobb', START, large=False),
                Tile(self, 'Elapsed', 'Medgått deljobbtid', ELAPSED),
                Tile(self, 'Signal', 'Tid siden siste livstegn', UNKNOWN),
            )
            self.measurement = QLabel('', self)
            self.measurement.setObjectName(name + 'MeasuredProgress')
            self.measurement.setWordWrap(True)
            self.measurement.setTextFormat(Qt.TextFormat.PlainText)
            self.measurement.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.measurement.setStyleSheet('font-weight: 600;')
            layout.addWidget(self.measurement)
            self.message = QLabel('', self)
            self.message.setWordWrap(True)
            self.message.setTextFormat(Qt.TextFormat.PlainText)
            self.message.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            layout.addWidget(self.message)
            self._columns = 0
            self._plain_text = ''
            self._arrange(3)
            self.hide()

        def _arrange(self, columns):
            if columns == self._columns:
                return
            self._columns = columns
            for tile in self.tiles:
                self.grid.removeWidget(tile)
            for col in range(3):
                self.grid.setColumnStretch(col, int(col < columns))
            if columns == 3:
                for col, tile in enumerate(self.tiles):
                    self.grid.addWidget(tile, 0, col)
            elif columns == 2:
                self.grid.addWidget(self.tiles[0], 0, 0)
                self.grid.addWidget(self.tiles[1], 0, 1)
                self.grid.addWidget(self.tiles[2], 1, 0, 1, 2)
            else:
                for row, tile in enumerate(self.tiles):
                    self.grid.addWidget(tile, row, 0)
            self.updateGeometry()

        def resizeEvent(self, event):
            super().resizeEvent(event)
            if hasattr(self, 'tiles'):
                self._arrange(column_count(event.size().width()))

        def text(self):
            # A23's presenter/test contract can still inspect the textual data.
            return self._plain_text

        def render_snapshot(self, snapshot, *, heading='', plain_text=''):
            self._plain_text = plain_text if snapshot is not None else ''
            if snapshot is None:
                self.hide()
                return
            self.heading.setVisible(bool(heading))
            if self.heading.text() != heading:
                self.heading.setText(heading)
            self.tiles[0].set_value(snapshot.started_at)
            self.tiles[1].set_value(snapshot.operation_elapsed)
            self.tiles[2].set_value('< 1 s' if snapshot.since_signal == '00:00:00' else snapshot.since_signal)
            self.tiles[2].set_tone(signal_tone(snapshot.since_signal,
                failed=bool(getattr(snapshot, 'operation_failed', False))))
            age = getattr(snapshot, 'since_progress', '--:--:--')
            age = '< 1 s' if age == '00:00:00' else age
            age = 'ikke målt' if age == '--:--:--' else age
            measured = 'Tid siden siste målbare fremdrift: ' + age
            counts = getattr(snapshot, 'count_summary', '')
            if counts:
                measured += '\n' + counts
            if self.measurement.text() != measured:
                self.measurement.setText(measured)
            message = 'Siste melding: ' + snapshot.last_message
            if self.message.text() != message:
                self.message.setText(message)
                self.message.setToolTip(message)
            self.show()

    return StatusCard()
