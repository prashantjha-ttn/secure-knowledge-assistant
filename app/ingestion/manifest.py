"""Load and validate the document manifest."""

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from app.ingestion.errors import IngestionError

_REQUIRED_FIELDS = (
    "document_id",
    "filename",
    "title",
    "allowed_teams",
    "version",
    "effective_date",
    "status",
)
_STATUSES = frozenset({"current", "superseded"})


@dataclass(frozen=True)
class ManifestDocument:
    """One validated document version from the manifest."""

    logical_document_id: str
    version_document_id: str
    filename: str
    path: Path
    title: str
    allowed_teams: list[str]
    confidentiality: str | None
    version: str
    effective_date: date
    status: str


def load_manifest(manifest_path: Path, documents_dir: Path) -> list[ManifestDocument]:
    """Validate every manifest entry and resolve its Markdown file."""
    payload = _read_payload(manifest_path)
    if not isinstance(payload, list):
        raise IngestionError(["Manifest must be a list of documents."])

    errors: list[str] = []
    documents: list[ManifestDocument] = []
    seen_versions: set[str] = set()
    seen_filenames: set[str] = set()
    for index, entry in enumerate(payload, start=1):
        label = f"Manifest entry {index}"
        if not isinstance(entry, dict):
            errors.append(f"{label} must be an object.")
            continue
        parsed = _parse_entry(entry, label, documents_dir, errors)
        if parsed is None:
            continue
        if parsed.version_document_id in seen_versions:
            errors.append(
                f"{label}: duplicate version {parsed.logical_document_id} {parsed.version}."
            )
            continue
        if parsed.filename in seen_filenames:
            errors.append(f"{label}: duplicate filename {parsed.filename}.")
            continue
        seen_versions.add(parsed.version_document_id)
        seen_filenames.add(parsed.filename)
        documents.append(parsed)

    if errors:
        raise IngestionError(errors)
    return documents


def _read_payload(manifest_path: Path) -> object:
    if not manifest_path.is_file():
        raise IngestionError([f"Manifest not found: {manifest_path.name}."])
    try:
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise IngestionError(["Manifest is not valid JSON."]) from None
    except UnicodeError:
        raise IngestionError(["Manifest is not valid UTF-8."]) from None


def _parse_entry(
    entry: dict[str, object],
    label: str,
    documents_dir: Path,
    errors: list[str],
) -> ManifestDocument | None:
    values: dict[str, str] = {}
    failed = False
    for field in _REQUIRED_FIELDS:
        if field == "allowed_teams":
            continue
        text = _required_text(entry, field, label, errors)
        if text is None:
            failed = True
        else:
            values[field] = text
    teams = _required_teams(entry, label, errors)
    if teams is None:
        failed = True
    status = values.get("status")
    if status is not None and status not in _STATUSES:
        errors.append(f"{label}: status must be current or superseded.")
        failed = True
    parsed_date = _required_date(values.get("effective_date"), label, errors)
    if values.get("effective_date") is not None and parsed_date is None:
        failed = True
    confidentiality = _optional_confidentiality(entry, label, errors)
    if confidentiality is _INVALID:
        failed = True
    filename = values.get("filename")
    path: Path | None = None
    if filename is not None:
        if Path(filename).name != filename:
            errors.append(f"{label}: filename must be a file name, not a path.")
            failed = True
        else:
            path = _resolve_filename(documents_dir, filename, label, errors)
            if path is None:
                failed = True
    if failed or teams is None or parsed_date is None or path is None or status is None:
        return None
    logical_document_id = values["document_id"]
    version = values["version"]
    return ManifestDocument(
        logical_document_id=logical_document_id,
        version_document_id=f"{logical_document_id}:{version}",
        filename=filename or "",
        path=path,
        title=values["title"],
        allowed_teams=teams,
        confidentiality=None if confidentiality is _INVALID else confidentiality,
        version=version,
        effective_date=parsed_date,
        status=status,
    )


_INVALID = object()


def _required_text(
    entry: dict[str, object],
    field: str,
    label: str,
    errors: list[str],
) -> str | None:
    value = entry.get(field)
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{label}: {field} is required.")
        return None
    return value.strip()


def _required_teams(
    entry: dict[str, object],
    label: str,
    errors: list[str],
) -> list[str] | None:
    value = entry.get("allowed_teams")
    if not isinstance(value, list) or not value:
        errors.append(f"{label}: allowed_teams must be a non-empty list.")
        return None
    teams: list[str] = []
    for team in value:
        if not isinstance(team, str) or not team.strip():
            errors.append(f"{label}: allowed_teams must contain team names.")
            return None
        teams.append(team.strip())
    return teams


def _required_date(value: str | None, label: str, errors: list[str]) -> date | None:
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        errors.append(f"{label}: effective_date must be an ISO date.")
        return None


def _optional_confidentiality(
    entry: dict[str, object],
    label: str,
    errors: list[str],
) -> str | None | object:
    if "confidentiality" not in entry or entry["confidentiality"] is None:
        return None
    value = entry["confidentiality"]
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{label}: confidentiality must be a non-empty string.")
        return _INVALID
    return value.strip()


def _resolve_filename(
    documents_dir: Path,
    filename: str,
    label: str,
    errors: list[str],
) -> Path | None:
    if not documents_dir.is_dir():
        errors.append(f"{label}: documents directory was not found.")
        return None
    matches = [
        path
        for path in documents_dir.rglob(filename)
        if path.is_file() and path.name == filename
    ]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        errors.append(f"{label}: Markdown file {filename} was not found.")
        return None
    errors.append(f"{label}: Markdown file {filename} matches more than one file.")
    return None
