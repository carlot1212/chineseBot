import json
import os
from pathlib import Path

DEFAULT_PATH = Path(__file__).with_name("watchlist.json")


class Watchlist:
    """Games people are waiting on a sale for, saved to a JSON file.

    games maps a Steam app id to {"name", "last_discount", "watchers"}, where watchers maps
    a Discord channel id to the ids of the users there who asked to be pinged. Ids are kept
    as strings because JSON object keys must be strings.
    """

    def __init__(self, path=DEFAULT_PATH):
        self.path = Path(path)
        self.games = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}

    def save(self):
        # Write then rename, so a crash mid-write can't leave a half-written watchlist.
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.games, indent=2), encoding="utf-8")
        os.replace(temp, self.path)

    def add(self, app_id, name, channel_id, user_id, current_discount):
        """Watch a game for a user in a channel. False if they were already watching it there."""
        game = self.games.setdefault(app_id, {"name": name, "last_discount": current_discount, "watchers": {}})
        users = game["watchers"].setdefault(str(channel_id), [])
        if str(user_id) in users:
            return False
        users.append(str(user_id))
        self.save()
        return True

    def remove(self, app_id, channel_id, user_id):
        """Stop watching a game for a user in a channel. False if they weren't watching it there."""
        game = self.games.get(app_id)
        users = game["watchers"].get(str(channel_id), []) if game else []
        if str(user_id) not in users:
            return False
        users.remove(str(user_id))
        if not users:
            del game["watchers"][str(channel_id)]
        if not game["watchers"]:
            del self.games[app_id]
        self.save()
        return True

    def in_channel(self, channel_id):
        """{app_id: game} for the games anyone is watching in this channel."""
        return {app_id: game for app_id, game in self.games.items() if str(channel_id) in game["watchers"]}

    def find_in_channel(self, channel_id, query):
        """The app id of a game watched in this channel whose name matches query, or None."""
        query = query.strip().lower()
        games = self.in_channel(channel_id)
        for app_id, game in games.items():
            if game["name"].lower() == query:
                return app_id
        for app_id, game in games.items():
            if query in game["name"].lower():
                return app_id
        return None
