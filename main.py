import datetime
import logging
import os
from zoneinfo import ZoneInfo

import discord
from discord.ext import commands, tasks
from dotenv import load_dotenv

from deal_alerts import check_watchlist
from steam import (
    SteamError,
    steam_session,
    find_game,
    get_prices,
    format_price,
    store_url,
    parse_app_id,
)
from watchlist import Watchlist

# Steam's sales start at 10 AM Pacific, so check an hour after.
CHECK_TIME = datetime.time(hour=11, tzinfo=ZoneInfo("America/Los_Angeles"))
EMBED_DESCRIPTION_LIMIT = 4096

load_dotenv()

token = os.getenv('DISCORD_API_KEY')

handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode="w")
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)
watchlist = Watchlist()


def fit_lines(lines):
    """As many lines as fit in an embed description, noting how many were left out."""
    text = ""
    for shown, line in enumerate(lines):
        more = f"...and {len(lines) - shown} more"
        if len(text) + len(line) + 1 + len(more) > EMBED_DESCRIPTION_LIMIT:
            return text + more
        text += line + "\n"
    return text


@bot.event
async def on_ready():
    print(f"We are ready to go in, {bot.user.name}")

    if not deal_alerts.is_running():
        deal_alerts.start()


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"Usage: `!{ctx.command.qualified_name} {ctx.command.signature}`")
    elif isinstance(error, commands.CommandInvokeError) and isinstance(error.original, SteamError):
        await ctx.send(str(error.original))
    elif isinstance(error, commands.CommandNotFound):
        return
    else:
        raise error


@bot.command()
async def watch(ctx, *, game: str):
    """Post in this channel when a game goes on sale (name, app id or store link)."""
    async with steam_session() as session:
        found = await find_game(session, game)
        if found is None:
            await ctx.send(f"Couldn't find a Steam game matching `{game}`.")
            return
        app_id, name = found
        prices = await get_prices(session, [app_id])

    current = prices.get(app_id)
    discount = current["discount"] if current else 0
    if not watchlist.add(app_id, name, ctx.channel.id, ctx.author.id, discount):
        await ctx.send(f"You're already watching **{name}** here.")
        return

    message = f"Watching **{name}** ({format_price(current)}). I'll post here when it goes on sale."
    if discount:
        message += " It's on sale right now, so the next post is for a deeper discount."
    await ctx.send(f"{message}\n<{store_url(app_id)}>")


@bot.command()
async def unwatch(ctx, *, game: str):
    """Stop watching a game in this channel."""
    app_id = parse_app_id(game) or watchlist.find_in_channel(ctx.channel.id, game)
    name = watchlist.games.get(app_id, {}).get("name", game)
    if app_id is None or not watchlist.remove(app_id, ctx.channel.id, ctx.author.id):
        await ctx.send(f"You aren't watching `{game}` in this channel. `!watchlist` shows what is watched here.")
        return

    others = watchlist.games.get(app_id, {}).get("watchers", {}).get(str(ctx.channel.id), [])
    if others:
        # Sales are posted to the channel, so they keep coming while anyone here still watches.
        names = ", ".join(f"<@{user_id}>" for user_id in others)
        await ctx.send(f"Stopped watching **{name}**. {names} still watches it, so its sales will still be posted here.",
                       allowed_mentions=discord.AllowedMentions.none())
        return
    await ctx.send(f"Stopped watching **{name}**.")


@bot.command(name="watchlist")
async def show_watchlist(ctx):
    """The games being watched in this channel, with their current prices."""
    games = watchlist.in_channel(ctx.channel.id)
    if not games:
        await ctx.send("Nothing is being watched in this channel. Add a game with `!watch <game>`.")
        return

    async with steam_session() as session:
        prices = await get_prices(session, list(games))

    lines = []
    for app_id, game in sorted(games.items(), key=lambda item: item[1]["name"].lower()):
        price_text = format_price(prices[app_id]) if app_id in prices else "price unavailable"
        watchers = ", ".join(f"<@{user_id}>" for user_id in game["watchers"][str(ctx.channel.id)])
        lines.append(f"**[{game['name']}]({store_url(app_id)})** {price_text} · {watchers}")
    embed = discord.Embed(title="Watchlist", description=fit_lines(lines), color=discord.Color.blue())
    # Show who's watching without pinging them.
    await ctx.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())


@tasks.loop(time=CHECK_TIME)
async def deal_alerts():
    await check_watchlist(bot, watchlist)


bot.run(token, log_handler=handler, log_level=logging.INFO)
