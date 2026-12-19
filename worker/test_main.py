import os
import unittest
from datetime import timezone
from unittest.mock import MagicMock, patch

import psycopg2

from main import main, process_click


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.queue = MagicMock()
        self.conn = MagicMock()
        self.cursor = self.conn.cursor.return_value.__enter__.return_value

    def test_empty_queue_skips_database(self):
        self.queue.brpop.return_value = None
        process_click(self.queue, self.conn)
        self.queue.brpop.assert_called_once_with("clicks", timeout=5)
        self.conn.cursor.assert_not_called()

    def test_click_uses_utc_and_finishes_transaction(self):
        self.queue.brpop.return_value = (b"clicks", b"abc123")
        process_click(self.queue, self.conn)
        self.cursor.execute.assert_called_once()
        statement, (code, timestamp) = self.cursor.execute.call_args.args
        self.assertIn("INSERT INTO clicks", statement)
        self.assertEqual(code, "abc123")
        self.assertEqual(timestamp.tzinfo, timezone.utc)
        self.conn.__exit__.assert_called_once_with(None, None, None)

    def test_failed_insert_exits_transaction_with_error(self):
        self.queue.brpop.return_value = (b"clicks", b"abc123")
        self.cursor.execute.side_effect = psycopg2.IntegrityError("unknown code")
        with self.assertRaises(psycopg2.IntegrityError):
            process_click(self.queue, self.conn)
        self.assertIs(self.conn.__exit__.call_args.args[0], psycopg2.IntegrityError)

    def test_missing_settings_stop_before_connecting(self):
        with patch.dict(os.environ, {}, clear=True), self.assertLogs("main", "ERROR"):
            self.assertEqual(main(), 1)
