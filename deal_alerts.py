import logging

from steam import steam_session, get_prices, store_url

# A child of the "discord" logger, so warnings land in discord.log with the bot's own logs.
log = logging.getLogger("discord.deal_alerts")


async def check_watchlist(bot, watchlist):
    """Post in each watching channel when a watched game goes on sale or its discount gets deeper."""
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
            await _announce(bot, app_id, game, price)
        game["last_discount"] = discount
        changed = True

    if changed:
        watchlist.save()


async def _announce(bot, app_id, game, price):
    # Discord previews the store link, so the message itself stays one line.
    message = f"**{game['name']}** is {price['discount']}% off for {price['final_formatted']}: {store_url(app_id)}"
    for channel_id in game["watchers"]:
        channel = bot.get_channel(int(channel_id))
        if channel is None:
            log.warning("Can't find channel %s to announce a sale on %s", channel_id, game["name"])
            continue
        await channel.send(message)
