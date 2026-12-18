from datetime import UTC, datetime
from pathlib import Path

import aiosqlite
import pytest
from helpers import DEFAULT_REASON, GUILD_ID, MODERATOR_ID, USER_ID

from database import warndb


@pytest.mark.asyncio
async def test_get_warn_valid(initialized_db_path: Path) -> None:
    amount = 1

    before = int(datetime.now(UTC).timestamp())

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    after = int(datetime.now(UTC).timestamp())

    async with aiosqlite.connect(initialized_db_path) as db:
        db.row_factory = aiosqlite.Row

        rows = await warndb.get_warn(db, GUILD_ID, USER_ID)

    assert len(rows) == amount

    for warning_id, guild_id, user_id, moderator_id, reason, created_at in rows:
        assert warning_id == 1
        assert before <= created_at <= after
        assert (guild_id, user_id, moderator_id, reason) == (
            GUILD_ID,
            USER_ID,
            MODERATOR_ID,
            DEFAULT_REASON,
        )


@pytest.mark.asyncio
async def test_get_warnings_empty(initialized_db_path: Path) -> None:
    async with aiosqlite.connect(initialized_db_path) as db:
        db.row_factory = aiosqlite.Row

        rows = await warndb.get_warn(db, GUILD_ID, USER_ID)

    assert not rows


@pytest.mark.asyncio
async def test_get_warnings_guild_isolation(initialized_db_path: Path) -> None:
    initial_guild_id = 1
    additional_guild_id = 2
    amount = 1
    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, initial_guild_id, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, additional_guild_id, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        db.row_factory = aiosqlite.Row

        initial_rows = await warndb.get_warn(db, initial_guild_id, USER_ID)
        additional_rows = await warndb.get_warn(db, additional_guild_id, USER_ID)

    assert len(initial_rows) == amount
    assert len(additional_rows) == amount

    for _, guild_id, user_id, moderator_id, reason, _ in initial_rows:
        assert (guild_id, user_id, moderator_id, reason) == (
            initial_guild_id,
            USER_ID,
            MODERATOR_ID,
            DEFAULT_REASON,
        )

    for _, guild_id, user_id, moderator_id, reason, _ in additional_rows:
        assert (guild_id, user_id, moderator_id, reason) == (
            additional_guild_id,
            USER_ID,
            MODERATOR_ID,
            DEFAULT_REASON,
        )


@pytest.mark.asyncio
async def test_get_warnings_user_isolation(initialized_db_path: Path) -> None:
    initial_user_id = 1
    additional_user_id = 2
    amount = 1

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, GUILD_ID, initial_user_id, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, GUILD_ID, additional_user_id, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        db.row_factory = aiosqlite.Row

        initial_rows = await warndb.get_warn(db, GUILD_ID, initial_user_id)
        additional_rows = await warndb.get_warn(db, GUILD_ID, additional_user_id)

    assert len(initial_rows) == amount
    assert len(additional_rows) == amount

    for _, guild_id, user_id, moderator_id, reason, _ in initial_rows:
        assert (guild_id, user_id, moderator_id, reason) == (
            GUILD_ID,
            initial_user_id,
            MODERATOR_ID,
            DEFAULT_REASON,
        )

    for _, guild_id, user_id, moderator_id, reason, _ in additional_rows:
        assert (guild_id, user_id, moderator_id, reason) == (
            GUILD_ID,
            additional_user_id,
            MODERATOR_ID,
            DEFAULT_REASON,
        )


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
        db.row_factory = aiosqlite.Row

        rows = await warndb.get_warn(db, GUILD_ID, USER_ID)

    assert [warning_id for warning_id, *_ in rows] == [3, 4, 1, 2]
