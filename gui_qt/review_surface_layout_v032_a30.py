"""Scroll reserve and responsive action bar local to guided review (step 6).

No data, action, selection or window preference is changed by this layout.
"""
from PySide6.QtWidgets import QFrame, QScrollArea, QSizePolicy

from .annual_controls_v031_a30 import AnnualControlLayout


def review_page(content, parent):
    """The right-hand tab is the only scroll reserve; never the whole dialog.

    The contained page grows to the viewport when it fits. Native table,
    text and splitter behaviour is retained, with panel-level scrolling only
    when the page's actual minimum cannot fit.
    """
    area = QScrollArea(parent)
    area.setObjectName("guided_review_content_scroll")
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setWidgetResizable(True)
    area.setWidget(content)
    # Do not propagate the size hint of the largest (possibly inactive)
    # tab into the outer dialog. Its viewport can shrink independently.
    area.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
    return area


class ReviewFooterLayout(AnnualControlLayout):
    """Reuse the wrapping control layout; right-align visible navigation.

    When a row is full, the next existing button moves to a new row.
    Navigation remains on the right, and hidden actions take no space.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._navigation = ()
        if parent is not None:
            # The root's flexible workbench gets the remaining height.
            policy = parent.sizePolicy()
            policy.setVerticalPolicy(QSizePolicy.Policy.Fixed)
            parent.setSizePolicy(policy)

    def set_navigation(self, *buttons):
        self._navigation = buttons
        self.invalidate()

    def _positions(self, width):
        items, positions, height = super()._positions(width)
        positions = list(positions)
        # Right-align navigation per row without overlapping earlier buttons
        # or changing the existing tab order/callbacks.
        for y in {rect[1] for rect in positions}:
            indices = [i for i, rect in enumerate(positions) if rect[1] == y]
            trailing = [i for i in indices if items[i].widget() in self._navigation]
            if not trailing or indices[-len(trailing):] != trailing:
                continue
            last = positions[trailing[-1]]
            offset = max(0, width - last[0] - last[2])
            for i in trailing:
                x, top, w, h = positions[i]
                positions[i] = (x + offset, top, w, h)
        return items, positions, height

    def minimumHeightForWidth(self, width):
        return self.heightForWidth(width)
