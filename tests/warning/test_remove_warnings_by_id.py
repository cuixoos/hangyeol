from pathlib import Path

import aiosqlite
import pytest
from helpers import (
    DEFAULT_REASON,
    GUILD_ID,
    MODERATOR_ID,
    USER_ID,
    fetch_all_warnings_with_id,
)

from database import warning_db
from exceptions.warning import WarningNotFoundError


@pytest.mark.asyncio
async def test_remove_warnings_by_id_valid(initialized_db_path: Path) -> None:
    amount = 2

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        removed_user_id = await warning_db.remove_warnings_by_id(db, 2, GUILD_ID)

    rows = await fetch_all_warnings_with_id(initialized_db_path)

    assert len(rows) == amount - 1

    for warning_id, guild_id, user_id, moderator_id, _, _ in rows:
        assert warning_id == 1
        assert (guild_id, user_id, moderator_id) == (GUILD_ID, USER_ID, MODERATOR_ID)

    assert removed_user_id == USER_ID


@pytest.mark.asyncio
async def test_remove_warnings_by_id_not_found(initialized_db_path: Path) -> None:
    amount = 1

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        with pytest.raises(WarningNotFoundError):
            await warning_db.remove_warnings_by_id(db, 2, GUILD_ID)

        assert not db.in_transaction

    rows = await fetch_all_warnings_with_id(initialized_db_path)

    assert len(rows) == amount


@pytest.mark.asyncio
async def test_remove_warnings_by_id_guild_isolation(initialized_db_path: Path) -> None:
    amount = 1
    another_guild_id = 100

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, another_guild_id, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        with pytest.raises(WarningNotFoundError):
            await warning_db.remove_warnings_by_id(db, 2, GUILD_ID)

        assert not db.in_transaction

    rows = await fetch_all_warnings_with_id(initialized_db_path)

    assert len(rows) == amount * 2

    assert {warning_id for warning_id, *_ in rows} == {1, 2}
