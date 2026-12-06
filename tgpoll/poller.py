"""Long-polling loop with durable offset storage.

A webhook needs a public HTTPS URL and a server that is always up. Polling
needs neither: the bot asks Telegram "anything new?" and Telegram holds the
request open until something arrives (or the timeout hits). The offset is
the id of the next update to fetch; it is saved to disk after every batch,
so a restart never replays old messages or skips new ones.
"""
from __future__ import annotations

import json
import os
import time

from .client import TelegramError

MAX_BACKOFF = 30


class Poller:
    """Fetches updates in a loop and remembers where it stopped."""

    def __init__(
        self,
        bot,
        offset_file: str | None = None,
        poll_timeout: int = 30,
        limit: int = 100,
    ):
        self.bot = bot
        self.offset_file = offset_file
        self.poll_timeout = poll_timeout
        self.limit = limit
        self.offset: int | None = self._load_offset()

    def _load_offset(self) -> int | None:
        if not self.offset_file:
            return None
        try:
            with open(self.offset_file, encoding="utf-8") as fh:
                return int(json.load(fh).get("offset"))
        except (OSError, ValueError, AttributeError, TypeError):
            return None

    def _save_offset(self) -> None:
        if not self.offset_file:
            return
        tmp = self.offset_file + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"offset": self.offset}, fh)
        os.replace(tmp, self.offset_file)

    def poll_once(self) -> list:
        """Fetch one batch; advance and persist the offset on success."""
        updates = self.bot.get_updates(
            offset=self.offset, timeout=self.poll_timeout, limit=self.limit
        )
        if updates:
            self.offset = max(u["update_id"] for u in updates) + 1
            self._save_offset()
        return updates

    def iter_updates(self):
        """Yield updates forever, backing off (1s..30s) on network errors."""
        delay = 1
        while True:
            try:
                yield from self.poll_once()
                delay = 1
            except TelegramError:
                time.sleep(delay)
                delay = min(delay * 2, MAX_BACKOFF)

    def run(self, handler) -> None:
        """Call ``handler(update)`` for every update, forever."""
        for update in self.iter_updates():
            handler(update)
