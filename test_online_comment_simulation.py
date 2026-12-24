import argparse
import tempfile
from pathlib import Path
import unittest

from online_comment_simulation import (
    SUBMISSION_INTERVAL_SECONDS,
    fill_comment,
    parse_args,
    resolve_message,
)


class OnlineSimulationTests(unittest.TestCase):
    def test_parse_args_defaults(self):
        args = parse_args([])
        self.assertIsNone(args.url)
        self.assertIsNone(args.message)
        self.assertEqual(args.max, 0)
        self.assertEqual(args.wait, SUBMISSION_INTERVAL_SECONDS)
        self.assertEqual(args.wait, 10.0)
        self.assertFalse(args.headless)

    def test_parse_args_accepts_options(self):
        args = parse_args([
            "--url", "https://example.com/test",
            "--message", "Test comment",
            "--input-selector", "textarea.test",
            "--submit-selector", "button.send",
            "--max", "2",
            "--wait", "12.5",
            "--headless",
        ])
        self.assertEqual(args.url, "https://example.com/test")
        self.assertEqual(args.message, "Test comment")
        self.assertIsNone(args.message_file)
        self.assertEqual(args.input_selector, "textarea.test")
        self.assertEqual(args.submit_selector, "button.send")
        self.assertEqual(args.max, 2)
        self.assertEqual(args.wait, 12.5)
        self.assertTrue(args.headless)

    def test_negative_limits_and_wait_are_rejected_by_run(self):
        from online_comment_simulation import run

        args = argparse.Namespace(
            url="https://example.com/test",
            message="Test comment",
            message_file=None,
            input_selector="textarea",
            submit_selector=None,
            max=-1,
            wait=1.0,
            headless=True,
        )
        with self.assertRaisesRegex(ValueError, "Max must be zero or greater"):
            run(args)

        args.max = 1
        args.wait = 9
        with self.assertRaisesRegex(ValueError, "Wait must be at least 10 seconds"):
            run(args)

    def test_blank_url_and_message_are_rejected_by_run(self):
        from online_comment_simulation import run

        base = argparse.Namespace(
            url=" ",
            message=" ",
            message_file=None,
            input_selector="textarea",
            submit_selector=None,
            max=1,
            wait=1.0,
            headless=True,
        )
        with self.assertRaisesRegex(ValueError, "URL cannot be blank"):
            run(base)

        base.url = "https://example.com/test"
        with self.assertRaisesRegex(ValueError, "Message cannot be blank"):
            run(base)

    def test_fill_comment_preserves_paragraph_breaks(self):
        class FakeField:
            def __init__(self):
                self.value = None

            def fill(self, value):
                self.value = value

        field = FakeField()
        message = "First paragraph.\n\nSecond paragraph.\nThird line."
        fill_comment(field, message)
        self.assertEqual(field.value, message)

    def test_direct_message_preserves_leading_and_trailing_whitespace(self):
        args = argparse.Namespace(message="  First\n\nSecond  ", message_file=None)
        self.assertEqual(resolve_message(args), "  First\n\nSecond  ")

    def test_message_file_preserves_paragraph_breaks(self):
        message = "First paragraph.\n\nSecond paragraph.\n"
        with tempfile.TemporaryDirectory() as directory:
            message_file = Path(directory) / "message.txt"
            message_file.write_text(message, encoding="utf-8")
            args = argparse.Namespace(
                message=None,
                message_file=message_file,
            )
            self.assertEqual(resolve_message(args), message)


if __name__ == "__main__":
    unittest.main()
