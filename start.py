import os
from pathlib import Path

import discord
from discord.ext import commands
from dotenv import load_dotenv

from core.error_handler import handle_app_command_error
from core.logging_config import configure_logging
from database.warning_db import init_db

BASE_DIR = Path(__file__).resolve().parent
COG_DIR = BASE_DIR / "cogs"


load_dotenv(BASE_DIR / ".env")

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise RuntimeError(
        "BOT_TOKEN이 설정되지 않았습니다. .env 파일에 BOT_TOKEN을 입력해주세요."
    )


class MyBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True

        super().__init__(
            command_prefix="!",
            intents=intents,
        )

    async def setup_hook(self) -> None:
        await init_db()
        self.tree.error(handle_app_command_error)

        if not COG_DIR.is_dir():
            raise RuntimeError(
                "cogs 폴더를 찾을 수 없습니다. COGS 폴더를 확인해주세요."
            )

        cog_paths = [
            path
            for path in COG_DIR.glob("*.py")
            if path.is_file() and path.name != "__init__.py"
        ]

        if not cog_paths:
            raise RuntimeError(
                "cogs 폴더에 로드할 수 있는 확장 파일(.py)이 존재하지 않습니다. 폴더를 확인해주세요."
            )

        for path in cog_paths:
            try:
                await self.load_extension(f"cogs.{path.stem}")
            except commands.ExtensionError as e:
                raise RuntimeError(
                    f"확장 파일을 로드하지 못했습니다. cogs/{path.name}을 확인해주세요."
                ) from e

    async def on_ready(self) -> None:
        print(f"로그인 완료: {self.user}")


if __name__ == "__main__":
    configure_logging()
    bot = MyBot()
    try:
        bot.run(TOKEN, log_handler=None)
    except discord.LoginFailure:
        raise RuntimeError(
            "BOT_TOKEN 설정이 잘못되었습니다. .env 파일의 BOT_TOKEN 부분을 확인해주세요."
        )
