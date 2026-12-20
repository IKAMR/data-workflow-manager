"""Logical-pixel geometry for the existing annual chart and its controls.

No Qt or report I/O here; the painter and scrollbar use the same geometry.
"""
from dataclasses import dataclass


def wrapped_rects(sizes, width, gap=8):
    """Place (width, height) items in rows without changing their order."""
    width = max(1, width)
    x = y = row_height = 0
    result = []
    for w, h in sizes:
        w = min(width, max(1, w))
        h = max(1, h)
        if x and x + w > width:
            x, y, row_height = 0, y + row_height + gap, 0
        result.append((x, y, w, h))
        x += w + gap
        row_height = max(row_height, h)
    return tuple(result), y + row_height


def scale_ticks(maximum):
    """Integral, nonduplicated ticks, including zero and the actual maximum."""
    maximum = max(1, int(maximum))
    divisions = min(4, maximum)
    return tuple(maximum * i // divisions for i in range(divisions + 1))


def format_count(value):
    return f'{value:,}'.replace(',', ' ')


@dataclass(frozen=True)
class YearPlot:
    left: int
    right: int
    group_width: int
    count: int

    @property
    def width(self):
        return max(0, self.right - self.left)

    @property
    def maximum_offset(self):
        return max(0, self.group_width * self.count - self.width)

    def offset(self, value):
        return min(self.maximum_offset, max(0, value))

    def visible_indices(self, offset):
        """Only paint groups that intersect the viewport, including partial ones."""
        if not self.width or not self.count:
            return range(0)
        offset = self.offset(offset)
        return range(offset // self.group_width, min(
            self.count, (offset + self.width + self.group_width - 1) // self.group_width))

    def x(self, index, offset):
        return self.left + index * self.group_width - self.offset(offset)

    def index_at(self, x, offset):
        if not self.left <= x < self.right:
            return None
        i = (x - self.left + self.offset(offset)) // self.group_width
        return i if 0 <= i < self.count else None
