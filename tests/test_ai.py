"""AI client tests. Standard library only, no network calls.
Run: python3 -m unittest discover -s tests -v

The test with a fake key patches urllib so no real request is made.
"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import ai


class TestAiDisabledWithoutKey(unittest.TestCase):
    def test_no_key_means_manual_mode(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            # ai.is_enabled reads the live environment
            self.assertFalse(ai.is_enabled())
            result = ai.triage_text("tap drips")
            self.assertFalse(result["used"])
            self.assertIn("manual mode", result["reason"])


class TestAiWithFakeKey(unittest.TestCase):
    def test_fake_key_returns_parsed_suggestion_without_network(self):
        fake_body = b'{"candidates": [{"content": {"parts": [{"text": "Category: plumbing\\nCheck: none\\nUrgent: no"}]}}]}'

        class FakeResp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return fake_body

        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-key-for-test-only"}):
            with mock.patch("app.ai.urllib.request.urlopen", return_value=FakeResp()):
                with mock.patch("app.ai.calls_today", return_value=0):
                    with mock.patch("app.ai.store.record_ai_call", return_value=1):
                        result = ai.triage_text("tap drips")
        self.assertTrue(result["used"])
        self.assertIn("plumbing", result["suggestion"])

    def test_daily_cap_blocks_calls(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-key-for-test-only"}):
            with mock.patch("app.ai.calls_today", return_value=999):
                result = ai.triage_text("tap drips")
        self.assertFalse(result["used"])
        self.assertIn("cap", result["reason"])


if __name__ == "__main__":
    unittest.main()
