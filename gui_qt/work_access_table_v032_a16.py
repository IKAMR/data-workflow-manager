"""Read-only presentation of Work audit/repair rows; stable selection on sort."""
from dataclasses import dataclass
from pathlib import PurePosixPath


HEADERS = ("Status", "Objekttype", "Navn", "Relativ sti i Work")


@dataclass(frozen=True)
class AccessRow:
    status: str
    object_type: str
    name: str
    relative: str
    detail: str
    eligible: bool = False

    @property
    def columns(self):
        return self.status, self.object_type, self.name, self.relative


def audit_rows(result):
    rows = []
    for p in result.issues:
        name = PurePosixPath(p.relative).name if p.relative != "." else "Work-rot"
        kind = "Mappe" if p.directory is True else "Fil" if p.directory is False else "Ukjent"
        eligible = p.directory is False and p.kind == "Ingen tilgang" and "/" in p.relative
        if p.relative == ".":
            kind = "Work-rot"
        elif p.kind.startswith("Lenke/reparsepunkt"):
            kind = "Lenke"
        elif p.kind == "Ukjent objekttype":
            kind = "Ukjent"
        reason = ("Kan undersøkes individuelt før en eventuell reparasjon."
                  if eligible else "Ingen individuell filreparasjon fra dette funnet.")
        rows.append(AccessRow(p.kind, kind, name, p.relative,
                              f"{p.kind}\n{p.relative}\n{reason}", eligible))
    return tuple(rows)


def repair_rows(plan):
    proposed = {e.relative for e in plan.candidates}
    rows = []
    for e in plan.entries:
        chosen = e.relative in proposed
        status = "Foreslått endring" if chosen else "Ingen endring"
        reason = "; ".join(e.reasons) or (
            "Barn av foreslått mappe" if chosen else "Ingen indikasjon på avvik")
        rows.append(AccessRow(status, "Mappe" if e.directory else "Fil",
                              PurePosixPath(e.relative).name, e.relative,
                              f"{status}\n{e.relative}\n{reason}\n\n"
                              f"DACL: {e.acl.sddl}\nForelders DACL: {e.parent.sddl}"))
    for error in plan.errors:
        rows.append(AccessRow("Sperret", "–", "–", "–", str(error)))
    return tuple(rows)


def create_table(parent, rows, context):
    """Model/view handles large inventories without one widget per cell."""
    from PySide6.QtCore import QAbstractTableModel, QModelIndex, QSettings, QSortFilterProxyModel, Qt
    from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QMenu, QTableView

    class Model(QAbstractTableModel):
        def rowCount(self, parent=QModelIndex()):
            return 0 if parent.isValid() else len(rows)

        def columnCount(self, parent=QModelIndex()):
            return 0 if parent.isValid() else len(HEADERS)

        def data(self, index, role=Qt.ItemDataRole.DisplayRole):
            if not index.isValid() or not 0 <= index.row() < len(rows):
                return None
            row = rows[index.row()]
            value = row.columns[index.column()]
            if role == Qt.ItemDataRole.DisplayRole:
                return value
            if role == Qt.ItemDataRole.ToolTipRole:
                return row.detail if index.column() == 0 else value
            return None

        def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
            if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
                return HEADERS[section] if 0 <= section < len(HEADERS) else None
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
        caps = (190, 120, 320, 850)
        minimum = (135, 100, 190, 360)
        widths = []
        for c, title in enumerate(HEADERS):
            measured = max([fm.horizontalAdvance(title)] +
                           [fm.horizontalAdvance(r.columns[c]) for r in rows[:200]]) + 30
            widths.append(max(minimum[c], min(caps[c], measured)))
        widths[-1] += max(0, table.viewport().width() - sum(widths) - 2)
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
        if len(saved) != len(HEADERS) or any(x < 35 or x > 4000 for x in saved):
            saved = []
    except (TypeError, ValueError):
        saved = []
    apply(saved or defaults())

    def changed(*_):
        if not updating:
            prefs.setValue(key, [table.columnWidth(i) for i in range(len(HEADERS))])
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
