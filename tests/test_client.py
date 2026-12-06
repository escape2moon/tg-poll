"""Tests for the Telegram client. All HTTP is mocked; no token needed."""
import io
import json
import unittest
from unittest import mock

from tgpoll.client import Bot, TelegramError

TOKEN = "123456:TESTTOKEN"


def _fake_response(payload, status=200):
    body = io.BytesIO(json.dumps(payload).encode())
    resp = mock.MagicMock()
    resp.__enter__.return_value = body
    resp.__exit__.return_value = False
    return resp


class ClientTest(unittest.TestCase):
    def setUp(self):
        self.bot = Bot(TOKEN)

    def test_get_me_returns_bot_info(self):
        payload = {"ok": True, "result": {"id": 1, "username": "demo_bot"}}
        with mock.patch("tgpoll.client.urllib.request.urlopen",
                         return_value=_fake_response(payload)):
            self.assertEqual(self.bot.get_me()["username"], "demo_bot")

    def test_error_envelope_raises(self):
        payload = {"ok": False, "description": "Unauthorized"}
        with mock.patch("tgpoll.client.urllib.request.urlopen",
                         return_value=_fake_response(payload)):
            with self.assertRaises(TelegramError):
                self.bot.get_me()

    def test_get_updates_sends_offset(self):
        payload = {"ok": True, "result": []}
        seen = {}

        def fake_urlopen(request, timeout=None):
            seen["body"] = json.loads(request.data.decode())
            seen["url"] = request.full_url
            return _fake_response(payload)

        with mock.patch("tgpoll.client.urllib.request.urlopen",
                         side_effect=fake_urlopen):
            self.bot.get_updates(offset=42, timeout=5)
        self.assertEqual(seen["body"]["offset"], 42)
        self.assertEqual(seen["body"]["timeout"], 5)
        self.assertTrue(seen["url"].endswith("/bot123456:TESTTOKEN/getUpdates"))

    def test_send_message_posts_chat_and_text(self):
        payload = {"ok": True, "result": {"message_id": 7}}
        seen = {}

        def fake_urlopen(request, timeout=None):
            seen["body"] = json.loads(request.data.decode())
            return _fake_response(payload)

        with mock.patch("tgpoll.client.urllib.request.urlopen",
                         side_effect=fake_urlopen):
            result = self.bot.send_message(99, "hello")
        self.assertEqual(result["message_id"], 7)
        self.assertEqual(seen["body"], {"chat_id": 99, "text": "hello"})

    def test_empty_token_rejected(self):
        with self.assertRaises(ValueError):
            Bot("")


if __name__ == "__main__":
    unittest.main()
