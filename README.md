# chineseBot

A Discord bot that tracks Steam deals.

## Commands

| Command | What it does |
| --- | --- |
| `!deals [count]` | The best Steam deals right now: well-reviewed games ranked by CheapShark's deal rating (default 10, max 20) |
| `!price <game>` | A game's current Steam price |
| `!watch <game>` | Ping you in this channel when the game goes on sale, or when its discount gets deeper |
| `!unwatch <game>` | Stop pinging you about a game in this channel |
| `!watchlist` | The games watched in this channel, their current prices and who is watching |

`<game>` can be a name (`hades`), a Steam app id (`1145360`) or a store link.

The bot checks watched games every hour. Watched games are saved to `watchlist.json`.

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

## Data sources

- Prices and game lookups: the Steam store API, in the currency of `STEAM_COUNTRY` (default `us`).
- `!deals`: [CheapShark](https://www.cheapshark.com), which always reports USD.

Neither needs an API key.
