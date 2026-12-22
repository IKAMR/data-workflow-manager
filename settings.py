from __future__ import annotations

import json
from pathlib import Path

from app.user_data_v032_a13 import data_root, ensure_data_root, _write_json

CONFIG_PATH = data_root() / "config.json"
_INITIAL_CONFIG_PATH = CONFIG_PATH


def config_path(override=None) -> Path:
    """Respect explicit paths used by isolated tools/tests; migrate real defaults."""
    value = CONFIG_PATH if override is None else Path(override)
    if value != _INITIAL_CONFIG_PATH:
        return Path(value)
    return ensure_data_root() / "config.json"


def write_config_at(path, data):
    _write_json(Path(path), data)


DEFAULT_CONFIG = {
    "execution_backend": "local",
    "remote_endpoint": "",
    "shared_storage_root": "",
    "temp_dir": "",
    "run_log_dir": "",
    "setup_dir": "",
    "job_list_dir": "",
    "app_work_subfolder": "dwm",
    "log_level": "INFO",
    "enabled_log_sinks": ["text_run_log", "premis"],
    "operation_visibility": 2,
    "appearance_mode": "system",
    "qt_accent_color": "system",
    "qt_palette_preset": "",
    "qt_custom_colors": {},
    "qt_popup_placement": "auto",
    "left_source_height": 170,
    "font_offset": 0,
    "restore_main_window_position": True,
    "restore_main_window_size": True,
    "restore_main_window_maximized": True,
    "main_window_x": None,
    "main_window_y": None,
    "main_window_width": None,
    "main_window_height": None,
    "main_window_maximized": False,
    "copy_run_log_to_work_operations": True,
    "last_noark_source_dir": "",
    "last_source_extraction_dir": "",
    "recent_source_extraction_dirs": [],
    "recent_storage_role_paths": {},
    "last_profile_id": "",
    "last_ingest_user_profile_file": "",
    "last_dias_output_dir": "",
    "last_mets_import_dir": "",
    "last_dias_add_file_dir": "",
    "last_dias_add_folder_dir": "",
    "last_setup_dir": "",
    "last_job_list_file": "",
    "last_job_list_dir": "",
    "recent_job_list_dirs": [],
    "recent_job_list_files": [],
    "storage_layout_profile": "standard_enkel",
    "storage_layout_profile_selected": False,
    "noark5_discovery_workflow": "noark5_standard",
    "format_assessment_source": "nasjonalarkivet_2026_11_10",
    "knowledge_bundle_path": "",
    "knowledge_language": "NO-BM",
    "custom_workflow_sequences": [],
    "enable_premis_provenance": True,
    "premis_output_dir": "",
    "premis_agent_identifier": "username",
    "batch_execution_mode": "auto",
    "batch_max_workers": 0,
    "last_report_output_dir": "",
    "arkade5_cli_path": "",
    "sf_executable": "",
    "arkade5_output_subfolder": "arkade5_<ver>",
    "receiving_setup_file": "",
    "last_receiving_root": "",
    "last_receiving_info_xml": "",
    "last_ingest_disk": "",
    "last_ingest_group": "",
    # v0.2.2-a1.5: new installations and a full Setup reset start in
    # Enkel modus, on Kontroll, independently of the chosen depot profile.
    "ui_work_profile": "control",
    "ui_startup_mode": "basic",
    "ui_startup_page": "control",
    "ui_visible_sections": ["control"],
    "ui_area_visibility": 0,
}

def load_config() -> dict:
    data = dict(DEFAULT_CONFIG)
    path = config_path()
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data.update(loaded)
        except (OSError, json.JSONDecodeError):
            pass
    return data

def save_config(changes: dict) -> dict:
    data = load_config()
    data.update(changes)
    write_config_at(config_path(), data)
    return data
