from pathlib import Path
from typing import cast

import aiosqlite

GUILD_ID = 1
USER_ID = 2
MODERATOR_ID = 3
DEFAULT_REASON = "테스트"

WarningRow = tuple[int, int, int, str, int]
WarningRowWithId = tuple[int, int, int, int, str, int]


async def fetch_all_warnings(db_path: Path) -> list[WarningRow]:
    async with aiosqlite.connect(db_path) as db:
        cursor = await db.execute(
            """
            SELECT guild_id, user_id, moderator_id, reason, created_at
            FROM warnings
            """
        )

        return cast(list[WarningRow], list(await cursor.fetchall()))


async def fetch_all_warnings_with_id(
    db_path: Path,
) -> list[WarningRowWithId]:
    async with aiosqlite.connect(db_path) as db:
        cursor = await db.execute(
            """
            SELECT id, guild_id, user_id, moderator_id, reason, created_at
            FROM warnings
            """
        )

        return cast(list[WarningRowWithId], list(await cursor.fetchall()))
