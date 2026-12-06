"""Command-line interface: verify a token, print one batch, or run an echo bot."""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__
from .client import Bot, TelegramError
from .poller import Poller
from .router import Router


def _get_token(args) -> str:
    token = args.token or os.environ.get("TG_BOT_TOKEN", "")
    if not token:
        print(
            "error: no bot token. Pass --token or set TG_BOT_TOKEN.",
            file=sys.stderr,
        )
        raise SystemExit(2)
    return token


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tg-poll",
        description=(
            "Run a Telegram bot by long-polling getUpdates — no webhook, "
            "no public URL, no server. Default mode is a small echo bot."
        ),
    )
    parser.add_argument("--token", help="bot token (or TG_BOT_TOKEN env var)")
    parser.add_argument("--offset", help="file that stores the update offset")
    parser.add_argument(
        "--timeout", type=int, default=30, help="long-poll timeout in seconds"
    )
    parser.add_argument("--get-me", action="store_true", help="verify the token and exit")
    parser.add_argument(
        "--once",
        action="store_true",
        help="fetch one batch of updates as JSON and exit",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    try:
        bot = Bot(_get_token(args))
        if args.get_me:
            me = bot.get_me()
            print(f"@{me.get('username')} ({me.get('first_name')}) — token OK")
            return 0
        poller = Poller(bot, offset_file=args.offset, poll_timeout=args.timeout)
        if args.once:
            print(json.dumps(poller.poll_once(), ensure_ascii=False, indent=2))
            return 0
        router = Router()

        @router.command("/start")
        def _start(message, update):
            bot.send_message(
                message["chat"]["id"],
                "Hi! I'm a polling bot. Send me any text and I'll echo it back.",
            )

        @router.text
        def _echo(message, update):
            bot.send_message(
                message["chat"]["id"], f"echo: {message['text']}"
            )

        print("polling… (Ctrl-C to stop)")
        poller.run(router.dispatch)
        return 0
    except TelegramError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
