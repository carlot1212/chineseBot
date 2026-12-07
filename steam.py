import os
import re

import aiohttp

STORE_API = "https://store.steampowered.com/api"
CHEAPSHARK_API = "https://www.cheapshark.com/api/1.0"
CHEAPSHARK_STEAM_STORE_ID = "1"
# CheapShark refuses requests without a descriptive User-Agent.
USER_AGENT = "chineseBot/0.1 (Discord Steam deals bot)"
PRICE_BATCH_SIZE = 100

_STORE_URL = re.compile(r"store\.steampowered\.com/app/(\d+)")


class SteamError(Exception):
    pass


def steam_session():
    return aiohttp.ClientSession(headers={"User-Agent": USER_AGENT}, timeout=aiohttp.ClientTimeout(total=20))


def country():
    """Steam country code for prices and currency, e.g. us, gb, ca."""
    return os.getenv("STEAM_COUNTRY", "us").strip().lower() or "us"


def store_url(app_id):
    return f"https://store.steampowered.com/app/{app_id}"


def parse_app_id(text):
    """The app id in a Steam store link or a bare number, or None."""
    text = text.strip()
    if text.isdigit():
        return text
    match = _STORE_URL.search(text)
    return match.group(1) if match else None


async def _get(session, url, params=None):
    async with session.get(url, params=params) as response:
        if response.status == 200:
            # Steam sometimes labels JSON as text/html.
            return await response.json(content_type=None)
        if response.status in (403, 429):
            raise SteamError("Steam is rate limiting the bot. Try again in a few minutes.")
        raise SteamError(f"Steam returned an error ({response.status}).")


async def get_details(session, app_id):
    """Name, header image and type of a Steam app, or None if Steam has no such app.
    Steam only answers this for one app per request."""
    data = await _get(session, f"{STORE_API}/appdetails",
                      params={"appids": app_id, "cc": country(), "filters": "basic"})
    entry = (data or {}).get(str(app_id))
    if not entry or not entry.get("success"):
        return None
    return entry["data"]


async def get_prices(session, app_ids):
    """Current prices by app id. An app maps to None when it has no price (free or unreleased);
    apps Steam couldn't answer for are left out, so a hiccup isn't mistaken for a sale ending."""
    app_ids = [str(app_id) for app_id in app_ids]
    prices = {}
    for start in range(0, len(app_ids), PRICE_BATCH_SIZE):
        batch = app_ids[start:start + PRICE_BATCH_SIZE]
        data = await _get(session, f"{STORE_API}/appdetails",
                          params={"appids": ",".join(batch), "cc": country(), "filters": "price_overview"})
        for app_id in batch:
            entry = (data or {}).get(app_id)
            if not entry or not entry.get("success"):
                continue
            # Steam sends an empty list instead of an object when there's no price.
            overview = entry["data"].get("price_overview") if isinstance(entry["data"], dict) else None
            prices[app_id] = _price(overview) if overview else None
    return prices


def _price(overview):
    return {
        "initial": overview["initial"],
        "final": overview["final"],
        "discount": overview["discount_percent"],
        "initial_formatted": overview["initial_formatted"],
        "final_formatted": overview["final_formatted"],
    }


def format_price(price):
    if price is None:
        return "no price listed"
    if price["discount"]:
        return f"~~{price['initial_formatted']}~~ **{price['final_formatted']}** (-{price['discount']}%)"
    return price["final_formatted"]


async def search_games(session, term, limit=5):
    data = await _get(session, f"{STORE_API}/storesearch/",
                      params={"term": term, "l": "english", "cc": country()})
    games = [{"id": str(item["id"]), "name": item["name"]}
             for item in (data or {}).get("items", []) if item.get("type") == "app"]
    return games[:limit]


async def find_game(session, query):
    """(app_id, name) for a store link, app id or game name, or None if nothing matches."""
    app_id = parse_app_id(query)
    if app_id:
        details = await get_details(session, app_id)
        return (app_id, details["name"]) if details else None
    games = await search_games(session, query, limit=10)
    if not games:
        return None
    # Steam ranks by popularity, so "hades" finds Hades II first: prefer an exact name match.
    exact = next((game for game in games if game["name"].lower() == query.strip().lower()), games[0])
    return exact["id"], exact["name"]


async def top_deals(session, count, min_steam_rating=75):
    """The best-rated current Steam deals from CheapShark. Prices are in USD."""
    return await _get(session, f"{CHEAPSHARK_API}/deals", params={
        "storeID": CHEAPSHARK_STEAM_STORE_ID,
        "sortBy": "Deal Rating",
        "onSale": 1,
        "steamRating": min_steam_rating,
        "pageSize": count,
    })
