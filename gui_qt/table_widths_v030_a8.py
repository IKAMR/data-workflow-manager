"""Bounded first-fit table widths and local, schema-specific user preferences."""
from __future__ import annotations
import hashlib
from PySide6.QtCore import QSettings, QSignalBlocker
from PySide6.QtWidgets import QHeaderView

def key_for(table, context):
    names = tuple(table.horizontalHeaderItem(i).text()
                  if table.horizontalHeaderItem(i) else str(i)
                  for i in range(table.columnCount()))
    digest = hashlib.sha256(repr((context, names)).encode()).hexdigest()[:24]
    return 'analysis/v030_a8/widths/' + digest

def _limits(name):
    normalized = name.casefold()
    if normalized in ('velg', 'nr.', 'nr'): return 42, 75
    if normalized in ('puid', 'versjon', 'filer', 'filer i inventar', 'kopier', 'eksporter', 'avvik', 'kommentar'):
        return 85, 190
    if normalized in ('standardtekst', 'kontrollstatus', 'formatvurdering', 'faglig vurdering'):
        return 110, 270
    if normalized in ('filformat', 'delresultat'): return 175, 600
    return 90, 340

class TableWidths:
    def __init__(self, table):
        self.table = table
        self.settings = QSettings('IKAMR', 'DWM-Qt')
        self.key = None
        self.busy = False
        self.saved = {}
        table.horizontalHeader().sectionResized.connect(self._changed)

    def _changed(self, *_):
        if self.busy or not self.key or not self.table.isVisible(): return
        if key_for(self.table, self.context) != self.key: return
        sizes = [self.table.columnWidth(i) for i in range(self.table.columnCount())]
        self.saved[self.key] = sizes
        self.settings.setValue(self.key, sizes)

    def apply(self, context):
        table = self.table
        self.context = context
        key = key_for(table, context)
        self.key = key
        names = [table.horizontalHeaderItem(i).text() if table.horizontalHeaderItem(i)
                 else '' for i in range(table.columnCount())]
        if not names: return
        raw = self.saved.get(key, self.settings.value(key, []))
        try:
            widths = [int(x) for x in raw]
            if len(widths) != len(names) or any(x < 25 or x > 2000 for x in widths):
                widths = []
        except (TypeError, ValueError):
            widths = []
        self.busy = True
        try:
            header = table.horizontalHeader()
            with QSignalBlocker(header):
                header.setStretchLastSection(False)
                header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
                if not widths:
                    widths = []
                    for i, name in enumerate(names):
                        lo, hi = _limits(name)
                        widths.append(max(lo, min(hi, table.sizeHintForColumn(i) + 10,
                                                   650)))
                        widths[-1] = max(widths[-1], min(hi, header.sectionSizeHint(i) + 8))
                    # Use free space for the actual format/result, not standard text.
                    preferred = next((i for i, n in enumerate(names)
                                      if n.casefold() in ('filformat','delresultat')), None)
                    if preferred is not None:
                        extra = max(0, table.viewport().width() - sum(widths) - 4)
                        widths[preferred] += min(extra, max(0, 900-widths[preferred]))
                for i, width in enumerate(widths):
                    table.setColumnWidth(i, width)
            # All table rows are bounded/paged by their owning workspace.
            for r in range(table.rowCount()):
                for c in range(table.columnCount()):
                    item = table.item(r,c)
                    if item is not None and not item.toolTip() and item.text():
                        item.setToolTip(item.text())
        finally:
            self.busy = False
