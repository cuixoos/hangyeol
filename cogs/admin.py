from discord.ext import commands


class OwnerCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command(name="동기화")
    @commands.is_owner()
    async def sync(self, ctx: commands.Context[commands.Bot]) -> None:
        synced = await self.bot.tree.sync()
        await ctx.send(f"{len(synced)}개 명령어 동기화 완료")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(OwnerCog(bot))
