import asyncio
import re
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
    """DB에 저장된 모든 경고를 조회합니다.

    반환되는 튜플의 인덱스:
        0: guild_id
        1: user_id
        2: moderator_id
        3: reason
        4: created_at (Unix timestamp, 초 단위)
    """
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

    for guild_id, user_id, moderator_id, actual_reason, created_at in rows:
        assert before <= created_at <= after
        assert (guild_id, user_id, moderator_id, actual_reason) == (
            GUILD_ID,
            USER_ID,
            MODERATOR_ID,
            reason,
        )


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

    for guild_id, user_id, moderator_id, _, created_at in rows:
        assert before <= created_at <= after
        assert (guild_id, user_id, moderator_id) == (
            GUILD_ID,
            USER_ID,
            MODERATOR_ID,
        )

    reasons = Counter(reason for _, _, _, reason, _ in rows)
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

    for guild_id, user_id, moderator_id, _, created_at in rows:
        assert before <= created_at <= after
        assert (guild_id, user_id, moderator_id) == (
            GUILD_ID,
            USER_ID,
            MODERATOR_ID,
        )

    reasons = Counter(reason for _, _, _, reason, _ in rows)
    assert reasons[initial_reason] == initial_amount
    assert reasons[additional_reason] == 0


@pytest.mark.asyncio
async def test_add_warnings_guild_isolation(initialized_db_path: Path) -> None:
    initial_guild_id = 1
    additional_guild_id = 2
    reason = "테스트"

    before = int(datetime.now(UTC).timestamp())

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, initial_guild_id, USER_ID, MODERATOR_ID, reason, MAX_WARNINGS
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, additional_guild_id, USER_ID, MODERATOR_ID, reason, MAX_WARNINGS
        )

    after = int(datetime.now(UTC).timestamp())

    rows = await _fetch_all_warnings(initialized_db_path)

    assert len(rows) == MAX_WARNINGS * 2

    for _, user_id, moderator_id, actual_reason, created_at in rows:
        assert before <= created_at <= after
        assert (user_id, moderator_id, actual_reason) == (
            USER_ID,
            MODERATOR_ID,
            reason,
        )

    guild_counts = Counter(guild_id for guild_id, _, _, _, _ in rows)
    assert guild_counts[initial_guild_id] == MAX_WARNINGS
    assert guild_counts[additional_guild_id] == MAX_WARNINGS


@pytest.mark.asyncio
async def test_add_warnings_user_isolation(initialized_db_path: Path) -> None:
    initial_user_id = 1
    additional_user_id = 2
    reason = "테스트"

    before = int(datetime.now(UTC).timestamp())

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, GUILD_ID, initial_user_id, MODERATOR_ID, reason, MAX_WARNINGS
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warndb.add_warn(
            db, GUILD_ID, additional_user_id, MODERATOR_ID, reason, MAX_WARNINGS
        )

    after = int(datetime.now(UTC).timestamp())

    rows = await _fetch_all_warnings(initialized_db_path)

    assert len(rows) == MAX_WARNINGS * 2

    for guild_id, _, moderator_id, actual_reason, created_at in rows:
        assert before <= created_at <= after
        assert (guild_id, moderator_id, actual_reason) == (
            GUILD_ID,
            MODERATOR_ID,
            reason,
        )

    user_counts = Counter(user_id for _, user_id, _, _, _ in rows)
    assert user_counts[initial_user_id] == MAX_WARNINGS
    assert user_counts[additional_user_id] == MAX_WARNINGS


@pytest.mark.asyncio
async def test_add_warnings_rollback_on_error(
    monkeypatch: pytest.MonkeyPatch, initialized_db_path: Path
) -> None:
    error_message = "강제 오류(테스트 중)"
    reason = "테스트"

    async with aiosqlite.connect(initialized_db_path) as db:

        async def failing_executemany(query: str, parameters: list[WarningRow]) -> None:
            await db.execute(query, parameters[0])

            raise aiosqlite.OperationalError(error_message)

        monkeypatch.setattr(db, "executemany", failing_executemany)

        with pytest.raises(aiosqlite.OperationalError, match=re.escape(error_message)):
            await warndb.add_warn(db, GUILD_ID, USER_ID, MODERATOR_ID, reason, 2)

        assert not db.in_transaction

        cursor = await db.execute(
            """
            SELECT 1
            FROM warnings
            LIMIT 1
            """
        )

        assert await cursor.fetchone() is None


@pytest.mark.asyncio
async def test_add_warnings_concurrent_respects_limit(
    initialized_db_path: Path,
) -> None:
    reason = "테스트"
    async with (
        aiosqlite.connect(initialized_db_path) as db1,
        aiosqlite.connect(initialized_db_path) as db2,
    ):
        before = int(datetime.now(UTC).timestamp())

        results = await asyncio.gather(
            warndb.add_warn(
                db1,
                GUILD_ID,
                USER_ID,
                MODERATOR_ID,
                reason,
                MAX_WARNINGS,
            ),
            warndb.add_warn(
                db2,
                GUILD_ID,
                USER_ID,
                MODERATOR_ID,
                reason,
                MAX_WARNINGS,
            ),
            return_exceptions=True,
        )

        after = int(datetime.now(UTC).timestamp())

        successful_calls = [result for result in results if result is None]
        errors = [
            result
            for result in results
            if isinstance(result, WarningLimitExceededError)
        ]

        assert len(successful_calls) == 1
        assert len(errors) == 1

    rows = await _fetch_all_warnings(initialized_db_path)
    assert len(rows) == MAX_WARNINGS

    for guild_id, user_id, moderator_id, actual_reason, created_at in rows:
        assert before <= created_at <= after
        assert (guild_id, user_id, moderator_id, actual_reason) == (
            GUILD_ID,
            USER_ID,
            MODERATOR_ID,
            reason,
        )
