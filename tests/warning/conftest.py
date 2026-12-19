from pathlib import Path

import pytest
import pytest_asyncio

from database import warning_db


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "test.db"


@pytest_asyncio.fixture
async def initialized_db_path(
    monkeypatch: pytest.MonkeyPatch,
    db_path: Path,
) -> Path:
    monkeypatch.setattr(warning_db, "DB_PATH", db_path)
    await warning_db.init_db()
    return db_path
