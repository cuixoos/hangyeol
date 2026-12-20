from datetime import UTC, datetime
from pathlib import Path

import aiosqlite
import pytest
from helpers import DEFAULT_REASON, GUILD_ID, MODERATOR_ID, USER_ID

from database import warning_db


@pytest.mark.asyncio
async def test_get_warnings_valid(initialized_db_path: Path) -> None:
    amount = 1

    before = int(datetime.now(UTC).timestamp())

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    after = int(datetime.now(UTC).timestamp())

    async with aiosqlite.connect(initialized_db_path) as db:
        rows = await warning_db.get_warnings(db, GUILD_ID, USER_ID)

    assert len(rows) == amount

    for row in rows:
        assert isinstance(row, aiosqlite.Row)
        assert row["id"] == 1
        assert before <= row["created_at"] <= after
        assert row["guild_id"] == GUILD_ID
        assert row["user_id"] == USER_ID
        assert row["moderator_id"] == MODERATOR_ID
        assert row["reason"] == DEFAULT_REASON


@pytest.mark.asyncio
async def test_get_warnings_empty(initialized_db_path: Path) -> None:
    async with aiosqlite.connect(initialized_db_path) as db:
        rows = await warning_db.get_warnings(db, GUILD_ID, USER_ID)

    assert not rows


@pytest.mark.asyncio
async def test_get_warnings_guild_isolation(initialized_db_path: Path) -> None:
    initial_guild_id = 1
    additional_guild_id = 2
    amount = 1
    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, initial_guild_id, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, additional_guild_id, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        initial_rows = await warning_db.get_warnings(db, initial_guild_id, USER_ID)
        additional_rows = await warning_db.get_warnings(
            db, additional_guild_id, USER_ID
        )

    assert len(initial_rows) == amount
    assert len(additional_rows) == amount

    for row in initial_rows:
        assert isinstance(row, aiosqlite.Row)
        assert row["guild_id"] == initial_guild_id
        assert row["user_id"] == USER_ID
        assert row["moderator_id"] == MODERATOR_ID
        assert row["reason"] == DEFAULT_REASON

    for row in additional_rows:
        assert isinstance(row, aiosqlite.Row)
        assert row["guild_id"] == additional_guild_id
        assert row["user_id"] == USER_ID
        assert row["moderator_id"] == MODERATOR_ID
        assert row["reason"] == DEFAULT_REASON


@pytest.mark.asyncio
async def test_get_warnings_user_isolation(initialized_db_path: Path) -> None:
    initial_user_id = 1
    additional_user_id = 2
    amount = 1

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, initial_user_id, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, additional_user_id, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        initial_rows = await warning_db.get_warnings(db, GUILD_ID, initial_user_id)
        additional_rows = await warning_db.get_warnings(
            db, GUILD_ID, additional_user_id
        )

    assert len(initial_rows) == amount
    assert len(additional_rows) == amount

    for row in initial_rows:
        assert isinstance(row, aiosqlite.Row)
        assert row["guild_id"] == GUILD_ID
        assert row["user_id"] == initial_user_id
        assert row["moderator_id"] == MODERATOR_ID
        assert row["reason"] == DEFAULT_REASON

    for row in additional_rows:
        assert isinstance(row, aiosqlite.Row)
        assert row["guild_id"] == GUILD_ID
        assert row["user_id"] == additional_user_id
        assert row["moderator_id"] == MODERATOR_ID
        assert row["reason"] == DEFAULT_REASON


@pytest.mark.asyncio
async def test_get_warnings_in_order(initialized_db_path: Path) -> None:
    async with aiosqlite.connect(initialized_db_path) as db:
        await db.executemany(
            """
            INSERT INTO warnings (guild_id, user_id, moderator_id, reason, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (GUILD_ID, USER_ID, MODERATOR_ID, "테스트1", 200),
                (GUILD_ID, USER_ID, MODERATOR_ID, "테스트2", 200),
                (GUILD_ID, USER_ID, MODERATOR_ID, "테스트3", 100),
                (GUILD_ID, USER_ID, MODERATOR_ID, "테스트4", 100),
            ],
        )
        await db.commit()

    async with aiosqlite.connect(initialized_db_path) as db:
        rows = await warning_db.get_warnings(db, GUILD_ID, USER_ID)

    assert all(isinstance(row, aiosqlite.Row) for row in rows)
    assert [row["id"] for row in rows] == [3, 4, 1, 2]
