from pathlib import Path

import aiosqlite
import pytest

from database import warning_db


@pytest.mark.asyncio
async def test_init_db(monkeypatch: pytest.MonkeyPatch, db_path: Path) -> None:
    monkeypatch.setattr(warning_db, "DB_PATH", db_path)

    await warning_db.init_db()

    async with (
        aiosqlite.connect(db_path) as db,
        db.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'warnings'
            """
        ) as cursor,
    ):
        row = await cursor.fetchone()

    assert row is not None
    assert row[0] == "warnings"
