"""Separate local window geometry for Simple/Advanced; no job or Work changes.

Reuse the a14 startup/controller and its existing debounced save timer. Mode
switches still go through the original _enter_basic/_leave_basic methods.
"""
from __future__ import annotations

from dataclasses import dataclass
import json

PREFIX = 'qt/a57_mode_geometry/'


@dataclass(frozen=True)
class ModeGeometry:
    # Normal client geometry in Qt logical pixels, not maximized bounds.
    rect: tuple[int, int, int, int]
    screen: str
    offset: tuple[int, int]
    maximized: bool = False

    def encode(self):
        return json.dumps({'rect': self.rect, 'screen': self.screen,
                           'offset': self.offset, 'maximized': self.maximized})

    @classmethod
    def decode(cls, value):
        try:
            d = json.loads(str(value or ''))
            r, o = d['rect'], d['offset']
            if not (isinstance(r, list) and len(r) == 4 and
                    isinstance(o, list) and len(o) == 2 and
                    all(type(n) is int and abs(n) <= 100_000 for n in (*r, *o)) and
                    min(r[2:]) >= 100 and isinstance(d['screen'], str) and
                    type(d['maximized']) is bool):
                return None
            return cls(tuple(r), d['screen'], tuple(o), d['maximized'])
        except (ValueError, TypeError, KeyError, IndexError):
            return None


def mode_of(window):
    return 'basic' if getattr(window, '_basic_active', False) else 'advanced'


def _intersection(a, b):
    x, y, w, h = a; X, Y, W, H = b
    return max(0, min(x+w, X+W)-max(x, X))*max(0, min(y+h, Y+H)-max(y, Y))


def fit_normal(saved, screens, *, minimum=(100, 100), margins=(12, 36, 12, 12), preferred=''):
    """Return (screen name, bounded client rect) or None if layout cannot fit.

    screens: ordered (name, available rect). Prefer the saved named screen;
    preserve screen-relative position after rearrangement. For a disconnected
    screen, use visible overlap, then current screen, then first available.
    Never request a client size smaller than its actual layout minimum.
    """
    if not screens:
        return None
    named = [entry for entry in screens if saved.screen and entry[0] == saved.screen]
    if len(named) == 1:
        name, area = named[0]
        x, y = area[0]+saved.offset[0], area[1]+saved.offset[1]
    else:
        candidates = sorted(screens, key=lambda entry: _intersection(saved.rect, entry[1]), reverse=True)
        if _intersection(saved.rect, candidates[0][1]):
            name, area = candidates[0]
        else:
            name, area = next((entry for entry in screens if entry[0] == preferred), screens[0])
        x, y = saved.rect[:2]
    ax, ay, aw, ah = area
    left, top, right, bottom = (max(0, int(v)) for v in margins)
    maxw, maxh = aw-left-right, ah-top-bottom
    minw, minh = (max(100, int(v)) for v in minimum)
    if maxw < minw or maxh < minh:
        return None
    w = min(maxw, max(minw, saved.rect[2])); h = min(maxh, max(minh, saved.rect[3]))
    x = min(max(x, ax+left), ax+aw-right-w)
    y = min(max(y, ay+top), ay+ah-bottom-h)
    return name, (x, y, w, h)


def _rect(value):
    return value.x(), value.y(), value.width(), value.height()


class ModeController:
    """Use only local QSettings and the existing a14 controller's save cadence."""
    def __init__(self, window, legacy, screens):
        self.window, self.legacy, self.screens = window, legacy, screens
        self.switching = False

    def _read(self, mode):
        return ModeGeometry.decode(self.window.config.value(PREFIX+mode, ''))

    def _screen_entries(self):
        return [(screen.name(), _rect(screen.availableGeometry())) for screen in self.screens()]

    def _minimum(self):
        w = self.window; hint=w.minimumSizeHint(); explicit=w.minimumSize()
        return max(hint.width(), explicit.width()), max(hint.height(), explicit.height())

    def _margins(self):
        w = self.window
        if not w.isVisible() or w.isMaximized() or w.isMinimized():
            return (12, 36, 12, 12)
        x,y,cw,ch = _rect(w.geometry()); fx,fy,fw,fh = _rect(w.frameGeometry())
        return tuple(max(0, v) for v in (x-fx, y-fy, fx+fw-x-cw, fy+fh-y-ch))

    def _target(self, saved):
        w = self.window
        screen = w.screen()
        return fit_normal(saved, self._screen_entries(), minimum=self._minimum(),
                          margins=self._margins(), preferred=screen.name() if screen else '')

    def save(self):
        w = self.window
        if (getattr(w,'_a5_extraction_geometry_active',False) or
                getattr(w,'_a5_extraction_geometry_transition',False)):return
        if self.switching or not getattr(self.legacy, '_ready', False) or not w.isVisible() or w.isMinimized() or w.isFullScreen():
            return
        rect = _rect(w.normalGeometry() if w.isMaximized() else w.geometry())
        screens = self._screen_entries()
        if not screens or min(rect[2:]) < 100:
            return
        name, area = max(screens, key=lambda entry: _intersection(rect, entry[1]))
        if _intersection(rect, area) == 0:
            return
        state = ModeGeometry(rect, name, (rect[0]-area[0], rect[1]-area[1]), bool(w.isMaximized()))
        w.config.setValue(PREFIX+mode_of(w), state.encode())
        w.config.sync()

    def prepare_startup(self):
        """Feed the mode-specific bounded rectangle into the *existing* a14 startup.

        The controller was constructed before the Qt event loop. Do not queue
        a second restoreGeometry or replace its saved legacy fallback.
        """
        saved = self._read(mode_of(self.window))
        target = self._target(saved) if saved else None
        if not target or getattr(self.legacy, '_ready', False):
            return False
        from .window_positions_v0114_a1 import Rect
        name, (x,y,w,h) = target
        self.legacy._startup_rect = Rect(x,y,w,h)
        self.legacy._startup_maximized = saved.maximized
        # a14 reads these companion values when it applies the startup rect.
        matches = [area for n,area in self._screen_entries() if n==name]
        config = self.window.config
        if len(matches)==1 and name:
            area=matches[0]
            config.setValue('qt/a14_main_screen', name)
            config.setValue('qt/a14_main_offset_x', x-area[0])
            config.setValue('qt/a14_main_offset_y', y-area[1])
        else:
            # Identical monitor names are not a stable identity; a14 uses
            # the actual bounded rect instead of choosing by ambiguous name.
            config.setValue('qt/a14_main_screen', '')
        return True

    def before_switch(self):
        if self.switching:
            return None
        previous = mode_of(self.window)
        self.save()
        self.switching = True
        return previous

    def after_switch(self, previous):
        if previous is None:
            return
        w = self.window
        try:
            # An inherited confirmation or failed registration may cancel the
            # transition. Never restore the other mode in that case.
            if previous == mode_of(w) or not getattr(self.legacy,'_ready',False):
                return
            saved = self._read(mode_of(w))
            if saved is None or w.isMinimized() or w.isFullScreen():
                return
            if w.layout() is not None:
                w.layout().activate()
            target = self._target(saved)
            if target is None:
                return  # leave impossible minimum sizes to native Qt; no retry loop
            _, (x,y,width,height) = target
            was_programmatic = getattr(w,'_v022_fit_programmatic',False)
            w._v022_fit_programmatic = True
            try:
                if w.isMaximized():
                    w.showNormal()
                # Re-read client vs frame offsets after normalizing. QWidget.move
                # uses the frame position for top-level windows.
                left,top,_,_ = self._margins()
                current = _rect(w.geometry())
                if max(abs(current[2]-width),abs(current[3]-height)) > 8:
                    w.resize(width,height)
                if max(abs(current[0]-x),abs(current[1]-y)) > 8:
                    w.move(x-left,y-top)
                if saved.maximized:
                    w.showMaximized()
            finally:
                w._v022_fit_programmatic = was_programmatic
        finally:
            self.switching = False
            # One existing timer persists the active mode after Qt settles.
            if getattr(self.legacy,'_ready',False):
                self.legacy._save_timer.start()


def install(window):
    legacy = getattr(window,'_a14_window_positions',None)
    if legacy is None or not hasattr(legacy,'_save_timer') or hasattr(window,'_a57_mode_geometry'):
        return
    from PySide6.QtWidgets import QApplication
    controller = ModeController(window, legacy, QApplication.screens)
    window._a57_mode_geometry = controller
    controller.prepare_startup()
    legacy._save_timer.timeout.connect(controller.save)
