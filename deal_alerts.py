import logging

import discord

from steam import steam_session, get_prices, get_details, format_price, store_url

# A child of the "discord" logger, so warnings land in discord.log with the bot's own logs.
log = logging.getLogger("discord.deal_alerts")


async def check_watchlist(bot, watchlist):
    """Ping watchers when a watched game goes on sale or its discount gets deeper."""
    try:
        await _check_watchlist(bot, watchlist)
    except Exception:
        # Log and carry on: an uncaught error would stop the loop for good.
        log.exception("Watchlist check failed")


async def _check_watchlist(bot, watchlist):
    if not watchlist.games:
        return

    async with steam_session() as session:
        prices = await get_prices(session, list(watchlist.games))

        changed = False
        for app_id, game in list(watchlist.games.items()):
            if app_id not in prices:
                continue
            price = prices[app_id]
            discount = price["discount"] if price else 0
            previous = game.get("last_discount", 0)
            if discount == previous:
                continue

            if discount > previous:
                details = await get_details(session, app_id)
                await _announce(bot, app_id, game, price, details)
            game["last_discount"] = discount
            changed = True

    if changed:
        watchlist.save()


async def _announce(bot, app_id, game, price, details):
    embed = discord.Embed(title=f"{game['name']} is on sale", url=store_url(app_id),
                          description=format_price(price), color=discord.Color.green())
    if details and details.get("header_image"):
        embed.set_image(url=details["header_image"])

    for channel_id, user_ids in game["watchers"].items():
        channel = bot.get_channel(int(channel_id))
        if channel is None:
            log.warning("Can't find channel %s to announce a sale on %s", channel_id, game["name"])
            continue
        mentions = " ".join(f"<@{user_id}>" for user_id in user_ids)
        await channel.send(content=mentions, embed=embed)
