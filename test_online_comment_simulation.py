import argparse
import unittest

from online_comment_simulation import parse_args


class OnlineSimulationTests(unittest.TestCase):
    def test_parse_args_defaults(self):
        args = parse_args([])
        self.assertIsNone(args.url)
        self.assertIsNone(args.message)
        self.assertEqual(args.max, 0)
        self.assertEqual(args.wait, 1.0)
        self.assertFalse(args.headless)

    def test_parse_args_accepts_options(self):
        args = parse_args([
            "--url", "https://example.com/test",
            "--message", "Test comment",
            "--input-selector", "textarea.test",
            "--submit-selector", "button.send",
            "--max", "2",
            "--wait", "0.5",
            "--headless",
        ])
        self.assertEqual(args.url, "https://example.com/test")
        self.assertEqual(args.message, "Test comment")
        self.assertEqual(args.input_selector, "textarea.test")
        self.assertEqual(args.submit_selector, "button.send")
        self.assertEqual(args.max, 2)
        self.assertEqual(args.wait, 0.5)
        self.assertTrue(args.headless)

    def test_negative_limits_and_wait_are_rejected_by_run(self):
        from online_comment_simulation import run

        args = argparse.Namespace(
            url="https://example.com/test",
            message="Test comment",
            input_selector="textarea",
            submit_selector=None,
            max=-1,
            wait=1.0,
            headless=True,
        )
        with self.assertRaisesRegex(ValueError, "Max must be zero or greater"):
            run(args)

        args.max = 1
        args.wait = -1
        with self.assertRaisesRegex(ValueError, "Wait must be zero or greater"):
            run(args)

    def test_blank_url_and_message_are_rejected_by_run(self):
        from online_comment_simulation import run

        base = argparse.Namespace(
            url=" ",
            message=" ",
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


if __name__ == "__main__":
    unittest.main()
