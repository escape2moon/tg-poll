"""Echo bot in ~20 lines: reply to every text message with an echo.

Run it with:  TG_BOT_TOKEN=<your token> python examples/echo_bot.py
"""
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


if __name__ == "__main__":
    Poller(bot, offset_file=".tg-offset").run(router.dispatch)
