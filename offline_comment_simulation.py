#!/usr/bin/env python3
"""Offline comment simulation using a fixed, entirely synthetic dataset."""

import argparse
import json
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class MockPost:
    post_id: str
    title: str


MOCK_POSTS = (
    MockPost("mock-001", "Sample announcement"),
    MockPost("mock-002", "Sample progress update"),
    MockPost("mock-003", "Sample discussion"),
    MockPost("mock-004", "Sample release notes"),
    MockPost("mock-005", "Sample community update"),
)


@dataclass(frozen=True)
class SimulatedResult:
    post_id: str
    title: str
    message: str
    status: str = "simulated"


def simulate(message: str) -> list[SimulatedResult]:
    """Create in-memory records for the fixed mock posts only."""
    message = message.strip()
    if not message:
        raise ValueError("Message cannot be blank.")

    return [
        SimulatedResult(post.post_id, post.title, message)
        for post in MOCK_POSTS
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--message", help="Text to use in the offline simulation")
    args = parser.parse_args()
    try:
        message = args.message if args.message is not None else input("Test message: ")
        results = simulate(message)
    except (ValueError, EOFError) as exc:
        parser.error(str(exc) or "No message supplied.")

    print(json.dumps({
        "mode": "offline_simulation",
        "mock_post_count": len(results),
        "actual_comments_submitted": 0,
        "results": [asdict(result) for result in results],
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
