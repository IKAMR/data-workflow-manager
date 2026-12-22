"""Qt desktop entry point: DWM v0.2.7 Analyse (a2-a18)."""
from __future__ import annotations

import sys
import os


def _boot_phase(label: str) -> None:
    """Flush a short milestone only when explicitly diagnosing Windows startup."""
    if os.environ.get("DWM_CRASH_DIAG") == "1":
        sys.stderr.write("[DWM-BOOT] " + label + "\n")
        sys.stderr.flush()


def main() -> int:
    _boot_phase("01 Python launched, before Qt import: " + sys.version.split()[0])
    try:
        from PySide6.QtWidgets import QApplication, QMessageBox
    except ImportError:
        print('PySide6 mangler. Kjør: py -m pip install -r requirements-gui.txt', file=sys.stderr)
        return 2
    _boot_phase("02 PySide6 imported, before DWM bootstrap")
    from gui_qt.bootstrap_v0113_a1 import install
    install()
    _boot_phase("03 Bootstrap installed, importing DWM GUI classes")
    from gui_qt.main_v020_a6 import DwmMainWindow as _StableDwmMainWindow
    from gui_qt.basic_multijob_v022_a1_2 import DwmMainWindow as _MultiJobDwmMainWindow
    from gui_qt.main_v022_a10 import DwmMainWindow as _A10DwmMainWindow
    from gui_qt.main_v022_a11 import DwmMainWindow as _A11DwmMainWindow
    from gui_qt.main_v022_a12 import DwmMainWindow as _A12DwmMainWindow
    from gui_qt.main_v023_a4 import DwmMainWindow
    from gui_qt.main_v024_a1 import DwmMainWindow as _A1Window
    from gui_qt.main_v024_a2 import DwmMainWindow as _A2Window
    from gui_qt.main_v024_a3 import DwmMainWindow as _A3Window
    from gui_qt.main_v024_a4 import DwmMainWindow as _A4Window
    DwmMainWindow = _A4Window
    from gui_qt.main_v025_a1 import DwmMainWindow as _V025A1Window
    DwmMainWindow = _V025A1Window
    from gui_qt.main_v025_a3 import DwmMainWindow as _V025A3Window
    DwmMainWindow = _V025A3Window
    from gui_qt.run_time_display_v027_a38 import extend_run_time_display
    DwmMainWindow = extend_run_time_display(DwmMainWindow)
    from gui_qt.navigation_v027_a45 import extend_navigation_v45
    DwmMainWindow = extend_navigation_v45(DwmMainWindow)
    from gui_qt.detail_integration_v027_a48 import extend_main
    DwmMainWindow = extend_main(DwmMainWindow)
    if (not issubclass(DwmMainWindow, _StableDwmMainWindow)
            or not issubclass(DwmMainWindow, _MultiJobDwmMainWindow)
            or not issubclass(DwmMainWindow, _A10DwmMainWindow)
            or not issubclass(DwmMainWindow, _A11DwmMainWindow)
            or not issubclass(DwmMainWindow, _A12DwmMainWindow)):
        raise RuntimeError('Enkel flerjobbvisning må utvide det eksisterende Qt-hovedvinduet')
    from gui_qt.canonical_results_v0115_a3 import install_canonical_results_menu
    from gui_qt.start_shell_v020_a1 import install_setup_tab, install_start_navigation
    from gui_qt.production_home_v020_a2 import ProductionStartPage, install_integrated_home
    from gui_qt.depot_profile_v022_a1 import install_depot_profile_controls
    from app.workbench_api_v020_a2 import DwmWorkbenchAPI
    from app.workbench_api_v024_a2 import DwmWorkbenchAPI as _A2WorkbenchAPI
    from app.workbench_api_v024_a3 import DwmWorkbenchAPI as _A3WorkbenchAPI
    DwmWorkbenchAPI = _A3WorkbenchAPI
    # Minimal headless startup doubles have no real Setup API.
    if hasattr(DwmWorkbenchAPI, "save_setup") and hasattr(DwmWorkbenchAPI, "_assert_idle"):
        from app.workbench_api_v027_a27 import DwmWorkbenchAPI
    from gui_qt.appearance_v0110_a3 import apply_appearance
    from gui_qt.qt_startup_policy_v022_a1_14 import select_qt_startup_features

    _boot_phase("04 Imports complete, before QApplication")
    features = select_qt_startup_features(os.environ)
    _boot_phase(
        "Qt startup profile: "
        + ("SAFE" if features.safe_mode else "STABLE")
        + f", file_dialog_filter={int(features.dialog_filter)}"
        + f", popup_filter={int(features.popup_filter)}"
        + f", basic_auto_fit={int(features.basic_auto_fit)}"
    )
    if hasattr(QApplication,'setAttribute'):
        from PySide6.QtCore import Qt
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_DontUseNativeDialogs,True)
    application = QApplication(sys.argv)
    # Install for every Qt modal, including startup warnings and static file dialogs.
    if hasattr(application, 'installEventFilter'):
        from gui_qt.dialog_ownership_v032_a21 import install_dialog_ownership
        install_dialog_ownership(application)
    _boot_phase("05 QApplication created")
    application.setOrganizationName('IKAMR')
    application.setApplicationName('Data Workflow Manager')
    # Migration must precede all persistent API and widget state. The
    # headless startup doubles do not have a native QCoreApplication.
    if hasattr(application, 'aboutToQuit'):
        from app.user_data_v032_a13 import ensure_data_root, migration_summary, MIGRATION, _write_json
        from gui_qt.user_data_v032_a13 import configure_qt_storage
        try:
            local_root = ensure_data_root()
            qt_result = configure_qt_storage(local_root)
            completed, conflicts, merged = migration_summary(local_root)
            notice = local_root / MIGRATION / 'notice.json'
            summary = {'completed': completed, 'conflicts': conflicts,
                       'merged': merged, 'qt_conflicts': qt_result['conflicts']}
            import json
            previous = json.loads(notice.read_text(encoding='utf-8')) if notice.is_file() else {}
            if summary != previous and (conflicts or qt_result['conflicts'] or merged):
                QMessageBox.warning(None, 'Migrering av DWM-data',
                    'Eksisterende data er bevart. Ved konflikter er gjeldende verdi beholdt, '
                    'og eldre verdi ligger i sikkerhetskopien. Se Setup – Generelt – Datamappe.\n\n'
                    + str(local_root / MIGRATION))
            if summary != previous:
                _write_json(notice, summary)
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(None, 'Migrering av DWM-data stoppet',
                'Ingen sikkerhetskopier er slettet. Lukk alle DWM-instanser og kontroller '
                'datamappen før nytt forsøk.\n\n' + str(exc))
            return 1
    # Complete local registration after data migration, before the runtime
    # identity provider/API, main window, joblist or any queued work exists.
    if hasattr(application, 'aboutToQuit'):
        from gui_qt.startup_user_profile_v032_a22 import require_startup_registration
        if not require_startup_registration(application):
            return 0
        from noark5_workflow.reporting.report_cleanup_v032_a23 import schedule_cleanup_retry
        schedule_cleanup_retry()
    shutdown_monitor = None
    if hasattr(application, 'aboutToQuit'):
        from gui_qt.shutdown_diagnostics_v031_a7 import install as install_shutdown
        shutdown_monitor = install_shutdown(application)
    _boot_phase("06 Before DwmWorkbenchAPI construction")
    api = DwmWorkbenchAPI()
    _boot_phase("07 DwmWorkbenchAPI constructed")
    _boot_phase("08 Before applying appearance")
    apply_appearance(application, api.settings)
    _boot_phase("09 Appearance applied")
    if features.dialog_filter:
        from gui_qt.file_dialog_contrast_v022_a1_10 import install_file_dialog_navigation_contrast
        install_file_dialog_navigation_contrast(application)
    _boot_phase("10 File-dialog filter stage complete")
    install_setup_tab()
    from gui_qt.format_assessment_layout_v026_a2 import install_format_assessment_layout
    install_format_assessment_layout()
    from gui_qt.setup_reset_v022_a1_5 import install_setup_reset_actions
    install_setup_reset_actions()
    _boot_phase("11 Setup hooks installed, before main-window construction")
    window = DwmMainWindow(api)
    if not features.basic_auto_fit:
        window._v022_fit_ready = False
        fit_control = getattr(window, 'v022_fit_window_button', None)
        if fit_control is not None:
            fit_control.hide()
    from gui_qt.active_log_v027_a18 import install_active_run_log
    install_active_run_log(window)
    _boot_phase("12 Main window constructed")
    if hasattr(window, '_toolbar'):
        from gui_qt.advanced_splitter_v027_a16 import install_visible_run_history_splitter
        install_visible_run_history_splitter(window)
        from gui_qt.batch_discovery_v027_a11 import install_setup_a11, install_batch_discovery
        install_setup_a11()
        from gui_qt.depot_process_v027_a1 import install_depot_process_results_class
        install_depot_process_results_class(window)
        from gui_qt.setup_tool_health_v024_a5 import install_tool_health_setup
        install_tool_health_setup()
    install_canonical_results_menu(window)
    _boot_phase("13 Result navigation installed")
    window.v020_start_page_factory = ProductionStartPage
    install_start_navigation(window)
    _boot_phase("14 Start navigation installed")
    install_integrated_home(window)
    _boot_phase("15 Integrated home installed")
    if not install_depot_profile_controls(window):
        QMessageBox.warning(window, 'Depotprofil',
                            'Rapporteringsarbeidsflaten mangler. Depotprofil kan ikke åpnes.')
    if hasattr(window, '_toolbar'):
        from gui_qt.analysis_workspace_v027_a2 import install_analysis_workspace
        install_analysis_workspace(window)
        from gui_qt.analysis_workspace_v027_a3 import install_analysis_workspace_v3
        install_analysis_workspace_v3(window)
        from gui_qt.analysis_workspace_v027_a4 import install_analysis_workspace_v4
        install_analysis_workspace_v4(window)
        from gui_qt.noark_object_browser_v027_a5 import install_analysis_workspace_v5
        install_analysis_workspace_v5(window)
        from gui_qt.noark5_document_workbench_v027_a6 import install_analysis_workspace_v6
        install_analysis_workspace_v6(window)
        from gui_qt.noark5_format_overview_v027_a7 import install_analysis_workspace_v7
        install_analysis_workspace_v7(window)
        from gui_qt.noark5_format_overview_v027_a8 import install_analysis_workspace_v8
        install_analysis_workspace_v8(window)
        from gui_qt.noark5_format_overview_v027_a9 import install_analysis_workspace_v9
        install_analysis_workspace_v9(window)
        if getattr(window, "_analysis_v027_a9_installed", False):
            from gui_qt.knowledge_v027_a27 import install_knowledge_setup, install_analysis_workspace_v27
            install_knowledge_setup()
            install_analysis_workspace_v27(window)
            if getattr(window, "_analysis_v027_a27_installed", False):
                from gui_qt.knowledge_v027_a28 import install_analysis_workspace_v28
                install_analysis_workspace_v28(window)
                if getattr(window, "_analysis_v027_a28_installed", False):
                    from gui_qt.workshop_analysis_v027_a29 import install_analysis_workspace_v29
                    install_analysis_workspace_v29(window)
                    if getattr(window, "_analysis_v027_a29_installed", False):
                        from gui_qt.collection_workspace_v027_a31 import install_analysis_workspace_v31
                        install_analysis_workspace_v31(window)
                        if getattr(window, "_analysis_v027_a31_installed", False):
                            from gui_qt.professional_status_v027_a33 import install_analysis_workspace_v33
                            install_analysis_workspace_v33(window)
                            if getattr(window, "_analysis_v027_a33_installed", False):
                                from gui_qt.multijob_analysis_v027_a34 import install_analysis_workspace_v34
                                install_analysis_workspace_v34(window)
                                if getattr(window, "_analysis_v027_a34_installed", False):
                                    from gui_qt.workshop_v027_a37 import install_workshop_v37
                                    install_workshop_v37(window)
        if getattr(window, "_analysis_v027_a37_installed", False):
            from gui_qt.individual_analysis_v027_a46 import install_individual_analysis_v46
            install_individual_analysis_v46(window)
        install_batch_discovery(window)
        from gui_qt.navigation_v027_a45 import install_navigation_v45
        install_navigation_v45(window)
        if getattr(window, "_analysis_v027_a46_installed", False):
            from gui_qt.detail_integration_v027_a48 import install as install_detail_viewer
            install_detail_viewer(window)
            if getattr(window, "_a45_navigation_installed", False):
                from gui_qt.validation_workspace_v030_a1 import install as install_validation
                install_validation(window)
        # a4: preserve all existing Analyse features and restore an explicit
        # entry to the separate v0.2.8 PUID/filter/copy workspace.
        from gui_qt.puid_export_v030_a4 import install as install_puid_export
        install_puid_export(window)
        from gui_qt.job_portability_v030_a14 import install as install_job_portability
        install_job_portability(window)
        if hasattr(api, "run_log_history") and hasattr(api, "operation_history"):
            from gui_qt.context_log_v030_a18 import install_context_log
            install_context_log(window, api)
    if features.popup_filter:
        from gui_qt.combobox_popup_v020_a2 import install_dropdown_positioning
        install_dropdown_positioning(application, window)
    _boot_phase("16 Optional popup filter stage complete")
    from gui_qt.font_scale_v030_a24 import install as install_font_scale
    if not features.safe_mode:
        install_font_scale(application, window)
    _boot_phase("17 Before window.show")
    window.show()
    _boot_phase("18 window.show completed")
    if hasattr(window, '_toolbar') and os.environ.get('DWM_SAFE_MODE') != '1':
        from gui_qt.tool_health_startup_v024_a5 import schedule_tool_check
        schedule_tool_check(window, api)
    if len(sys.argv) > 1:
        try:
            window.open_job_list(sys.argv[1])
        except Exception as exc:
            QMessageBox.warning(window, 'Kunne ikke åpne jobbliste', str(exc))
    if shutdown_monitor is not None:
        from gui_qt.shutdown_diagnostics_v031_a7 import attach as attach_shutdown
        attach_shutdown(window, api, shutdown_monitor)
    _boot_phase("19 Entering Qt event loop")
    code = application.exec()
    if shutdown_monitor is not None:
        shutdown_monitor.returned(code)
    _boot_phase("20 Qt event loop returned with code " + str(code))
    return code


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as exc:
        from app.context_log_v030_a18 import ContextJournal
        ContextJournal().record("startup.exception", status="error",
                                message=type(exc).__name__ + ": " + str(exc))
        raise
