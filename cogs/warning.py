import logging

import aiosqlite
import discord
from discord import app_commands
from discord.ext import commands

from database.warning_db import (
    DB_PATH,
    MAX_REASON_LENGTH,
    MAX_WARNINGS,
    add_warnings,
    get_warnings,
    get_warnings_user_id,
    remove_warnings,
    remove_warnings_by_id,
)

logger = logging.getLogger(__name__)


@app_commands.guild_only()
class WarningCog(
    commands.GroupCog, group_name="경고", group_description="경고 관련 명령어"
):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _check_permission(
        self,
        interaction: discord.Interaction,
        target: discord.Member,
    ) -> None:
        guild = interaction.guild
        moderator = interaction.user

        if guild is None:
            raise app_commands.CheckFailure("서버 정보를 가져올 수 없습니다.")

        if target.guild.id != guild.id:
            raise app_commands.CheckFailure("대상자가 현재 서버에 속해 있지 않습니다.")

        if not isinstance(moderator, discord.Member):
            raise app_commands.CheckFailure(
                "명령어 실행자의 서버 정보를 가져올 수 없습니다."
            )

        if moderator.id == target.id:
            raise app_commands.CheckFailure("자기 자신의 경고를 변경할 수 없습니다.")

        if target.bot:
            raise app_commands.CheckFailure("봇의 경고를 변경할 수 없습니다.")

        if target.id == guild.owner_id:
            raise app_commands.CheckFailure("서버 소유주의 경고를 변경할 수 없습니다.")

        if moderator.id != guild.owner_id and target.top_role >= moderator.top_role:
            raise app_commands.CheckFailure(
                "대상자의 역할 서열이 실행자보다 높거나 동일합니다."
            )

    async def _send_warnings(
        self,
        interaction: discord.Interaction,
        user: discord.User | discord.Member,
        *,
        show_id: bool = False,
    ) -> None:
        await interaction.response.defer(ephemeral=True)

        guild_id = interaction.guild_id
        assert guild_id is not None

        async with aiosqlite.connect(DB_PATH) as db:
            warnings = await get_warnings(db, guild_id, user.id)

        if not warnings:
            await interaction.edit_original_response(
                content=f"{user.mention}님은 받은 경고가 없습니다.",
            )

            return

        warning_entries = [
            (f"경고 ID: {row['id']}\n" if show_id else "")
            + f"사유: {row['reason']}\n"
            + f"처리자: <@{row['moderator_id']}>"
            for row in warnings
        ]

        message = "\n\n".join(warning_entries)
        await interaction.edit_original_response(
            content=f"{user.mention}님의 경고\n\n{message}",
        )

        interaction.extras["response_completed"] = True

    @app_commands.command(
        name="조회",
        description="본인의 경고를 조회합니다.",
    )
    async def get_warnings_command(self, interaction: discord.Interaction) -> None:
        user = interaction.user
        await self._send_warnings(interaction, user, show_id=False)

    @app_commands.command(
        name="사용자_조회",
        description="특정 유저의 경고를 조회합니다.(관리자용)",
    )
    @app_commands.checks.has_permissions(ban_members=True)
    @app_commands.describe(user="경고를 조회할 대상")
    @app_commands.rename(user="사용자")
    async def get_warnings_admin_command(
        self,
        interaction: discord.Interaction,
        user: discord.User | discord.Member,
    ) -> None:
        await self._send_warnings(interaction, user, show_id=True)

    @app_commands.command(
        name="지급",
        description="특정 유저에게 경고를 지급합니다.(관리자용)",
    )
    @app_commands.checks.has_permissions(ban_members=True)
    @app_commands.describe(
        user="경고를 지급할 사용자", amount="경고 횟수", reason="경고 사유"
    )
    @app_commands.rename(user="사용자", amount="횟수", reason="사유")
    async def add_warning_command(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        amount: app_commands.Range[int, 1, MAX_WARNINGS],
        reason: app_commands.Range[str, 1, MAX_REASON_LENGTH],
    ) -> None:
        self._check_permission(interaction, user)

        await interaction.response.defer(ephemeral=True)

        guild = interaction.guild
        assert guild is not None

        guild_id = guild.id
        guild_name = guild.name

        moderator_id = interaction.user.id
        async with aiosqlite.connect(DB_PATH) as db:
            await add_warnings(db, guild_id, user.id, moderator_id, reason, amount)

        logger.info(
            "경고 지급 완료: guild_id=%d, user_id=%d, moderator_id=%d, amount=%d",
            guild_id,
            user.id,
            moderator_id,
            amount,
        )

        success_message = f"{user.mention}님에게 {amount}회의 경고가 지급되었습니다."

        await interaction.edit_original_response(
            content=success_message,
        )

        interaction.extras["response_completed"] = True

        try:
            await user.send(
                f"**{guild_name}** 서버에서 경고 {amount}회를 받았습니다.\n"
                f"사유: {reason}"
            )
        except discord.Forbidden:
            dm_status = "대상자에게 DM을 보낼 수 없습니다."
        except discord.HTTPException as e:
            logger.warning(
                "DM 전송 중 오류가 발생했습니다: %s\nguild_id=%d, user_id=%d, moderator_id=%d, amount=%d",
                e,
                guild_id,
                user.id,
                moderator_id,
                amount,
                exc_info=True,
            )
            dm_status = "DM 전송 중 오류가 발생했습니다."
        else:
            dm_status = "DM 알림 전송 완료"

        await interaction.edit_original_response(
            content=f"{success_message}\n\n{dm_status}"
        )

    @app_commands.command(
        name="차감",
        description="특정 유저의 경고를 차감합니다.(관리자용)",
    )
    @app_commands.checks.has_permissions(ban_members=True)
    @app_commands.describe(user="경고를 차감할 사용자", amount="경고 차감 횟수")
    @app_commands.rename(user="사용자", amount="횟수")
    async def remove_warning_command(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        amount: app_commands.Range[int, 1, MAX_WARNINGS],
    ) -> None:
        self._check_permission(interaction, user)

        await interaction.response.defer(ephemeral=True)

        guild = interaction.guild
        assert guild is not None

        guild_id = guild.id
        guild_name = guild.name

        moderator_id = interaction.user.id

        async with aiosqlite.connect(DB_PATH) as db:
            await remove_warnings(db, guild_id, user.id, amount)

        logger.info(
            "경고 차감 완료: guild_id=%d, user_id=%d, moderator_id=%d, amount=%d",
            guild_id,
            user.id,
            moderator_id,
            amount,
        )

        success_message = f"{user.mention}님의 경고를 {amount}회 차감하였습니다."

        await interaction.edit_original_response(
            content=success_message,
        )

        interaction.extras["response_completed"] = True

        try:
            await user.send(
                f"**{guild_name}** 서버의 경고가 {amount}회 차감되었습니다."
            )
        except discord.Forbidden:
            dm_status = "대상자에게 DM을 보낼 수 없습니다."
        except discord.HTTPException as e:
            logger.warning(
                "DM 전송 중 오류가 발생했습니다: %s\nguild_id=%d, user_id=%d, moderator_id=%d, amount=%d",
                e,
                guild_id,
                user.id,
                moderator_id,
                amount,
                exc_info=True,
            )
            dm_status = "DM 전송 중 오류가 발생했습니다."
        else:
            dm_status = "DM 알림 전송 완료"

        await interaction.edit_original_response(
            content=f"{success_message}\n\n{dm_status}"
        )

    @app_commands.command(
        name="id_제거",
        description="경고 ID를 지정하여 특정 경고 기록 1개를 삭제합니다.(관리자용)",
    )
    @app_commands.checks.has_permissions(ban_members=True)
    @app_commands.describe(warning_id="/경고 사용자_조회에서 조회한 경고 ID")
    @app_commands.rename(warning_id="경고_id")
    async def remove_warning_by_id_command(
        self, interaction: discord.Interaction, warning_id: int
    ) -> None:
        await interaction.response.defer(ephemeral=True)

        guild = interaction.guild
        assert guild is not None

        guild_id = guild.id
        guild_name = guild.name

        moderator_id = interaction.user.id

        async with aiosqlite.connect(DB_PATH) as db:
            user_id = await get_warnings_user_id(db, warning_id, guild_id)

        try:
            member = await guild.fetch_member(user_id)
        except discord.NotFound:
            raise app_commands.CheckFailure(
                "대상자가 현재 서버에 속해 있지 않습니다."
            ) from None

        self._check_permission(interaction, member)

        async with aiosqlite.connect(DB_PATH) as db:
            await remove_warnings_by_id(db, warning_id, guild_id)

        logger.info(
            "경고 차감 완료: warning_id=%d, guild_id=%d, user_id=%d, moderator_id=%d",
            warning_id,
            guild_id,
            user_id,
            moderator_id,
        )

        success_message = (
            f"{member.mention}님의 경고(ID: {warning_id})를 삭제하였습니다."
        )

        await interaction.edit_original_response(
            content=success_message,
        )

        interaction.extras["response_completed"] = True

        try:
            await member.send(
                f"**{guild_name}** 서버에서 받은 경고 1회가 차감되었습니다."
            )
        except discord.Forbidden:
            dm_status = "대상자에게 DM을 보낼 수 없습니다."
        except discord.HTTPException as e:
            logger.warning(
                "DM 전송 중 오류가 발생했습니다: %s\nwarning_id=%d, guild_id=%d, user_id=%d, moderator_id=%d",
                e,
                warning_id,
                guild_id,
                user_id,
                moderator_id,
                exc_info=True,
            )
            dm_status = "DM 전송 중 오류가 발생했습니다."
        else:
            dm_status = "DM 알림 전송 완료"

        await interaction.edit_original_response(
            content=f"{success_message}\n\n{dm_status}"
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(WarningCog(bot))
