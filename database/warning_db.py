from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import aiosqlite

from exceptions.warning import (
    EmptyWarningReasonError,
    InsufficientWarningsError,
    WarningAmountHighError,
    WarningAmountLowError,
    WarningLimitExceededError,
    WarningNotFoundError,
    WarningReasonLongError,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "bot.db"

MAX_WARNINGS = 10
MAX_REASON_LENGTH = 100


def _check_amount(amount: int) -> None:
    if amount <= 0:
        raise WarningAmountLowError(
            f"amount는 1 이상이어야 합니다. (받은 값: {amount})"
        )
    elif amount > MAX_WARNINGS:
        raise WarningAmountHighError(
            f"amount는 {MAX_WARNINGS} 이하여야 합니다. (받은 값: {amount})"
        )


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS warnings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                moderator_id INTEGER NOT NULL,
                reason TEXT NOT NULL,
                created_at INTEGER NOT NULL
            )
            """)
        await db.commit()


async def get_warnings(
    db: aiosqlite.Connection, guild_id: int, user_id: int
) -> list[aiosqlite.Row]:
    cursor = await db.cursor()
    cursor.row_factory = aiosqlite.Row

    try:
        await cursor.execute(
            """
            SELECT *
            FROM warnings
            WHERE guild_id = ?
            AND user_id = ?
            ORDER BY created_at ASC, id ASC
            """,
            (guild_id, user_id),
        )

        return list(await cursor.fetchall())
    finally:
        await cursor.close()


async def get_warnings_user_id(
    db: aiosqlite.Connection, warning_id: int, guild_id: int
) -> int:
    cursor = await db.execute(
        """
        SELECT user_id
        FROM warnings
        WHERE id = ?
        AND guild_id = ?
        """,
        (warning_id, guild_id),
    )

    row = await cursor.fetchone()

    if not row:
        raise WarningNotFoundError("존재하지 않는 경고 ID입니다.")

    return cast(int, row[0])


async def count_warnings(db: aiosqlite.Connection, guild_id: int, user_id: int) -> int:
    cursor = await db.execute(
        """
        SELECT COUNT(*)
        FROM warnings
        WHERE guild_id = ?
        AND user_id = ?
        """,
        (guild_id, user_id),
    )

    row = await cursor.fetchone()
    assert row is not None

    return cast(int, row[0])


async def add_warnings(
    db: aiosqlite.Connection,
    guild_id: int,
    user_id: int,
    moderator_id: int,
    reason: str,
    amount: int,
) -> None:
    _check_amount(amount)
    if len(reason) > MAX_REASON_LENGTH:
        raise WarningReasonLongError(
            f"경고 사유는 {MAX_REASON_LENGTH}자를 넘길 수 없습니다."
        )

    if not reason.strip():
        raise EmptyWarningReasonError("경고 사유를 입력해야 합니다.")

    now = datetime.now(UTC)
    created_at = int(now.timestamp())

    await db.execute("BEGIN IMMEDIATE")

    try:
        warning_count = await count_warnings(db, guild_id, user_id)

        if warning_count + amount > MAX_WARNINGS:
            raise WarningLimitExceededError(
                f"경고는 {MAX_WARNINGS}회를 초과할 수 없습니다."
            )

        await db.executemany(
            """
            INSERT INTO warnings (guild_id, user_id, moderator_id, reason, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            [(guild_id, user_id, moderator_id, reason, created_at)] * amount,
        )
        await db.commit()
    except BaseException:
        await db.rollback()
        raise


async def remove_warnings(
    db: aiosqlite.Connection,
    guild_id: int,
    user_id: int,
    amount: int,
) -> None:
    _check_amount(amount)

    try:
        cursor = await db.execute(
            """
            DELETE FROM warnings
            WHERE id IN (
                SELECT id
                FROM warnings
                WHERE guild_id = ?
                AND user_id = ?
                ORDER BY created_at ASC, id ASC
                LIMIT ?
            )
            """,
            (guild_id, user_id, amount),
        )

        if cursor.rowcount < amount:
            raise InsufficientWarningsError("차감할 경고 수가 부족합니다.")

        await db.commit()
    except BaseException:
        await db.rollback()
        raise


async def remove_warnings_by_id(
    db: aiosqlite.Connection, warning_id: int, guild_id: int
) -> int:
    try:
        cursor = await db.execute(
            """
            DELETE FROM warnings
            WHERE id = ?
            AND guild_id = ?
            RETURNING user_id
            """,
            (warning_id, guild_id),
        )

        row = await cursor.fetchone()
        if not row:
            raise WarningNotFoundError("존재하지 않는 경고 ID입니다.")

        await db.commit()
        return cast(int, row[0])
    except BaseException:
        await db.rollback()
        raise
