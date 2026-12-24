#!/usr/bin/env python3
"""Fill and submit comment inputs on a page using a fixed message.

This script performs real browser form submissions. Use it only on pages and
accounts you are authorized to test.
"""

import argparse
import json
from pathlib import Path

# --- Fallback config (used when CLI args are omitted) ---
URL = ""
MESSAGE = ""
SUBMISSION_INTERVAL_SECONDS = 10.0
# -------------------------------------------------------


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Page URL containing comment inputs")
    message_group = parser.add_mutually_exclusive_group()
    message_group.add_argument("--message", help="Comment body to submit")
    message_group.add_argument(
        "--message-file",
        type=Path,
        help="Read the comment body from a UTF-8 text file",
    )
    parser.add_argument(
        "--input-selector",
        default=(
            "textarea, input[type=text], "
            "[contenteditable=true], "
            "textarea[placeholder*='conversation' i], "
            "textarea[placeholder*='comment' i]"
        ),
        help="CSS selector for comment input fields",
    )
    parser.add_argument(
        "--submit-selector",
        default=None,
        help="CSS selector for submit buttons; if omitted, the enclosing "
             "form or nearest button is used",
    )
    parser.add_argument("--max", type=int, default=0,
                        help="Max number of comments to post (0 = all)")
    parser.add_argument(
        "--wait",
        type=float,
        default=SUBMISSION_INTERVAL_SECONDS,
        help="Minimum seconds to wait between submissions (default: 10)",
    )
    parser.add_argument("--headless", action="store_true",
                        help="Run browser headless")
    return parser.parse_args(argv)


def find_submit(field):
    """Return a submit button element near the given input field, or None."""
    handle = field.evaluate_handle("""
        (el) => {
            const sel = 'button[type=submit], input[type=submit], button';
            const form = el.closest('form');
            if (form) {
                const b = form.querySelector(sel);
                if (b) return b;
            }
            // Walk up a few levels looking for a sibling button.
            let node = el;
            for (let depth = 0; depth < 4 && node; depth++) {
                const parent = node.parentElement;
                if (parent) {
                    const b = parent.querySelector(sel);
                    if (b) return b;
                }
                node = parent;
            }
            return null;
        }
    """)
    return handle.as_element() if handle else None


def fill_comment(field, message: str) -> None:
    """Fill a comment field while retaining embedded paragraph breaks."""
    field.fill(message)


def resolve_message(args: argparse.Namespace) -> str:
    if getattr(args, "message_file", None) is not None:
        return args.message_file.read_text(encoding="utf-8")
    if args.message is not None:
        return args.message
    return MESSAGE


def run(args: argparse.Namespace) -> dict:
    url = (args.url or URL).strip()
    message = resolve_message(args)
    if not url:
        raise ValueError("URL cannot be blank.")
    if not message.strip():
        raise ValueError("Message cannot be blank.")
    if args.max < 0:
        raise ValueError("Max must be zero or greater.")
    if args.wait < SUBMISSION_INTERVAL_SECONDS:
        raise ValueError("Wait must be at least 10 seconds.")

    from playwright.sync_api import sync_playwright

    submitted = 0
    skipped = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=args.headless)
        try:
            page = browser.new_page()
            page.goto(url, wait_until="load")
            page.wait_for_timeout(1500)

            inputs = page.query_selector_all(args.input_selector)
            total = len(inputs)
            limit = args.max if args.max > 0 else total

            for field in inputs[:limit]:
                if field.is_disabled() or not field.is_visible():
                    skipped += 1
                    continue

                field.click()
                fill_comment(field, message)

                submit = (page.query_selector(args.submit_selector)
                          if args.submit_selector else find_submit(field))
                if submit is None or submit.is_disabled() or not submit.is_visible():
                    skipped += 1
                    continue

                submit.click()
                submitted += 1
                page.wait_for_timeout(int(args.wait * 1000))
        finally:
            browser.close()

    return {
        "url": url,
        "message": message,
        "inputs_found": total,
        "submitted": submitted,
        "skipped": skipped,
        "error": None,
    }


def main() -> int:
    args = parse_args()

    try:
        result = run(args)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2, ensure_ascii=False))
        return 1

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())