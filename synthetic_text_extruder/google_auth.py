"""Shared Google OAuth for Gmail, Drive, Docs, Calendar, and Tasks tools."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from .config import (
    expand_path,
    is_legacy_gmail_token_path,
    load_config,
    normalize_google_workspace_cfg,
    save_config,
)

logger = logging.getLogger(__name__)

GMAIL_MODIFY = "https://www.googleapis.com/auth/gmail.modify"
GMAIL_READONLY = "https://www.googleapis.com/auth/gmail.readonly"
DRIVE = "https://www.googleapis.com/auth/drive"
DRIVE_READONLY = "https://www.googleapis.com/auth/drive.readonly"
DRIVE_FILE = "https://www.googleapis.com/auth/drive.file"
DOCUMENTS = "https://www.googleapis.com/auth/documents"
DOCUMENTS_READONLY = "https://www.googleapis.com/auth/documents.readonly"
CALENDAR = "https://www.googleapis.com/auth/calendar"
CALENDAR_EVENTS = "https://www.googleapis.com/auth/calendar.events"
TASKS = "https://www.googleapis.com/auth/tasks"
TASKS_READONLY = "https://www.googleapis.com/auth/tasks.readonly"

# One consent covers all official Google tools. drive.readonly finds existing
# files; drive.file lets the app create files it owns.
GOOGLE_SCOPES = [
    GMAIL_MODIFY,
    DRIVE_READONLY,
    DRIVE_FILE,
    DOCUMENTS,
    CALENDAR_EVENTS,
    TASKS,
]

SCOPE_SUPERSETS: dict[str, tuple[str, ...]] = {
    GMAIL_READONLY: (GMAIL_MODIFY, GMAIL_READONLY, "https://mail.google.com/"),
    GMAIL_MODIFY: (GMAIL_MODIFY, "https://mail.google.com/"),
    DRIVE_READONLY: (DRIVE, DRIVE_READONLY),
    DRIVE_FILE: (DRIVE, DRIVE_FILE),
    DOCUMENTS_READONLY: (DOCUMENTS, DOCUMENTS_READONLY),
    DOCUMENTS: (DOCUMENTS,),
    CALENDAR_EVENTS: (CALENDAR, CALENDAR_EVENTS),
    TASKS_READONLY: (TASKS, TASKS_READONLY),
    TASKS: (TASKS,),
}

SCOPE_PRODUCTS: list[tuple[str, tuple[str, ...]]] = [
    ("Gmail", (GMAIL_MODIFY, GMAIL_READONLY, "https://mail.google.com/")),
    ("Drive", (DRIVE, DRIVE_READONLY, DRIVE_FILE)),
    ("Docs", (DOCUMENTS, DOCUMENTS_READONLY)),
    ("Calendar", (CALENDAR, CALENDAR_EVENTS)),
    ("Tasks", (TASKS, TASKS_READONLY)),
]

DEFAULT_TOKEN_REL = ".synthetic-text-extruder/google_workspace_token.json"
DEFAULT_CLIENT_REL = ".synthetic-text-extruder/google_oauth_client.json"
PREVIOUS_TOKEN_REL = ".retro-98-ai-creator/google_workspace_token.json"
LEGACY_TOKEN_REL = ".retro-98-ai-creator/gmail_token.json"
MAX_OAUTH_JSON_BYTES = 256 * 1024
CONNECT_HINT = (
    "Google Workspace is not authorized. Open Settings → Gemini → "
    "Google Workspace and click Connect Google Workspace after saving your "
    "OAuth client JSON path."
)


def _google_section(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = cfg or load_config()
    return normalize_google_workspace_cfg(cfg)


def token_path(cfg: dict[str, Any] | None = None) -> Path:
    section = _google_section(cfg)
    rel = (section.get("token_path") or DEFAULT_TOKEN_REL).strip() or DEFAULT_TOKEN_REL
    if is_legacy_gmail_token_path(rel):
        rel = DEFAULT_TOKEN_REL
    return expand_path(rel)


def _legacy_token_paths() -> list[Path]:
    return [expand_path(PREVIOUS_TOKEN_REL), expand_path(LEGACY_TOKEN_REL)]


def credentials_path(cfg: dict[str, Any] | None = None) -> Path | None:
    section = _google_section(cfg)
    raw = (section.get("credentials_path") or "").strip()
    if not raw:
        return None
    return expand_path(raw)


def granted_scopes(creds: Any | None) -> list[str]:
    if creds is None:
        return []
    raw = getattr(creds, "scopes", None) or []
    out: list[str] = []
    for item in raw:
        scope = str(item).strip()
        if scope and scope not in out:
            out.append(scope)
    return out


def has_scope(creds: Any | None, required: str) -> bool:
    granted = set(granted_scopes(creds))
    if required in granted:
        return True
    return any(alt in granted for alt in SCOPE_SUPERSETS.get(required, ()))


def granted_products(creds: Any | None) -> list[str]:
    granted = set(granted_scopes(creds))
    names: list[str] = []
    for name, scopes in SCOPE_PRODUCTS:
        if any(scope in granted for scope in scopes):
            names.append(name)
    return names


def missing_requested_scopes(creds: Any | None) -> list[str]:
    return [scope for scope in GOOGLE_SCOPES if not has_scope(creds, scope)]


def _client_info_from_file(path: Path | None) -> dict[str, str]:
    """Extract client_id / client_secret / token_uri from an OAuth client JSON if available."""
    candidates: list[Path] = []
    if path is not None:
        candidates.append(path)
    default_client = expand_path(DEFAULT_CLIENT_REL)
    if default_client not in candidates:
        candidates.append(default_client)
    for cand in candidates:
        if not cand.is_file():
            continue
        try:
            data = json.loads(cand.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(data, dict):
            continue
        for key in ("installed", "web"):
            block = data.get(key)
            if isinstance(block, dict) and str(block.get("client_id") or "").strip():
                return {
                    "client_id": str(block.get("client_id") or "").strip(),
                    "client_secret": str(block.get("client_secret") or "").strip(),
                    "token_uri": str(block.get("token_uri") or "https://oauth2.googleapis.com/token").strip(),
                }
    return {}


def _normalize_token_dict(
    raw: dict[str, Any],
    *,
    client_fallback: dict[str, str] | None = None,
) -> dict[str, Any]:
    info = dict(raw)
    if not info.get("token") and info.get("access_token"):
        info["token"] = info["access_token"]
    if not isinstance(info.get("scopes"), list) and isinstance(info.get("scope"), str):
        parsed_scopes = [s.strip() for s in info["scope"].split() if s.strip()]
        if parsed_scopes:
            info["scopes"] = parsed_scopes
    if client_fallback:
        for field in ("client_id", "client_secret", "token_uri"):
            if not str(info.get(field) or "").strip() and client_fallback.get(field):
                info[field] = client_fallback[field]
    if not str(info.get("token_uri") or "").strip():
        info["token_uri"] = "https://oauth2.googleapis.com/token"
    return info


def _load_stored_credentials(
    path: Path,
    cfg: dict[str, Any] | None = None,
) -> Any | None:
    if not path.is_file():
        return None
    try:
        from google.oauth2.credentials import Credentials

        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return None
        fallback = _client_info_from_file(credentials_path(cfg) if cfg else None)
        info = _normalize_token_dict(raw, client_fallback=fallback)
        stored_scopes = info.get("scopes")
        scopes = (
            [str(s).strip() for s in stored_scopes if str(s).strip()]
            if isinstance(stored_scopes, list) and stored_scopes
            else list(GOOGLE_SCOPES)
        )
        has_refresh_fields = bool(
            str(info.get("refresh_token") or "").strip()
            and str(info.get("client_id") or "").strip()
            and str(info.get("client_secret") or "").strip()
        )
        if has_refresh_fields:
            if isinstance(stored_scopes, list) and stored_scopes:
                return Credentials.from_authorized_user_info(info)
            return Credentials.from_authorized_user_info(info, scopes)
        tok = str(info.get("token") or "").strip()
        if tok:
            return Credentials(
                token=tok,
                refresh_token=str(info.get("refresh_token") or "").strip() or None,
                token_uri=str(info.get("token_uri") or "https://oauth2.googleapis.com/token"),
                client_id=str(info.get("client_id") or "").strip() or None,
                client_secret=str(info.get("client_secret") or "").strip() or None,
                scopes=scopes,
            )
        return None
    except Exception as exc:  # noqa: BLE001
        logger.info("Could not load Google token: %s", exc)
        return None


def _atomic_write_text(path: Path, content: str) -> None:
    import os
    import uuid

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with tmp.open("w", encoding="utf-8") as fh:
            fh.write(content)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                pass
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def _save_credentials(creds: Any, path: Path) -> None:
    serialized = creds.to_json()
    if not getattr(creds, "refresh_token", None) and path.is_file():
        try:
            prev = json.loads(path.read_text(encoding="utf-8"))
            cur = json.loads(serialized)
            if (
                isinstance(prev, dict)
                and isinstance(cur, dict)
                and str(prev.get("refresh_token") or "").strip()
                and not str(cur.get("refresh_token") or "").strip()
            ):
                cur["refresh_token"] = prev["refresh_token"]
                serialized = json.dumps(cur, indent=2)
        except Exception:  # noqa: BLE001
            pass
    _atomic_write_text(path, serialized)


def _refresh_credentials(creds: Any) -> Any:
    from google.auth.transport.requests import Request

    if creds and (creds.expired or not getattr(creds, "token", None)) and creds.refresh_token:
        creds.refresh(Request())
    return creds


def _get_google_credentials_detail(
    cfg: dict[str, Any] | None = None,
    *,
    required_scopes: list[str] | None = None,
) -> tuple[Any | None, bool]:
    """Return ``(credentials, refresh_revoked)``."""
    cfg = cfg or load_config()
    path = token_path(cfg)
    creds = _load_stored_credentials(path)
    if not creds and path == expand_path(DEFAULT_TOKEN_REL):
        for legacy in _legacy_token_paths():
            if legacy == path:
                continue
            creds = _load_stored_credentials(legacy)
            if creds and (getattr(creds, "valid", False) or getattr(creds, "refresh_token", None)):
                _save_credentials(creds, path)
                break
    if not creds:
        return None, False
    if not creds.valid:
        if not getattr(creds, "refresh_token", None):
            logger.info("Google token expired and no refresh token is stored.")
            return None, True
        try:
            creds = _refresh_credentials(creds)
        except Exception as exc:  # noqa: BLE001
            from google.auth.exceptions import RefreshError

            revoked = isinstance(exc, RefreshError)
            logger.info("Google token refresh failed (revoked=%s): %s", revoked, exc)
            return None, revoked
        if creds and creds.valid:
            _save_credentials(creds, path)
    if not (creds and creds.valid):
        return None, False
    for scope in required_scopes or []:
        if not has_scope(creds, scope):
            return None, False
    return creds, False


def get_google_credentials(
    cfg: dict[str, Any] | None = None,
    *,
    required_scopes: list[str] | None = None,
) -> Any | None:
    """Return valid Google credentials, refreshing the token file when needed."""
    creds, _revoked = _get_google_credentials_detail(
        cfg, required_scopes=required_scopes
    )
    return creds


def classify_google_oauth_json(data: Any) -> str:
    """Distinguish an authorized user token JSON from a Google Cloud OAuth client JSON."""
    if not isinstance(data, dict):
        return "unknown"
    for key in ("installed", "web"):
        block = data.get(key)
        if isinstance(block, dict) and str(block.get("client_id") or "").strip():
            return "client"
    has_token_field = bool(
        str(data.get("refresh_token") or "").strip()
        or str(data.get("token") or "").strip()
        or str(data.get("access_token") or "").strip()
    )
    if (
        str(data.get("type") or "").strip().lower() == "authorized_user"
        or has_token_field
    ):
        return "token"
    return "unknown"


def import_google_oauth_json(
    raw_json: str,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Import either an authorized token JSON or an OAuth client JSON into private app storage.

    Returns a dict with ``kind`` (``'token'`` or ``'client'``), ``ok``, and updated auth status.
    """
    text = str(raw_json or "").strip()
    if not text:
        return {"ok": False, "error": "Selected JSON file is empty."}
    if len(text.encode("utf-8")) > MAX_OAUTH_JSON_BYTES:
        return {"ok": False, "error": "OAuth JSON file is too large (max 256 KB)."}
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        return {"ok": False, "error": f"Invalid JSON file: {exc}"}

    kind = classify_google_oauth_json(parsed)
    cfg = cfg or load_config()

    if kind == "token":
        dest = token_path(cfg)
        fallback = _client_info_from_file(credentials_path(cfg))
        normalized = _normalize_token_dict(parsed, client_fallback=fallback)
        if not str(normalized.get("refresh_token") or "").strip() and dest.is_file():
            try:
                prev = json.loads(dest.read_text(encoding="utf-8"))
                if isinstance(prev, dict) and str(prev.get("refresh_token") or "").strip():
                    normalized["refresh_token"] = prev["refresh_token"]
            except Exception:  # noqa: BLE001
                pass
        _atomic_write_text(dest, json.dumps(normalized, indent=2))
        status = google_auth_status(cfg)
        if not status.get("authorized"):
            return {
                "ok": False,
                "kind": "token",
                **status,
                "error": (
                    "Token file was saved, but Google could not validate or refresh it. "
                    "It may be expired or revoked — import a fresh token or use an OAuth client JSON to reconnect."
                ),
            }
        products = status.get("granted_products") or []
        summary = f" ({', '.join(products)})" if products else ""
        return {
            **status,
            "ok": True,
            "kind": "token",
            "path": str(dest),
            "message": (
                f"Google Workspace token imported into private storage{summary}. "
                "You can safely delete the copy from Downloads."
            ),
        }

    if kind == "client":
        dest = expand_path(DEFAULT_CLIENT_REL)
        _atomic_write_text(dest, json.dumps(parsed, indent=2))
        updated_cfg = save_config(
            {"google_workspace": {"credentials_path": DEFAULT_CLIENT_REL}},
            existing=cfg,
        )
        status = google_auth_status(updated_cfg)
        return {
            **status,
            "ok": True,
            "kind": "client",
            "path": str(dest),
            "message": (
                "OAuth client JSON imported into private storage. "
                "Tap Connect Google Workspace to sign in (you can safely delete the Downloads copy)."
            ),
        }

    return {
        "ok": False,
        "error": (
            "Unrecognized JSON file. Pick either a Google Cloud OAuth client JSON "
            "(containing an 'installed' or 'web' section) or an authorized "
            "google_workspace_token.json file."
        ),
    }


def clear_google_credentials(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Remove stored OAuth token and app-private client JSON copy."""
    cfg = cfg or load_config()
    tpath = token_path(cfg)
    if tpath.is_file():
        try:
            tpath.unlink()
        except OSError as exc:
            logger.warning("Could not remove token file %s: %s", tpath, exc)
    private_client = expand_path(DEFAULT_CLIENT_REL)
    if private_client.is_file():
        try:
            private_client.unlink()
        except OSError as exc:
            logger.warning("Could not remove client file %s: %s", private_client, exc)
    updated_cfg = save_config(
        {"google_workspace": {"credentials_path": None, "_clear_credentials": True}},
        existing=cfg,
    )
    status = google_auth_status(updated_cfg)
    return {
        **status,
        "ok": True,
        "message": "Google Workspace credentials removed from app storage.",
    }


def google_auth_status(
    cfg: dict[str, Any] | None = None,
    *,
    verify_online: bool = False,
) -> dict[str, Any]:
    """Report whether Google OAuth is configured, authorized, and which scopes landed.

    By default this inspects private storage locally (fast, non-blocking, safe on
    cold/background mobile startup); live token refresh runs when a Workspace tool
    executes or when ``verify_online=True`` is requested explicitly.
    """
    cfg = cfg or load_config()
    creds_path = credentials_path(cfg)
    path = token_path(cfg)
    stored = _load_stored_credentials(path)
    if not stored and path == expand_path(DEFAULT_TOKEN_REL):
        for legacy in _legacy_token_paths():
            if legacy == path:
                continue
            cand = _load_stored_credentials(legacy)
            if cand and (getattr(cand, "valid", False) or getattr(cand, "refresh_token", None)):
                _save_credentials(cand, path)
                stored = cand
                break
    has_refresh = bool(stored and getattr(stored, "refresh_token", None))
    if verify_online:
        creds, refresh_revoked = _get_google_credentials_detail(cfg)
        authorized = creds is not None or (has_refresh and not refresh_revoked)
        active = creds or stored
    else:
        has_live_access = bool(
            stored
            and getattr(stored, "token", None)
            and (getattr(stored, "valid", False) or not getattr(stored, "expired", False))
        )
        authorized = bool(stored and (has_refresh or has_live_access))
        active = stored
    granted = granted_scopes(active)
    has_client = creds_path is not None and creds_path.is_file()
    has_token = stored is not None or path.is_file()
    return {
        "ok": True,
        "configured": has_client or authorized,
        "has_client_json": has_client,
        "has_token": has_token,
        "authorized": authorized,
        "has_refresh_token": has_refresh,
        "credentials_path": str(creds_path) if creds_path else "",
        "token_path": str(path),
        "requested_scopes": list(GOOGLE_SCOPES),
        "granted_scopes": granted,
        "granted_products": granted_products(active) if granted else [],
        "missing_scopes": missing_requested_scopes(active) if granted else list(GOOGLE_SCOPES),
    }


def authorize_google(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Run the desktop OAuth flow (opens the system browser).

    Requires credentials_path in config pointing to a Google OAuth client JSON file.
    Requests Gmail, Drive, Docs, Calendar, and Tasks scopes on one token.
    """
    cfg = cfg or load_config()
    creds_path = credentials_path(cfg)
    if creds_path is None:
        return {
            "ok": False,
            "error": (
                "Google Workspace OAuth client JSON path is not set. Pick "
                "credentials in Settings → Gemini → Google Workspace, then connect."
            ),
        }
    if not creds_path.is_file():
        return {
            "ok": False,
            "error": f"Google Workspace credentials file not found: {creds_path}",
        }

    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        return {
            "ok": False,
            "error": (
                "google-auth-oauthlib is not installed. "
                "Run: python -m pip install google-api-python-client google-auth-oauthlib"
            ),
        }

    path = token_path(cfg)
    try:
        flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), GOOGLE_SCOPES)
        creds = flow.run_local_server(
            port=0,
            open_browser=True,
            success_message=(
                "Google Workspace connected! Close this tab to return to Synthetic Text Extruder."
            ),
            access_type="offline",
            prompt="consent",
            include_granted_scopes="true",
        )
        if not getattr(creds, "refresh_token", None):
            logger.warning("Google authorization did not return a refresh token.")
        _save_credentials(creds, path)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Google authorization failed: %s", exc)
        return {"ok": False, "error": str(exc)}

    products = granted_products(creds)
    missing = missing_requested_scopes(creds)
    message = "Google Workspace authorized successfully."
    if products:
        message = f"Google Workspace authorized ({', '.join(products)})."
    if missing:
        message += " Reconnect if a product you need was not granted."

    return {
        "ok": True,
        "authorized": True,
        "token_path": str(path),
        "granted_scopes": granted_scopes(creds),
        "granted_products": products,
        "missing_scopes": missing,
        "message": message,
    }


def build_google_service(
    api_name: str,
    api_version: str,
    cfg: dict[str, Any] | None = None,
    *,
    required_scopes: list[str] | None = None,
) -> Any:
    try:
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise RuntimeError(
            "google-api-python-client is not installed. "
            "Run: python -m pip install google-api-python-client google-auth-oauthlib"
        ) from exc

    creds = get_google_credentials(cfg)
    if creds is None:
        raise RuntimeError(CONNECT_HINT)
    for scope in required_scopes or []:
        if not has_scope(creds, scope):
            raise RuntimeError(
                f"Google Workspace token is missing {scope}. Click "
                "Connect Google Workspace in Settings to grant the updated scopes."
            )
    return build(api_name, api_version, credentials=creds, cache_discovery=False)


# Backward-compatible names used by gmail_client and existing tests.
GMAIL_SCOPES = GOOGLE_SCOPES


def get_gmail_credentials(cfg: dict[str, Any] | None = None) -> Any | None:
    return get_google_credentials(cfg)


def gmail_auth_status(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    return google_auth_status(cfg)


def authorize_gmail(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    return authorize_google(cfg)
