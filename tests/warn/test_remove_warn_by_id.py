from pathlib import Path
from typing import cast

import aiosqlite
import pytest

from database import warndb
from exceptions.warning import WarningNotFoundError

WarningRow = tuple[int, int, int, int, str, int]

GUILD_ID = 1
USER_ID = 2
MODERATOR_ID = 3
DEFAULT_REASON = "테스트"

MAX_WARNINGS = 10
MAX_REASON_LENGTH = 100


async def _fetch_all_warnings_with_id(db_path: Path) -> list[WarningRow]:
    """DB에 저장된 모든 경고를 조회합니다.

    반환되는 튜플의 인덱스:
        0: id
        1: guild_id
        2: user_id
        3: moderator_id
        4: reason
        5: created_at (Unix timestamp, 초 단위)
    """
    async with aiosqlite.connect(db_path) as db:
        cursor = await db.execute(
            """
            SELECT id, guild_id, user_id, moderator_id, reason, created_at
            FROM warnings
            """
        )

        return cast(list[WarningRow], list(await cursor.fetchall()))


@pytest.mark.asyncio
async def test_remove_warnings_by_id_valid(initialized_db_path: Path) -> None:
    amount = 2

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        removed_user_id = await warndb.remove_warn_by_id(db, 2, GUILD_ID)

    rows = await _fetch_all_warnings_with_id(initialized_db_path)

    assert len(rows) == amount - 1

    for warning_id, guild_id, user_id, moderator_id, _, _ in rows:
        assert warning_id == 1
        assert (guild_id, user_id, moderator_id) == (GUILD_ID, USER_ID, MODERATOR_ID)

    assert removed_user_id == USER_ID


@pytest.mark.asyncio
async def test_remove_warnings_by_id_not_found(initialized_db_path: Path) -> None:
    amount = 1

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        with pytest.raises(WarningNotFoundError):
            await warndb.remove_warn_by_id(db, 2, GUILD_ID)

        assert not db.in_transaction

    rows = await _fetch_all_warnings_with_id(initialized_db_path)

    assert len(rows) == amount


@pytest.mark.asyncio
async def test_remove_warnings_by_id_guild_isolation(initialized_db_path: Path) -> None:
    amount = 1
    another_guild_id = 100

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, another_guild_id, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        with pytest.raises(WarningNotFoundError):
            await warndb.remove_warn_by_id(db, 2, GUILD_ID)

        assert not db.in_transaction

    rows = await _fetch_all_warnings_with_id(initialized_db_path)

    assert len(rows) == amount * 2

    assert {warning_id for warning_id, *_ in rows} == {1, 2}
