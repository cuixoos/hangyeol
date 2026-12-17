from pathlib import Path

import pytest
import pytest_asyncio

from database import warndb


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "test.db"


@pytest_asyncio.fixture
async def initialized_db_path(
    monkeypatch: pytest.MonkeyPatch,
    db_path: Path,
) -> Path:
    monkeypatch.setattr(warndb, "DB_PATH", db_path)
    await warndb.init_db()
    return db_path
