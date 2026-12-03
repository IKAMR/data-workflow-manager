"""A36: one read-only status projection in Basic and Advanced.

Uses already loaded Work-backed state; never opens a manifest on UI ticks.
Historical 100% remains a separate fact, never a technical approval.
"""
from __future__ import annotations

from app.run_protection_v027_a35 import current_rows, overall_status, operation_tone
from app.workflow_dependencies_v022_a7 import dependency_label


def color(widget, tone):
    from PySide6.QtGui import QColor, QPalette
    dark = widget.palette().color(QPalette.ColorRole.Base).lightness() < 128
    values = {'warning': ('#9a4e00', '#ffbd73'), 'error': ('#a52020', '#ff9a9a'),
              'success': ('#176b38', '#8de0ad')}
    return QColor(values[tone][int(dark)])


def paint_item(tree, item, column, tone):
    from PySide6.QtGui import QBrush
    item.setForeground(column, QBrush(color(tree, tone)) if tone else QBrush())


def _tree_row(tree, item, column, label, tone, base_role):
    # Preserve the original display if the same native item survives a tick.
    old = item.data(column, base_role)
    if old is None and label:
        item.setData(column, base_role, item.text(column))
    if label:
        if item.text(column) != label:
            item.setText(column, label)
        paint_item(tree, item, column, tone)
    elif old is not None:
        item.setText(column, str(old))
        item.setData(column, base_role, None)
        paint_item(tree, item, column, '')


def _label(control, label, tone):
    if control is None:
        return
    previous = getattr(control, '_a36_previous', None)
    rendered = getattr(control, '_a36_rendered', None)
    if label:
        if control.text() != rendered:
            control._a36_previous = control.text()
        control._a36_rendered = label
        if control.text() != label:
            control.setText(label)
        control.setStyleSheet('font-weight: 600; color: ' + color(control, tone).name() + ';')
    elif previous is not None:
        if control.text() == rendered:
            control.setText(previous)
        control._a36_previous = None
        control._a36_rendered = None
        control.setStyleSheet('')


def refresh(window, active_job):
    jobs_tree = getattr(window, 'jobs_tree', None)
    workflow = getattr(window, 'workflow_tree', None)
    selector = getattr(window, 'v022_job_selector', None)
    if jobs_tree is None and workflow is None and selector is None:
        return  # old headless startup doubles
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QTreeWidgetItem
    role = int(Qt.ItemDataRole.UserRole)
    base_role = role + 236
    extra_role = role + 237
    try:
        workspace = window.api.workspace()
        views = {v.job_id: v for v in workspace.jobs}
    except (AttributeError, RuntimeError, ValueError):
        return
    status = {}
    for jid, view in views.items():
        try:
            if (str(view.status).startswith('Frakoblet') or
                    jid in getattr(window.api, '_unavailable_work_ids', set())):
                continue
            status[jid] = overall_status(window.api._require_job(jid))
        except (AttributeError, KeyError, RuntimeError, ValueError):
            continue
    if jobs_tree is not None:
        for i in range(jobs_tree.topLevelItemCount()):
            item = jobs_tree.topLevelItem(i)
            jid = item.data(0, role)
            label, tone = status.get(jid, ('', ''))
            if item.text(3) in ('Frakoblet', 'Gjen\u00e5pne', 'ID-konflikt', 'Ugyldig'):
                label, tone = '', ''
            _tree_row(jobs_tree, item, 2, label, tone, base_role)
            if label:
                item.setToolTip(2, 'Hovedkj\u00f8ring historisk fullf\u00f8rt (100 %). ' + label)
            else:
                item.setToolTip(2, '')
    jid = getattr(active_job, 'job_id', None)
    label, tone = status.get(jid, ('', ''))
    if selector is not None:
        blocked = selector.blockSignals(True)
        try:
            for i in range(selector.count()):
                key = selector.itemData(i)
                view = views.get(key)
                if view is None:
                    continue
                suffix = status.get(key, ('', ''))[0]
                caption = f'{key} \u00b7 {view.name}' + (' \u2014 ' + suffix if suffix else '')
                if selector.itemText(i) != caption:
                    selector.setItemText(i, caption)
        finally:
            selector.blockSignals(blocked)
    if active_job is not None and label:
        summary = 'Hovedkj\u00f8ring fullf\u00f8rt (100 %) \u00b7 ' + label
        view = views.get(jid)
        title = f'{jid} \u00b7 {view.name}' if view else str(jid)
        _label(getattr(window, 'v022_registration_status', None),
               f'{len(views)} uttrekk \u00b7 Aktivt uttrekk: {jid} \u00b7 {summary}', tone)
        _label(getattr(window, 'overview_label', None), title + ' \u00b7 ' + summary, tone)
        _label(getattr(window, '_a36_basic_status', None), summary, tone)
    else:
        for name in ('v022_registration_status', 'overview_label', '_a36_basic_status'):
            _label(getattr(window, name, None), '', '')
    banner = getattr(window, '_a36_basic_status', None)
    if banner is not None:
        banner.setVisible(bool(label))
    # Native workflow retains its real operation IDs; supplementary rows are
    # strictly read-only and cannot become an executable selection.
    if workflow is not None:
        displayed = getattr(window, '_active_id', None)
        job = active_job if jid == displayed else None
        if job is None and displayed in views:
            try:
                job = window.api._require_job(displayed)
            except (AttributeError, KeyError, RuntimeError, ValueError):
                pass
        rows = []
        for i in range(workflow.topLevelItemCount()):
            item = workflow.topLevelItem(i)
            if not item.data(0, extra_role):
                original = item.data(2, base_role)
                rows.append((item.text(0), item.text(1), original if original is not None else item.text(2), item.data(0, role)))
        if job is not None and displayed in status and completed_for_projection(job):
            projected = current_rows(job, rows)
        else:
            projected = rows
        by_id = {r[3]: r[2] for r in projected if r[0] != '+'}
        original_by_id = {r[3]: r[2] for r in rows}
        extras = [r for r in projected if r[0] == '+']
        old_extras = []
        for i in range(workflow.topLevelItemCount()):
            item = workflow.topLevelItem(i)
            if item.data(0, extra_role):
                old_extras.append(item)
                continue
            oid = item.data(0, role)
            value = by_id.get(oid)
            override = value if value != original_by_id.get(oid) else ''
            _tree_row(workflow, item, 2, override, operation_tone(override or ''), base_role)
        if [item.data(0, extra_role) for item in old_extras] != [r[3] for r in extras]:
            for item in old_extras:
                workflow.takeTopLevelItem(workflow.indexOfTopLevelItem(item))
            old_extras = []
            for pos, name, value, oid in extras:
                item = QTreeWidgetItem([pos, name, value, ''])
                item.setData(0, extra_role, oid)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                item.setToolTip(1, 'Tilleggsdeljobb. Bruk Legg til / kj\u00f8r deljobb p\u00e5 nytt.')
                workflow.addTopLevelItem(item)
                old_extras.append(item)
        for item, row in zip(old_extras, extras):
            # Keep the real execution UserRole unset on supplementary rows.
            # Reapply the display ID after older prefix decorators have run.
            name = '[' + dependency_label(row[3]) + '] Tilleggsdeljobb'
            if item.text(1) != name:
                item.setText(1, name)
            if item.text(2) != row[2]:
                item.setText(2, row[2])
            paint_item(workflow, item, 2, operation_tone(row[2]))


def completed_for_projection(job):
    # Show pending repairs also for a partial job, without marking unfinished
    # main-job steps as completed. current_rows changes only explicit pending.
    return bool(getattr(job, 'workflow_ids', ()))
