from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import aiosqlite
import pytest

from database import warndb
from database.warndb import MAX_REASON_LENGTH, MAX_WARNINGS
from exceptions.warning import (
    EmptyWarningReasonError,
    WarningAmountHighError,
    WarningAmountLowError,
    WarningLimitExceededError,
    WarningReasonLongError,
)

GUILD_ID = 1
USER_ID = 2
MODERATOR_ID = 3

WarningRow = tuple[int, int, int, str, int]


async def _fetch_all_warnings(db_path: Path) -> list[WarningRow]:
    async with aiosqlite.connect(db_path) as db:
        cursor = await db.execute(
            """
            SELECT guild_id, user_id, moderator_id, reason, created_at
            FROM warnings
            """
        )

        return cast(list[WarningRow], list(await cursor.fetchall()))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reason, amount",
    [
        ("테스트", 1),
        ("테스트", max(1, MAX_WARNINGS // 2)),
        ("테스트", MAX_WARNINGS),
        ("아" * MAX_REASON_LENGTH, 1),
    ],
)
async def test_add_warnings_valid(
    initialized_db_path: Path,
    reason: str,
    amount: int,
) -> None:
    before = int(datetime.now(UTC).timestamp())

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(db, GUILD_ID, USER_ID, MODERATOR_ID, reason, amount)

    after = int(datetime.now(UTC).timestamp())

    rows = await _fetch_all_warnings(initialized_db_path)

    assert len(rows) == amount

    for row in rows:
        assert before <= row[4] <= after
        assert row[:4] == (GUILD_ID, USER_ID, MODERATOR_ID, reason)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reason, amount, expected_exception",
    [
        ("테스트", MAX_WARNINGS + 1, WarningAmountHighError),
        (
            "아" * (MAX_REASON_LENGTH + 1),
            1,
            WarningReasonLongError,
        ),
        ("", 1, EmptyWarningReasonError),
        ("테스트", 0, WarningAmountLowError),
        ("테스트", -1, WarningAmountLowError),
        ("   ", 1, EmptyWarningReasonError),
    ],
)
async def test_add_warnings_invalid(
    initialized_db_path: Path,
    reason: str,
    amount: int,
    expected_exception: type[ValueError],
) -> None:
    async with aiosqlite.connect(initialized_db_path) as db:
        with pytest.raises(expected_exception):
            await warndb.add_warn(db, GUILD_ID, USER_ID, MODERATOR_ID, reason, amount)

    rows = await _fetch_all_warnings(initialized_db_path)

    assert not rows


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "initial_reason, additional_reason, initial_amount, additional_amount",
    [
        ("테스트1", "테스트2", 1, 1),
        ("테스트1", "테스트2", MAX_WARNINGS - 1, 1),
        ("테스트1", "테스트2", 1, MAX_WARNINGS - 1),
        ("테스트1", "테스트2", MAX_WARNINGS // 2, MAX_WARNINGS // 2),
        ("테스트1", "테스트2", 1, MAX_WARNINGS - 2),
        ("테스트1", "테스트2", MAX_WARNINGS - 2, 1),
    ],
)
async def test_add_warnings_within_limit(
    initialized_db_path: Path,
    initial_reason: str,
    additional_reason: str,
    initial_amount: int,
    additional_amount: int,
) -> None:
    before = int(datetime.now(UTC).timestamp())

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, GUILD_ID, USER_ID, MODERATOR_ID, initial_reason, initial_amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, GUILD_ID, USER_ID, MODERATOR_ID, additional_reason, additional_amount
        )

    after = int(datetime.now(UTC).timestamp())

    rows = await _fetch_all_warnings(initialized_db_path)

    assert len(rows) == initial_amount + additional_amount

    for row in rows:
        assert before <= row[4] <= after
        assert row[:3] == (GUILD_ID, USER_ID, MODERATOR_ID)

    reasons = Counter(row[3] for row in rows)
    assert reasons[initial_reason] == initial_amount
    assert reasons[additional_reason] == additional_amount


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "initial_reason, additional_reason, initial_amount, additional_amount",
    [
        ("테스트1", "테스트2", MAX_WARNINGS, MAX_WARNINGS),
        ("테스트1", "테스트2", MAX_WARNINGS, 1),
        ("테스트1", "테스트2", 1, MAX_WARNINGS),
        (
            "테스트1",
            "테스트2",
            MAX_WARNINGS // 2,
            MAX_WARNINGS - MAX_WARNINGS // 2 + 1,
        ),
    ],
)
async def test_add_warnings_exceeds_limit(
    initialized_db_path: Path,
    initial_reason: str,
    additional_reason: str,
    initial_amount: int,
    additional_amount: int,
) -> None:
    before = int(datetime.now(UTC).timestamp())

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, GUILD_ID, USER_ID, MODERATOR_ID, initial_reason, initial_amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        with pytest.raises(WarningLimitExceededError):
            await warndb.add_warn(
                db,
                GUILD_ID,
                USER_ID,
                MODERATOR_ID,
                additional_reason,
                additional_amount,
            )

    after = int(datetime.now(UTC).timestamp())

    rows = await _fetch_all_warnings(initialized_db_path)

    assert len(rows) == initial_amount

    for row in rows:
        assert before <= row[4] <= after
        assert row[:3] == (GUILD_ID, USER_ID, MODERATOR_ID)

    reasons = Counter(row[3] for row in rows)
    assert reasons[initial_reason] == initial_amount
    assert reasons[additional_reason] == 0
