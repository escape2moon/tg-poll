"""Tests for the router: commands, text, filters, first match wins."""
import unittest

from tgpoll.router import Router


def _update(text, chat_id=1, user_id=7):
    return {
        "update_id": 1,
        "message": {
            "message_id": 1,
            "from": {"id": user_id},
            "chat": {"id": chat_id},
            "text": text,
        },
    }


class RouterTest(unittest.TestCase):
    def test_command_matches_plain_and_with_args(self):
        router = Router()
        seen = []
        router.command("/start")(lambda m, u: seen.append("start"))
        self.assertTrue(router.dispatch(_update("/start")))
        self.assertTrue(router.dispatch(_update("/start hello")))
        self.assertEqual(len(seen), 2)
        self.assertFalse(router.dispatch(_update("/stop")))

    def test_command_matches_at_botname(self):
        router = Router()
        seen = []
        router.command("/ping")(lambda m, u: seen.append("ping"))
        update = _update("/ping@demo_bot")
        update["bot_username"] = "demo_bot"
        self.assertTrue(router.dispatch(update))
        self.assertEqual(seen, ["ping"])

    def test_text_catch_all_and_first_match_wins(self):
        router = Router()
        order = []
        router.command("/start")(lambda m, u: order.append("cmd"))
        router.text(lambda m, u: order.append("text"))
        router.dispatch(_update("/start"))
        router.dispatch(_update("hello"))
        self.assertEqual(order, ["cmd", "text"])

    def test_message_filters(self):
        router = Router()
        seen = []
        router.message(lambda m, u: seen.append("hit"), chat_id=5)
        self.assertFalse(router.dispatch(_update("hi", chat_id=1)))
        self.assertTrue(router.dispatch(_update("hi", chat_id=5)))
        self.assertEqual(seen, ["hit"])

    def test_update_without_message_is_ignored(self):
        router = Router()
        router.text(lambda m, u: (_ for _ in ()).throw(AssertionError("nope")))
        self.assertFalse(router.dispatch({"update_id": 9}))


if __name__ == "__main__":
    unittest.main()
