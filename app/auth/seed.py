"""Insert hashed demo API keys. Raw keys are printed, never stored."""

from __future__ import annotations

import secrets
from pathlib import Path

from sqlalchemy import select

from app.auth.keys import hash_api_key
from app.database.models import ApiKey
from app.database.session import session_scope

DEMO_KEYS = (
    ("hr_key", "HR"),
    ("finance_key", "FINANCE"),
    ("general_key", "ENGINEERING"),
)


def seed_demo_keys() -> list[tuple[str, str, str]]:
    """Upsert active demo keys and return (key_id, team, raw_key)."""
    generated: list[tuple[str, str, str]] = []
    with session_scope() as session:
        for key_id, team in DEMO_KEYS:
            raw = "ska_" + secrets.token_urlsafe(32)
            generated.append((key_id, team, raw))
            row = session.scalars(select(ApiKey).where(ApiKey.key_id == key_id)).first()
            if row is None:
                session.add(
                    ApiKey(
                        key_id=key_id,
                        key_hash=hash_api_key(raw),
                        team=team,
                        status="active",
                    )
                )
            else:
                row.key_hash = hash_api_key(raw)
                row.team = team
                row.status = "active"
    return generated


def main() -> None:
    """Print raw keys and write them to gitignored local/api-keys.txt when possible."""
    generated = seed_demo_keys()
    lines = [
        "# Local demo API keys. Gitignored. The database stores hashes only.",
        "# REST: Authorization: Bearer <raw>",
        "# MCP: MCP_API_KEY=<raw> (one team per process).",
        "",
    ]
    for key_id, team, raw in generated:
        lines.append(f"{key_id}\t{team}\t{raw}")
        print(f"{key_id}\t{team}\t{raw}")
    local_dir = Path("local")
    try:
        local_dir.mkdir(exist_ok=True)
        (local_dir / "api-keys.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError:
        pass


if __name__ == "__main__":
    main()
