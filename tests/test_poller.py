"""Tests for the poller: offset advance, persistence, backoff."""
import json
import os
import tempfile
import unittest
from unittest import mock

from tgpoll.client import TelegramError
from tgpoll.poller import Poller


def _update(update_id, text="hi"):
    return {
        "update_id": update_id,
        "message": {
            "message_id": update_id,
            "chat": {"id": 1, "type": "private"},
            "text": text,
        },
    }


class FakeBot:
    """Returns canned batches, then empty lists; can fail once."""

    def __init__(self, batches, fail_first=False):
        self.batches = list(batches)
        self.fail_first = fail_first
        self.calls = []

    def get_updates(self, offset=None, timeout=30, limit=100):
        self.calls.append(offset)
        if self.fail_first:
            self.fail_first = False
            raise TelegramError("boom")
        return self.batches.pop(0) if self.batches else []


class PollerTest(unittest.TestCase):
    def test_offset_advances_past_highest_update(self):
        bot = FakeBot([[_update(10), _update(11)], [_update(12)], []])
        poller = Poller(bot)
        self.assertEqual(len(poller.poll_once()), 2)
        self.assertEqual(poller.offset, 12)
        self.assertEqual(len(poller.poll_once()), 1)
        self.assertEqual(poller.offset, 13)

    def test_offset_persists_and_resumes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "offset.json")
            bot = FakeBot([[_update(5)]])
            Poller(bot, offset_file=path).poll_once()
            with open(path) as fh:
                self.assertEqual(json.load(fh), {"offset": 6})
            # A fresh poller resumes from the saved offset, not from 0.
            bot2 = FakeBot([[]])
            poller2 = Poller(bot2, offset_file=path)
            self.assertEqual(poller2.offset, 6)
            poller2.poll_once()
            self.assertEqual(bot2.calls, [6])

    def test_corrupt_offset_file_starts_fresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "offset.json")
            with open(path, "w") as fh:
                fh.write("not json{")
            self.assertIsNone(Poller(FakeBot([[]]), offset_file=path).offset)

    def test_iter_updates_backs_off_then_recovers(self):
        bot = FakeBot([[_update(3)], []], fail_first=True)
        poller = Poller(bot)
        with mock.patch("tgpoll.poller.time.sleep") as sleep:
            gen = poller.iter_updates()
            self.assertEqual(next(gen)["update_id"], 3)
            sleep.assert_called_once_with(1)


if __name__ == "__main__":
    unittest.main()
