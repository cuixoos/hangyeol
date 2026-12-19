from datetime import UTC, datetime
from pathlib import Path

import aiosqlite
import pytest
from helpers import (
    DEFAULT_REASON,
    GUILD_ID,
    MODERATOR_ID,
    USER_ID,
    fetch_all_warnings,
)

from database import warning_db
from database.warning_db import MAX_WARNINGS
from exceptions.warning import (
    InsufficientWarningsError,
    WarningAmountHighError,
    WarningAmountLowError,
)


@pytest.mark.asyncio
@pytest.mark.parametrize("amount", [1, MAX_WARNINGS, MAX_WARNINGS // 2])
async def test_remove_warnings_all(initialized_db_path: Path, amount: int) -> None:
    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.remove_warnings(db, GUILD_ID, USER_ID, amount)

    rows = await fetch_all_warnings(initialized_db_path)

    assert not rows


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "initial_amount, remove_amount",
    [
        (MAX_WARNINGS, MAX_WARNINGS // 2),
        (MAX_WARNINGS, 1),
        (MAX_WARNINGS, MAX_WARNINGS - 1),
    ],
)
async def test_remove_warnings_partial(
    initialized_db_path: Path, initial_amount: int, remove_amount: int
) -> None:
    before = int(datetime.now(UTC).timestamp())

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, initial_amount
        )

    after = int(datetime.now(UTC).timestamp())

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.remove_warnings(db, GUILD_ID, USER_ID, remove_amount)

    rows = await fetch_all_warnings(initialized_db_path)

    assert len(rows) == initial_amount - remove_amount

    for guild_id, user_id, moderator_id, reason, created_at in rows:
        assert (guild_id, user_id, moderator_id, reason) == (
            GUILD_ID,
            USER_ID,
            MODERATOR_ID,
            DEFAULT_REASON,
        )
        assert before <= created_at <= after


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "initial_amount, remove_amount",
    [
        (1, MAX_WARNINGS),
        (MAX_WARNINGS - 1, MAX_WARNINGS),
        (MAX_WARNINGS // 2, MAX_WARNINGS),
    ],
)
async def test_remove_warnings_insufficient_error(
    initialized_db_path: Path, initial_amount: int, remove_amount: int
) -> None:
    before = int(datetime.now(UTC).timestamp())

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, initial_amount
        )

    after = int(datetime.now(UTC).timestamp())

    async with aiosqlite.connect(initialized_db_path) as db:
        with pytest.raises(InsufficientWarningsError):
            await warning_db.remove_warnings(db, GUILD_ID, USER_ID, remove_amount)

        assert not db.in_transaction

    rows = await fetch_all_warnings(initialized_db_path)

    assert len(rows) == initial_amount

    for guild_id, user_id, moderator_id, reason, created_at in rows:
        assert (guild_id, user_id, moderator_id, reason) == (
            GUILD_ID,
            USER_ID,
            MODERATOR_ID,
            DEFAULT_REASON,
        )
        assert before <= created_at <= after


@pytest.mark.asyncio
async def test_remove_warnings_empty(initialized_db_path: Path) -> None:
    amount = 1
    async with aiosqlite.connect(initialized_db_path) as db:
        with pytest.raises(InsufficientWarningsError):
            await warning_db.remove_warnings(db, GUILD_ID, USER_ID, amount)

        assert not db.in_transaction

    rows = await fetch_all_warnings(initialized_db_path)

    assert not rows


@pytest.mark.asyncio
async def test_remove_warnings_guild_isolation(initialized_db_path: Path) -> None:
    additional_guild_id = 2
    initial_moderator_id = 5
    amount = 1

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, USER_ID, initial_moderator_id, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, additional_guild_id, USER_ID, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.remove_warnings(db, additional_guild_id, USER_ID, amount)

    rows = await fetch_all_warnings(initialized_db_path)

    assert len(rows) == amount

    for guild_id, user_id, moderator_id, reason, _ in rows:
        assert (guild_id, user_id, moderator_id, reason) == (
            GUILD_ID,
            USER_ID,
            initial_moderator_id,
            DEFAULT_REASON,
        )


@pytest.mark.asyncio
async def test_remove_warnings_user_isolation(initialized_db_path: Path) -> None:
    additional_user_id = 4
    initial_moderator_id = 5
    amount = 1

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, USER_ID, initial_moderator_id, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, additional_user_id, MODERATOR_ID, DEFAULT_REASON, amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.remove_warnings(db, GUILD_ID, additional_user_id, amount)

    rows = await fetch_all_warnings(initialized_db_path)

    assert len(rows) == amount

    for guild_id, user_id, moderator_id, reason, _ in rows:
        assert (guild_id, user_id, moderator_id, reason) == (
            GUILD_ID,
            USER_ID,
            initial_moderator_id,
            DEFAULT_REASON,
        )


@pytest.mark.asyncio
async def test_remove_warnings_in_order(initialized_db_path: Path) -> None:
    remove_amount = 3
    expected_reason = "테스트2"

    async with aiosqlite.connect(initialized_db_path) as db:
        await db.executemany(
            """
            INSERT INTO warnings (guild_id, user_id, moderator_id, reason, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (GUILD_ID, USER_ID, MODERATOR_ID, "테스트1", 200),
                (GUILD_ID, USER_ID, MODERATOR_ID, expected_reason, 200),
                (GUILD_ID, USER_ID, MODERATOR_ID, "테스트3", 100),
                (GUILD_ID, USER_ID, MODERATOR_ID, "테스트4", 100),
            ],
        )
        await db.commit()

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.remove_warnings(db, GUILD_ID, USER_ID, remove_amount)

    rows = await fetch_all_warnings(initialized_db_path)

    assert len(rows) == 1

    for guild_id, user_id, moderator_id, reason, created_at in rows:
        assert (guild_id, user_id, moderator_id, reason) == (
            GUILD_ID,
            USER_ID,
            MODERATOR_ID,
            expected_reason,
        )
        assert created_at == 200


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "remove_amount, expected_exception",
    [
        (-1, WarningAmountLowError),
        (0, WarningAmountLowError),
        (MAX_WARNINGS + 1, WarningAmountHighError),
    ],
)
async def test_remove_warnings_invalid(
    initialized_db_path: Path,
    remove_amount: int,
    expected_exception: type[ValueError],
) -> None:
    initial_amount = MAX_WARNINGS

    async with aiosqlite.connect(initialized_db_path) as db:
        await warning_db.add_warnings(
            db, GUILD_ID, USER_ID, MODERATOR_ID, DEFAULT_REASON, initial_amount
        )

    async with aiosqlite.connect(initialized_db_path) as db:
        with pytest.raises(expected_exception):
            await warning_db.remove_warnings(db, GUILD_ID, USER_ID, remove_amount)

        assert not db.in_transaction

    rows = await fetch_all_warnings(initialized_db_path)

    assert len(rows) == initial_amount
