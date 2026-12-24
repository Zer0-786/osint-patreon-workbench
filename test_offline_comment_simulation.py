import unittest
from unittest.mock import patch

from offline_comment_simulation import MOCK_POSTS, simulate


class OfflineSimulationTests(unittest.TestCase):
    def test_one_record_per_synthetic_post(self):
        results = simulate("Example academic test message")
        self.assertEqual(len(results), len(MOCK_POSTS))
        self.assertEqual(
            [result.post_id for result in results],
            [post.post_id for post in MOCK_POSTS],
        )
        self.assertTrue(all(result.status == "simulated" for result in results))

    def test_message_preserved(self):
        message = "First line\nSecond line"
        results = simulate(message)
        self.assertTrue(all(result.message == message for result in results))

    def test_empty_message_rejected(self):
        with self.assertRaises(ValueError):
            simulate("  ")

    def test_no_network_connection(self):
        with patch("socket.socket", side_effect=AssertionError("Network forbidden")), \
             patch("socket.create_connection", side_effect=AssertionError("Network forbidden")):
            results = simulate("Offline test")
        self.assertTrue(all(result.post_id.startswith("mock-") for result in results))


if __name__ == "__main__":
    unittest.main()
