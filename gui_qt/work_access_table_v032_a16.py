"""Read-only presentation of Work audit/repair rows; stable selection on sort."""
from app.work_access_review_v032_a17 import AccessRow, audit_rows, repair_rows
from app.work_access_status_v032_a18 import row_visual
from .work_access_visual_v032_a18 import STATUS_COLORS

HEADERS = ("Status", "Objekttype", "Navn", "Relativ sti i Work")


def create_table(parent, rows, context, *, include_plan=False):
    """Model/view handles large inventories without one widget per cell."""
    from PySide6.QtCore import QAbstractTableModel, QModelIndex, QSettings, QSortFilterProxyModel, Qt
    from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QMenu, QTableView
    from PySide6.QtGui import QBrush, QColor

    headers = HEADERS + ("Reparasjonsgrunnlag",) if include_plan else HEADERS
    def columns(row):
        data = (row_visual(row.status)[0],) + row.columns[1:]
        return data + (row.plan_status,) if include_plan else data

    class Model(QAbstractTableModel):
        def rowCount(self, parent=QModelIndex()):
            return 0 if parent.isValid() else len(rows)

        def columnCount(self, parent=QModelIndex()):
            return 0 if parent.isValid() else len(headers)

        def data(self, index, role=Qt.ItemDataRole.DisplayRole):
            if not index.isValid() or not 0 <= index.row() < len(rows):
                return None
            row = rows[index.row()]
            value = columns(row)[index.column()]
            if role == Qt.ItemDataRole.DisplayRole:
                return value
            if role == Qt.ItemDataRole.ToolTipRole:
                return row.detail if index.column() == 0 else value
            if index.column() == 0:
                _, tone = row_visual(row.status)
                bg, fg, _ = STATUS_COLORS[tone]
                if role == Qt.ItemDataRole.BackgroundRole:
                    return QBrush(QColor(bg))
                if role == Qt.ItemDataRole.ForegroundRole:
                    return QBrush(QColor(fg))
                if role == Qt.ItemDataRole.FontRole:
                    font = table.font()
                    font.setBold(True)
                    return font
            return None

        def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
            if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
                return headers[section] if 0 <= section < len(headers) else None
            return None

    table = QTableView(parent)
    source = Model(table)
    proxy = QSortFilterProxyModel(table)
    proxy.setSourceModel(source)
    proxy.setSortCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    table.setModel(proxy)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setWordWrap(False)
    table.setAlternatingRowColors(True)
    table.verticalHeader().hide()
    table.setSortingEnabled(True)
    table.sortByColumn(0, Qt.SortOrder.AscendingOrder)
    header = table.horizontalHeader()
    header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    header.setStretchLastSection(False)
    header.setMinimumSectionSize(35)

    # The common fit_table handles QTableWidget items; here use its
    # model/view equivalent and same per-user QSettings namespace.
    prefs = QSettings("IKAMR", "DWM-Qt")
    key = "a16/work-access/columns/" + context
    updating = False
    def defaults():
        fm = table.fontMetrics()
        caps = (190, 120, 320, 850) + ((240,) if include_plan else ())
        minimum = (135, 100, 190, 360) + ((170,) if include_plan else ())
        widths = []
        for c, title in enumerate(headers):
            measured = max([fm.horizontalAdvance(title)] +
                           [fm.horizontalAdvance(columns(r)[c]) for r in rows[:200]]) + 30
            widths.append(max(minimum[c], min(caps[c], measured)))
        widths[3] += max(0, table.viewport().width() - sum(widths) - 2)
        return widths

    def apply(widths):
        nonlocal updating
        updating = True
        try:
            for c, width in enumerate(widths):
                table.setColumnWidth(c, width)
        finally:
            updating = False

    try:
        saved = [int(x) for x in prefs.value(key, [])]
        if len(saved) != len(headers) or any(x < 35 or x > 4000 for x in saved):
            saved = []
    except (TypeError, ValueError):
        saved = []
    apply(saved or defaults())

    def changed(*_):
        if not updating:
            prefs.setValue(key, [table.columnWidth(i) for i in range(len(headers))])
    header.sectionResized.connect(changed)

    def reset(pos):
        menu = QMenu(header)
        action = menu.addAction("Tilbakestill kolonnebredder")
        if menu.exec(header.mapToGlobal(pos)) == action:
            prefs.remove(key)
            apply(defaults())
    header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    header.customContextMenuRequested.connect(reset)

    def selected():
        indexes = table.selectionModel().selectedRows()
        if len(indexes) != 1:
            return None
        index = proxy.mapToSource(indexes[0])
        return rows[index.row()] if index.isValid() else None

    return table, selected
