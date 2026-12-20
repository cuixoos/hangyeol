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


async def fetch_all_warnings_with_id(db_path: Path) -> list[WarningRowWithId]:
    """DB에 저장된 모든 경고를 ID와 함께 조회합니다.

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

        return cast(list[WarningRowWithId], list(await cursor.fetchall()))
