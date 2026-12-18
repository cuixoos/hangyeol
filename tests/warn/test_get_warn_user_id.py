from pathlib import Path

import aiosqlite
import pytest
from helpers import (
    DEFAULT_REASON,
    GUILD_ID,
    MODERATOR_ID,
    USER_ID,
)

from database import warndb
from exceptions.warning import WarningNotFoundError


@pytest.mark.asyncio
async def test_get_warn_user_id_valid(initialized_db_path: Path) -> None:
    additional_user_id = 4
    amount = 1

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )
        await warndb.add_warn(
            db, GUILD_ID, additional_user_id, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        initial_user_id = await warndb.get_warn_user_id(db, 1, GUILD_ID)
        actual_user_id = await warndb.get_warn_user_id(db, 2, GUILD_ID)

    assert initial_user_id == USER_ID
    assert actual_user_id == additional_user_id


@pytest.mark.asyncio
async def test_get_warn_user_id_not_found(initialized_db_path: Path) -> None:
    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, 1)

    async with aiosqlite.connect(initialized_db_path) as db:
        with pytest.raises(WarningNotFoundError):
            await warndb.get_warn_user_id(db, 2, GUILD_ID)


@pytest.mark.asyncio
async def test_get_warn_user_id_guild_isolation(
    initialized_db_path: Path,
) -> None:
    additional_guild_id = 2

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, additional_guild_id, USER_ID, MODERATOR_ID, DEFAULT_REASON, 1
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        with pytest.raises(WarningNotFoundError):
            await warndb.get_warn_user_id(db, 1, GUILD_ID)
