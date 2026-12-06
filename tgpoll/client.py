"""Minimal Telegram Bot API client (standard library only)."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

DEFAULT_API_BASE = "https://api.telegram.org"


class TelegramError(Exception):
    """Raised when Telegram answers with an error or cannot be reached."""


class Bot:
    """Thin wrapper around the Telegram Bot API.

    Only the calls a polling bot needs: getMe, getUpdates, sendMessage.
    No third-party dependencies; the token is never logged.
    """

    def __init__(self, token: str, api_base: str = DEFAULT_API_BASE):
        if not token:
            raise ValueError("a bot token is required")
        self.token = token
        self.api_base = api_base.rstrip("/")

    def _call(self, method: str, payload: dict | None = None, timeout: int = 60):
        url = f"{self.api_base}/bot{self.token}/{method}"
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode()
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as resp:
                body = json.load(resp)
        except urllib.error.HTTPError as exc:
            try:
                body = json.load(exc)
                detail = body.get("description", "")
            except Exception:
                detail = ""
            raise TelegramError(
                f"Telegram API HTTP {exc.code} on {method}: {detail or exc}"
            ) from exc
        except urllib.error.URLError as exc:
            raise TelegramError(f"could not reach Telegram API: {exc}") from exc
        if not body.get("ok"):
            raise TelegramError(
                f"Telegram API error on {method}: "
                f"{body.get('description', body)}"
            )
        return body["result"]

    def get_me(self) -> dict:
        """Return the bot's own user info (also verifies the token)."""
        return self._call("getMe")

    def get_updates(
        self, offset: int | None = None, timeout: int = 30, limit: int = 100
    ) -> list:
        """Long-poll for updates. ``offset`` skips already-seen updates."""
        payload: dict = {"timeout": timeout, "limit": limit}
        if offset is not None:
            payload["offset"] = offset
        # The HTTP timeout must outlive the long-poll window.
        return self._call("getUpdates", payload, timeout=timeout + 10)

    def send_message(self, chat_id: int | str, text: str, **kwargs) -> dict:
        """Send a text message. Extra kwargs pass through (parse_mode, ...)."""
        payload = {"chat_id": chat_id, "text": text, **kwargs}
        return self._call("sendMessage", payload)
