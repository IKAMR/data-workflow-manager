"""Explicit light-on-dark status colours independent of desktop theme."""
STATUS_COLORS = {
    "success": ("#153E2C", "#A4F1BE", "#55C988"),
    "danger": ("#502526", "#FFD2D2", "#F27575"),
    "warning": ("#49391B", "#FFE1A1", "#DDAE55"),
    "neutral": ("#28353C", "#D8E6EE", "#77919E"),
}


def status_banner(parent, tone, title, lines):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

    bg, fg, border = STATUS_COLORS[tone]
    frame = QFrame(parent)
    frame.setObjectName("workAccessStatus")
    frame.setStyleSheet(
        f"QFrame#workAccessStatus {{ background: {bg}; border: 2px solid {border}; border-radius: 5px; }}"
        f"QFrame#workAccessStatus QLabel {{ background: transparent; color: {fg}; border: none; }}")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(14, 9, 14, 9)
    layout.setSpacing(4)
    heading = QLabel(title, frame)
    font = heading.font()
    font.setBold(True)
    font.setPointSizeF(max(10.0, font.pointSizeF() + 2))
    heading.setFont(font)
    for label in (heading, *(QLabel(line, frame) for line in lines)):
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        layout.addWidget(label)
    return frame
