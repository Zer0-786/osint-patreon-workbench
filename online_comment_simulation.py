#!/usr/bin/env python3
"""Fill and submit comment inputs on a page using a fixed message."""

import argparse
import json

# --- Fallback config (used when CLI args are omitted) ---
URL = "https://example.com/post"
MESSAGE = "Your comment body here"
# -------------------------------------------------------


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Page URL containing comment inputs")
    parser.add_argument("--message", help="Comment body to submit")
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
    parser.add_argument("--wait", type=float, default=1.0,
                        help="Seconds to wait between submit and next input")
    parser.add_argument("--headless", action="store_true",
                        help="Run browser headless")
    return parser.parse_args()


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


def run(args: argparse.Namespace) -> dict:
    from playwright.sync_api import sync_playwright

    message = (args.message or MESSAGE).strip()
    if not message:
        raise ValueError("Message cannot be blank.")

    submitted = 0
    skipped = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=args.headless)
        page = browser.new_page()
        page.goto(args.url or URL, wait_until="load")
        page.wait_for_timeout(1500)

        inputs = page.query_selector_all(args.input_selector)
        total = len(inputs)
        limit = args.max if args.max > 0 else total

        for field in inputs[:limit]:
            if field.is_disabled():
                skipped += 1
                continue

            field.click()
            field.fill(message) if field.evaluate(
                "(el) => el.tagName.toLowerCase() !== 'div' && "
                "el.tagName.toLowerCase() !== 'span'"
            ) else field.type(message)

            submit = (page.query_selector(args.submit_selector)
                      if args.submit_selector else find_submit(field))
            if submit is None:
                skipped += 1
                continue

            submit.click()
            submitted += 1
            page.wait_for_timeout(int(args.wait * 1000))

        browser.close()

    return {
        "url": args.url or URL,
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