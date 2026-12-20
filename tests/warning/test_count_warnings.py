from pathlib import Path

import aiosqlite
import pytest
from helpers import (
    DEFAULT_REASON,
    GUILD_ID,
    MODERATOR_ID,
    USER_ID,
)

from database import warning_db
from database.warning_db import MAX_WARNINGS


@pytest.mark.asyncio
@pytest.mark.parametrize("amount", [1, MAX_WARNINGS // 2, MAX_WARNINGS])
async def test_count_warnings_valid(initialized_db_path: Path, amount: int) -> None:
    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        warning_count = await warning_db.count_warnings(db, GUILD_ID, USER_ID)

    assert warning_count == amount


@pytest.mark.asyncio
async def test_count_warnings_empty(initialized_db_path: Path) -> None:
    async with aiosqlite.connect(initialized_db_path) as db:
        warning_count = await warning_db.count_warnings(db, GUILD_ID, USER_ID)

    assert warning_count == 0


@pytest.mark.asyncio
async def test_count_warnings_guild_isolation(
    initialized_db_path: Path,
) -> None:
    initial_guild_id = 1
    additional_guild_id = 2
    initial_amount = 1
    additional_amount = 2

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, initial_guild_id, USER_ID, MODERATOR_ID, DEFAULT_REASON, initial_amount
        )
        await warning_db.add_warnings(
            db,
            additional_guild_id,
            USER_ID,
            MODERATOR_ID,
            DEFAULT_REASON,
            additional_amount,
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        initial_count = await warning_db.count_warnings(db, initial_guild_id, USER_ID)
        additional_count = await warning_db.count_warnings(
            db, additional_guild_id, USER_ID
        )

    assert initial_count == initial_amount
    assert additional_count == additional_amount


@pytest.mark.asyncio
async def test_count_warnings_user_isolation(
    initialized_db_path: Path,
) -> None:
    initial_user_id = 1
    additional_user_id = 2
    initial_amount = 1
    additional_amount = 2

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, initial_user_id, MODERATOR_ID, DEFAULT_REASON, initial_amount
        )
        await warning_db.add_warnings(
            db,
            GUILD_ID,
            additional_user_id,
            MODERATOR_ID,
            DEFAULT_REASON,
            additional_amount,
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        initial_count = await warning_db.count_warnings(db, GUILD_ID, initial_user_id)
        additional_count = await warning_db.count_warnings(
            db, GUILD_ID, additional_user_id
        )

    assert initial_count == initial_amount
    assert additional_count == additional_amount
