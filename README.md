# chineseBot

A Discord bot that tracks Steam deals.

## Commands

| Command | What it does |
| --- | --- |
| `!watch <game>` | Post in this channel when the game goes on sale, or when its discount gets deeper |
| `!unwatch <game>` | Stop watching a game in this channel. Sales keep being posted while anyone else here still watches it |
| `!watchlist` | The games watched in this channel, their current prices and who is watching |

`<game>` can be a name (`hades`), a Steam app id (`1145360`) or a store link.

The bot checks watched games once a day at 11 AM Pacific, an hour after Steam's sales start. Watched games are saved to `watchlist.json`.

## Setup

1. Create a bot at https://discord.com/developers/applications, turn on **Message Content Intent** under Bot, and invite it to your server with the Send Messages and Embed Links permissions.
2. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill in `DISCORD_API_KEY`.
4. Run it:

   ```
   python main.py
   ```

## Data source

Prices and game lookups come from the Steam store API, in the currency of `STEAM_COUNTRY` (default `us`). It needs no API key.
