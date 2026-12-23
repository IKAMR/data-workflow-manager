"""Independent step 6 and bounded owner-modal operations on either screen."""
from .window_layout_v030_a17 import qt_valid,open_guided_geometry,remember_guided_size
from .index_windows_v030_a17 import bring_forward


def current(window):
    dialog=getattr(window,'_a35_review_window',None)
    return dialog if qt_valid(dialog) else None


def open_review(window,dialog,binding):
    from PySide6.QtCore import Qt,QObject,QEvent
    prior=current(window)
    if prior is not None:
        bring_forward(prior)
        return prior
    # Give the review independent native ownership, not an owned tool window.
    # Constructor already sampled settings/prefs from the main window.
    dialog.setParent(None,dialog.windowFlags()|Qt.WindowType.WindowMinMaxButtonsHint)
    dialog.setWindowModality(Qt.WindowModality.NonModal)
    dialog.setModal(False)
    dialog.setSizeGripEnabled(True)
    open_guided_geometry(dialog,window,'review')
    dialog._a35_binding=binding
    window._a35_review_window=dialog
    selector=getattr(window,'v022_job_selector',None)
    selector_enabled=selector.isEnabled() if qt_valid(selector) else False
    if qt_valid(selector):
        selector.setEnabled(False)
    dialog._a35_saved=lambda:refresh_overview(window,binding)
    class CloseGuard(QObject):
        def eventFilter(self,watched,event):
            if watched is selector and current(window) is dialog and event.type() in (QEvent.Type.MouseButtonPress,QEvent.Type.KeyPress,QEvent.Type.Wheel):
                return True
            if watched is window and event.type()==QEvent.Type.Close and current(window) is dialog:
                event.ignore()
                bring_forward(dialog)
                # No app-wide modal message when closing either screen.
                dialog.identity.setText(f'{dialog.target.job_id} · {dialog.target.name} · Lukk faglig gjennomgang før DWM avsluttes.')
                return True
            return False
    close_guard=CloseGuard(window);window.installEventFilter(close_guard)
    if qt_valid(selector):selector.installEventFilter(close_guard)
    def finished(*_):
        if qt_valid(dialog):remember_guided_size(dialog,'review')
        if qt_valid(window):
            window.removeEventFilter(close_guard)
            if qt_valid(selector):
                selector.removeEventFilter(close_guard);selector.setEnabled(selector_enabled)
            close_guard.deleteLater()
            window._a35_review_window=None
            panel=getattr(window,'_a5_extraction_panel',None)
            if qt_valid(panel) and panel.active and panel.binding==binding:
                panel.update_resume();panel.refresh_assessments()
        dialog.deleteLater()
    dialog.finished.connect(finished)
    dialog.show();bring_forward(dialog)
    return dialog


def refresh_overview(window,binding):
    """After a confirmed KS write, refresh only the same active overview."""
    panel=getattr(window,'_a5_extraction_panel',None)
    if qt_valid(panel) and panel.active and panel.binding==binding:
        panel.update_resume();panel.refresh_assessments()


def open_period_insight(parent,session,part):
    """Same chart/matrix widgets and report rows as step 6, read-only."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QDialog,QVBoxLayout,QComboBox,QLabel,QTabWidget,QPushButton
    from .review_period_v031_a16 import AnnualCounts,PeriodMatrix
    from app.review_context_v031_a15 import period_rows,period_comparisons
    from app.validation_workspace_v030_a1 import check_revision
    from .window_layout_v030_a17 import exec_guided
    d=QDialog(parent);d.setWindowTitle('Periode og årsfordeling – innsyn');d.resize(1180,780)
    layout=QVBoxLayout(d)
    status=QLabel(f'{session.snapshot.job_id} · Lagret rapportgrunnlag. Ingen ny kontroll eller vurdering.',d);status.setWordWrap(True);layout.addWidget(status)
    scope=QComboBox(d);scope.addItem('Hele uttrekket','')
    for ident,title in session.choices:scope.addItem(title,ident)
    scope.setCurrentIndex(max(0,scope.findData(part)));layout.addWidget(scope)
    tabs=QTabWidget(d);layout.addWidget(tabs,1)
    annual=AnnualCounts(tabs);matrix=PeriodMatrix(tabs)
    tabs.addTab(annual,'Stolpediagram / årsfordeling');tabs.addTab(matrix,'Start/slutt – periodeavstemming')
    def refresh(*_):
        try:
            check_revision(session)
            p=scope.currentData()
            annual.set_rows(period_rows(session,p));matrix.set_comparisons(period_comparisons(session,p))
        except (ValueError,OSError,RuntimeError,KeyError) as exc:
            annual.set_rows([]);matrix.clear();status.setText(str(exc))
    def open_years(item,_column):
        key=item.data(0,Qt.ItemDataRole.UserRole)
        if key=='extract':part_id=''
        elif isinstance(key,str) and key.startswith('part:'):part_id=key[5:]
        else:return
        index=scope.findData(part_id)
        if index>=0:
            scope.setCurrentIndex(index);tabs.setCurrentWidget(annual)
    matrix.itemDoubleClicked.connect(open_years)
    scope.currentIndexChanged.connect(refresh)
    close=QPushButton('Lukk',d);close.clicked.connect(d.accept);layout.addWidget(close)
    refresh()
    try:exec_guided(d,'period_insight',owner=parent)
    finally:d.deleteLater()
