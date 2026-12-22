import logging

import discord
from discord import app_commands

from database.warning_db import MAX_REASON_LENGTH, MAX_WARNINGS
from exceptions.warning import (
    EmptyWarningReasonError,
    InsufficientWarningsError,
    WarningAmountHighError,
    WarningAmountLowError,
    WarningLimitExceededError,
    WarningNotFoundError,
    WarningReasonLongError,
)

logger = logging.getLogger(__name__)


async def handle_app_command_error(
    interaction: discord.Interaction, error: app_commands.AppCommandError
) -> None:
    if isinstance(error, app_commands.CommandInvokeError):
        if isinstance(error.original, EmptyWarningReasonError):
            message = "경고 사유를 입력해 주세요."
        elif isinstance(error.original, InsufficientWarningsError):
            message = "차감할 경고 수가 부족합니다."
        elif isinstance(error.original, WarningAmountHighError):
            message = f"경고 횟수는 {MAX_WARNINGS}회 이하여야 합니다."
        elif isinstance(error.original, WarningAmountLowError):
            message = "경고 횟수는 1회 이상이어야 합니다."
        elif isinstance(error.original, WarningLimitExceededError):
            message = f"누적 경고는 최대 {MAX_WARNINGS}회를 초과할 수 없습니다."
        elif isinstance(error.original, WarningNotFoundError):
            message = "존재하지 않는 경고 ID입니다."
        elif isinstance(error.original, WarningReasonLongError):
            message = f"경고 사유는 {MAX_REASON_LENGTH}자를 초과할 수 없습니다."
        else:
            logger.error("예기치 못한 명령어 실행 오류", exc_info=error.original)
            message = "예기치 못한 오류가 발생하였습니다."
    elif isinstance(error, app_commands.MissingPermissions):
        message = "명령어를 실행할 권한이 부족합니다."
    elif isinstance(error, app_commands.CheckFailure):
        message = str(error) or "명령어 실행 조건을 충족하지 못했습니다."
    else:
        logger.error("예기치 못한 앱 커맨드 오류", exc_info=error)
        message = "예기치 못한 오류가 발생했습니다."

    if interaction.response.is_done():
        if (
            interaction.response.type
            == discord.InteractionResponseType.deferred_channel_message
            and not interaction.extras.get("response_completed", False)
        ):
            await interaction.edit_original_response(content=message)
        else:
            await interaction.followup.send(content=message, ephemeral=True)
    else:
        await interaction.response.send_message(content=message, ephemeral=True)
