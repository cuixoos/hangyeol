import logging

from discord.ext import commands

logger = logging.getLogger(__name__)


class OwnerCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command(name="동기화")
    @commands.is_owner()
    async def sync(self, ctx: commands.Context[commands.Bot]) -> None:
        synced = await self.bot.tree.sync()
        logger.info("프리픽스 명령어를 통해 명령어 %d개 동기화 완료", len(synced))
        await ctx.send(f"{len(synced)}개 명령어 동기화 완료")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(OwnerCog(bot))
