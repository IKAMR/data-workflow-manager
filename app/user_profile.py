from __future__ import annotations

import json
import os
import re
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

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


def validate_organization(organization: str, short_name: str) -> None:
    for value, label, maximum in ((organization, "Organisasjon", 250), (short_name, "Organisasjon kortnavn", 80)):
        if not isinstance(value,str) or len(value.strip()) > maximum or any(ord(c)<32 for c in value):
            raise ValueError("Ugyldig " + label.lower())
    if not organization.strip() or not short_name.strip():
        raise ValueError("Organisasjon og organisasjon kortnavn må fylles ut.")


def load_user_profile(path: Path | None = None) -> UserProfile | None:
    path = Path(path) if path is not None else profile_path()
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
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
        if result.organization or result.organization_short_name:
            validate_organization(result.organization, result.organization_short_name)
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
        validate_organization(org, short)
    result = UserProfile(user_id, name.strip(), username.strip(), email.strip(), org.strip(), short.strip())
    payload = {
        "file_type": FILE_TYPE,
        "format_version": FORMAT_VERSION,
        "profile": asdict(result),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result
