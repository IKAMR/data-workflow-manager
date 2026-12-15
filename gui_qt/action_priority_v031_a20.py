"""Semantic button roles; identical navigation pairs in each colour profile.

Roles are explicitly assigned at construction, not inferred from changing
labels. Reapplying Setup refreshes existing tagged widgets. No handlers,
enabled states, defaults or data operations are changed.
"""
from app.palette_presets_v0110_a3 import contrast, mix, luminance

TONES = {
    'primary': ('#237050', '#286e53', '#1a563f'),
    'navigation': ('#315e88', '#396e9e', '#24476a'),
    'destructive': ('#a7333c', '#b64049', '#852831'),
}
_NAVIGATION = {
    'blue': TONES['navigation'],
    'violet': ('#7951a6', '#885eb5', '#593b7e'),
    'teal': ('#187c80', '#238b8f', '#125e62'),
}
_PROFILE_NAVIGATION = {
    'forest': 'blue', 'standard': 'violet', 'ocean': 'violet',
    'lavender': 'teal', 'rose': 'blue', 'sand': 'blue',
}
_BEGIN = '/* dwm-action-priority begin */'
_END = '/* dwm-action-priority end */'


def _distance(a, b):
    return sum((int(a[n:n+2], 16)-int(b[n:n+2], 16))**2 for n in (1, 3, 5))


def role_colors(role, profile, ordinary):
    """Return (normal, hover, pressed, foreground) for the active palette.

    The forest profile retains the requested blue. Custom/system palettes
    choose a hue separated from ordinary buttons. Text stays legible even
    where the custom palette requires a lighter action surface.
    """
    if role == 'navigation':
        hue = _PROFILE_NAVIGATION.get(profile)
        if hue is None:
            hue = max(_NAVIGATION, key=lambda h: _distance(ordinary, _NAVIGATION[h][0]))
        colors = _NAVIGATION[hue]
    else:
        colors = TONES[role]
    # On dark ordinary surfaces prefer a brighter fill. On light surfaces
    # prefer a darker fill. Keep the original tones where already distinct.
    minimum = 1.4 if role == 'navigation' and profile == 'forest' else 1.55
    if contrast(colors[0], ordinary) < minimum:
        towards = '#ffffff' if luminance(ordinary) < .18 else '#000000'
        for amount in (.12, .24, .36, .48, .60, .72, .84):
            candidate = tuple(mix(c, towards, amount) for c in colors)
            if contrast(candidate[0], ordinary) >= minimum:
                colors = candidate
                break
    # Choose one text colour for the full button state family. Keep every
    # state at minimum 4.5:1, including custom palettes.
    fg = max(('#ffffff', '#000000'),
             key=lambda text: min(contrast(c, text) for c in colors))
    towards = '#000000' if fg == '#ffffff' else '#ffffff'
    safe = []
    for c in colors:
        while contrast(c, fg) < 4.5:
            c = mix(c, towards, .12)
        safe.append(c)
    return (*safe, fg)


def _without_priority(old):
    start = old.find(_BEGIN)
    end = old.find(_END, start)
    if start >= 0 and end >= 0:
        old = old[:start] + old[end+len(_END):]
    return old.rstrip()


def clear_priority(button):
    """Restore the ordinary style when a return button becomes a cancel action."""
    button.setProperty('dwmActionPriority', None)
    button.setStyleSheet(_without_priority(button.styleSheet()))


def _style(button, profile, ordinary):
    role = button.property('dwmActionPriority')
    normal, hover, pressed, fg = role_colors(role, profile, ordinary)
    old = _without_priority(button.styleSheet())
    # Enabled only: preserve ordinary disabled styling. Keep regular font
    # metrics so priority does not consume the width reserved for captions.
    css = f"""
{_BEGIN}
QPushButton[dwmActionPriority="{role}"]:enabled {{
    background-color: {normal}; color: {fg}; border: 1px solid {normal};
}}
QPushButton[dwmActionPriority="{role}"]:enabled:hover {{ background-color: {hover}; }}
QPushButton[dwmActionPriority="{role}"]:enabled:pressed {{ background-color: {pressed}; }}
QPushButton[dwmActionPriority="{role}"]:enabled:focus {{ border: 1px solid {fg}; }}
{_END}"""
    combined = old.rstrip() + css
    if combined != button.styleSheet():
        button.setStyleSheet(combined)


def emphasize(button, role):
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    palette = getattr(app, '_dwm_action_palette', None)
    if palette is None:
        palette = ('system', app.palette().button().color().name())
    button.setProperty('dwmActionPriority', role)
    _style(button, *palette)
    return button


def navigation(*buttons):
    """Register a previous/next pair (or first/last/search navigation group)."""
    for button in buttons:
        emphasize(button, 'navigation')


def refresh_priorities(application, profile):
    """Called after Setup's normal palette application, including native mode."""
    from PySide6.QtWidgets import QPushButton
    palette = (profile, application.palette().button().color().name())
    application._dwm_action_palette = palette
    for button in application.allWidgets():
        if isinstance(button, QPushButton) and button.property('dwmActionPriority') in TONES:
            _style(button, *palette)
