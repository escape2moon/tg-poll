"""A tiny update router: commands, text, and filtered message handlers."""
from __future__ import annotations


class Router:
    """Match incoming updates to handlers, first match wins.

    A handler receives ``(message, update)``. Predicates receive the same
    pair and decide whether the handler applies. ``dispatch`` returns True
    when some handler ran.
    """

    def __init__(self):
        self._handlers: list = []

    def add(self, predicate, func):
        self._handlers.append((predicate, func))
        return func

    def command(self, name: str, func=None):
        """Match ``/name``, ``/name args`` and ``/name@BotName``."""
        name = name.lstrip("/")

        def predicate(message, update):
            text = (message.get("text") or "").strip()
            if not text.startswith("/"):
                return False
            first = text.split(None, 1)[0][1:]
            return first == name or first == f"{name}@{update.get('bot_username', '')}"

        def wrap(fn):
            return self.add(predicate, fn)

        return wrap(func) if func is not None else wrap

    def text(self, func=None):
        """Match any message that carries text."""

        def predicate(message, update):
            return bool(message.get("text"))

        def wrap(fn):
            return self.add(predicate, fn)

        return wrap(func) if func is not None else wrap

    def message(self, func=None, *, chat_id=None, user_id=None, startswith=None):
        """Match a message, optionally filtered by chat, sender or prefix."""

        def predicate(message, update):
            if chat_id is not None and message.get("chat", {}).get("id") != chat_id:
                return False
            if user_id is not None and message.get("from", {}).get("id") != user_id:
                return False
            if startswith is not None and not (message.get("text") or "").startswith(
                startswith
            ):
                return False
            return True

        def wrap(fn):
            return self.add(predicate, fn)

        return wrap(func) if func is not None else wrap

    def dispatch(self, update: dict) -> bool:
        message = update.get("message") or update.get("edited_message") or {}
        if not message:
            return False
        for predicate, func in self._handlers:
            if predicate(message, update):
                func(message, update)
                return True
        return False
