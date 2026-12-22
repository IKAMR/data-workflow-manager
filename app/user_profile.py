from __future__ import annotations

import json
import os
import re
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

FILE_TYPE = "noark5-workflow-manager-user-profile"
FORMAT_VERSION = 1
_USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")


@dataclass(frozen=True)
class UserProfile:
    user_id: str
    name: str
    username: str
    email: str
    organization: str = ""
    organization_short_name: str = ""

    @property
    def is_complete(self) -> bool:
        return bool(self.name.strip() and self.username.strip() and self.email.strip())

    @property
    def organization_complete(self) -> bool:
        return bool(self.organization.strip() and self.organization_short_name.strip())

    @property
    def registration_complete(self) -> bool:
        """Required desktop registration; legacy identity completeness is unchanged."""
        return self.is_complete and self.organization_complete

    def log_identity(self) -> dict[str, str]:
        """Stable identity fields suitable for future log/job provenance."""
        return {
            "user_id": self.user_id,
            "username": self.username,
            "name": self.name,
            "email": self.email,
        }


def user_data_dir() -> Path:
    """Compatibility entry point for the unified per-user data store."""
    from app.user_data_v032_a13 import ensure_data_root
    return ensure_data_root()


def profile_path() -> Path:
    return user_data_dir() / "user-profile.json"


def validate_profile_fields(name: str, username: str, email: str) -> None:
    name = name.strip()
    username = username.strip()
    email = email.strip()
    if not name:
        raise ValueError("Navn må fylles ut.")
    if not username:
        raise ValueError("Brukernavn må fylles ut.")
    if not _USERNAME_RE.fullmatch(username):
        raise ValueError("Brukernavn kan bare inneholde bokstaver, tall, punktum, bindestrek og understrek.")
    if not email or "@" not in email or email.startswith("@") or email.endswith("@"):
        raise ValueError("E-postadressen ser ikke gyldig ut.")


def validate_organization(organization: str, short_name: str, *, required: bool = True) -> None:
    for value, label, maximum in ((organization, "Organisasjon", 250), (short_name, "Organisasjon kortnavn", 80)):
        if not isinstance(value,str) or len(value.strip()) > maximum or any(ord(c)<32 for c in value):
            raise ValueError("Ugyldig " + label.lower())
    if required and (not organization.strip() or not short_name.strip()):
        raise ValueError("Organisasjon og organisasjon kortnavn må fylles ut.")


def load_user_profile(path: Path | None = None) -> UserProfile | None:
    path = Path(path) if path is not None else profile_path()
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    if payload.get("file_type") != FILE_TYPE or payload.get("format_version") != FORMAT_VERSION:
        return None
    profile = payload.get("profile")
    if not isinstance(profile, dict):
        return None
    try:
        result = UserProfile(
            user_id=str(profile["user_id"]),
            name=str(profile["name"]),
            username=str(profile["username"]),
            email=str(profile["email"]),
            organization=str(profile.get("organization") or ""),
            organization_short_name=str(profile.get("organization_short_name") or ""),
        )
        uuid.UUID(result.user_id)
        validate_profile_fields(result.name, result.username, result.email)
        validate_organization(result.organization, result.organization_short_name, required=False)
    except (KeyError, TypeError, ValueError):
        return None
    return result


def save_user_profile(
    name: str,
    username: str,
    email: str,
    *,
    path: Path | None = None,
    existing: UserProfile | None = None,
    organization: str | None = None,
    organization_short_name: str | None = None,
) -> UserProfile:
    validate_profile_fields(name, username, email)
    path = Path(path) if path is not None else profile_path()
    current = existing if existing is not None else load_user_profile(path)
    user_id = current.user_id if current is not None else str(uuid.uuid4())
    # Legacy callers preserve the existing organization; no hard-coded default.
    org = organization if organization is not None else (current.organization if current else "")
    short = organization_short_name if organization_short_name is not None else (current.organization_short_name if current else "")
    if organization is not None or organization_short_name is not None or org or short:
        validate_organization(org, short, required=organization is not None or organization_short_name is not None)
    result = UserProfile(user_id, name.strip(), username.strip(), email.strip(), org.strip(), short.strip())
    payload = {
        "file_type": FILE_TYPE,
        "format_version": FORMAT_VERSION,
        "profile": asdict(result),
    }
    from app.user_data_v032_a13 import _write_json
    _write_json(path, payload)
    return result


def require_registered_profile(register: Callable[[], bool], *, path: Path | None = None) -> bool:
    """Gate desktop startup using the existing persisted local identity.

    The caller supplies its own editor (Qt today). Cancelling never opens the
    workspace; acceptance must be confirmed by re-reading the stored profile.
    Never replace an unreadable/invalid existing identity as first registration.
    """
    path = Path(path) if path is not None else profile_path()
    from app.user_data_v032_a13 import _safe
    try:
        _safe(path)
    except FileNotFoundError:
        previous = None
    else:
        previous = load_user_profile(path)
        if previous is None:
            raise ValueError("Eksisterende brukerprofil kan ikke leses. Behold filen og gjenopprett den før oppstart.")
    if previous is not None and previous.registration_complete:
        return True
    if not register():
        return False
    _safe(path)
    saved = load_user_profile(path)
    if saved is None or not saved.registration_complete:
        raise ValueError("Komplett brukerprofil ble ikke lagret.")
    if previous is not None and saved.user_id != previous.user_id:
        raise ValueError("Eksisterende bruker-ID ble endret. Gjenopprett brukerprofilen før oppstart.")
    return True
