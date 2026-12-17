"""A wrapping layout for the existing annual series and display controls."""
from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtWidgets import QLayout, QSizePolicy

from .annual_chart_layout_v031_a30 import wrapped_rects


class AnnualControlLayout(QLayout):
    """Wrap controls at their natural widths; do not reparent or recreate them."""
    def __init__(self, parent=None, gap=7):
        super().__init__(parent)
        self._items = []
        self._gap = gap
        self.setContentsMargins(0, 0, 0, 0)
        if parent is not None:
            policy = parent.sizePolicy()
            policy.setHorizontalPolicy(QSizePolicy.Policy.Expanding)
            policy.setVerticalPolicy(QSizePolicy.Policy.Preferred)
            policy.setHeightForWidth(True)
            parent.setSizePolicy(policy)

    def addItem(self, item):
        self._items.append(item)
        self.invalidate()

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def _positions(self, width):
        items = [item for item in self._items if not item.isEmpty()]
        sizes = [(item.sizeHint().width(), item.sizeHint().height()) for item in items]
        rects, height = wrapped_rects(sizes, width, self._gap)
        return items, rects, height

    def heightForWidth(self, width):
        return self._positions(width)[2]

    def setGeometry(self, rect):
        super().setGeometry(rect)
        items, positions, _ = self._positions(rect.width())
        for item, (x, y, w, h) in zip(items, positions):
            item.setGeometry(QRect(rect.x()+x, rect.y()+y, w, h))

    def minimumSize(self):
        size = QSize(0, 0)
        for item in self._items:
            if not item.isEmpty():
                size = size.expandedTo(item.minimumSize())
        return size

    def sizeHint(self):
        # A moderate preferred width, not the sum of every control on one line.
        width = max(self.minimumSize().width(), 420)
        return QSize(width, self.heightForWidth(width))
