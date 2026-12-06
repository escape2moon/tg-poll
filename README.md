# tg-poll

Run a Telegram bot **without a webhook**: long-poll `getUpdates` with a
durable offset and a tiny router. Zero dependencies — Python 3.9+ standard
library only.

A webhook needs a public HTTPS URL and a server that is always up. Polling
needs neither: the bot asks Telegram "anything new?", Telegram holds the
request open until something arrives, and the offset (the id of the next
update to fetch) is saved to disk after every batch — so a restart never
replays old messages or skips new ones.

## Install

```bash
pip install git+https://github.com/escape2moon/tg-poll.git
# or, from a local checkout:
pip install .
```

## Quickstart

```python
import os
from tgpoll import Bot, Poller, Router

bot = Bot(os.environ["TG_BOT_TOKEN"])
router = Router()

@router.command("/start")
def start(message, update):
    bot.send_message(message["chat"]["id"], "Hi! Send me any text.")

@router.text
def echo(message, update):
    bot.send_message(message["chat"]["id"], f"echo: {message['text']}")

Poller(bot, offset_file=".tg-offset").run(router.dispatch)
```

A complete working version lives in [`examples/echo_bot.py`](examples/echo_bot.py).

## CLI

```bash
# Verify a token
tg-poll --token <TOKEN> --get-me

# Fetch one batch of updates as JSON and exit
tg-poll --token <TOKEN> --once

# Run the built-in echo bot (token via --token or TG_BOT_TOKEN)
tg-poll --token <TOKEN> --offset .tg-offset
```

The token is read from `--token` or the `TG_BOT_TOKEN` environment variable
and is never printed or stored.

## API

| Piece | What it does |
| ----- | ------------ |
| `Bot(token)` | `get_me()`, `get_updates(offset, timeout, limit)`, `send_message(chat_id, text, **kwargs)`; Telegram errors raise `TelegramError` |
| `Poller(bot, offset_file, poll_timeout, limit)` | `poll_once()` fetches one batch and advances the offset; `iter_updates()` yields forever with 1s→30s backoff on network errors; `run(handler)` calls `handler(update)` for every update |
| `Router()` | `command("/start")`, `text`, `message(chat_id=…, user_id=…, startswith=…)`; `dispatch(update)` runs the first matching handler |

## Polling vs webhook

|  | Polling (this library) | Webhook |
| -- | ---------------------- | ------- |
| Needs a public URL | No | Yes (HTTPS) |
| Works on a laptop / home PC | Yes | Only with a tunnel |
| Misses messages while down | No — offset resumes | Yes, unless Telegram retries |
| Latency | Up to the poll timeout (default 30s) | Instant |

## Tests

```bash
python -m unittest discover -s tests -v
```

## Why this exists

I run a small Telegram bot from a home PC behind no public URL, and the
usual webhook setups never fit. The polling loop, the offset file and the
"first @ wins" reply rules kept being re-implemented by hand, so they became
this library — built during [MLH Global Hack Week: Open Source
Week](https://ghw.mlh.com) (December 2026).

## License

MIT. See [LICENSE](LICENSE).
