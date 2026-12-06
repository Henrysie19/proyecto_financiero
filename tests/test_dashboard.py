import unittest
from datetime import date
from unittest.mock import MagicMock, patch

import pandas as pd

from src.dashboard_data import fetch_ticker_histories, fetch_ticker_history, fetch_tickers


class DashboardDataTests(unittest.TestCase):
    @patch("src.dashboard_data.psycopg2.connect")
    def test_fetches_tickers_and_closes_connection(self, connect):
        cursor = MagicMock()
        cursor.fetchall.return_value = [("AAPL",), ("SPY",)]
        connection = MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor
        connect.return_value = connection

        tickers = fetch_tickers({"dbname": "test"})

        self.assertEqual(tickers, ["AAPL", "SPY"])
        connection.close.assert_called_once_with()

    @patch("src.dashboard_data.psycopg2.connect")
    def test_fetches_ordered_ticker_history_and_closes_connection(self, connect):
        cursor = MagicMock()
        cursor.fetchall.return_value = [(date(2025, 1, 1), 100, None, None, None, "insufficient_history")]
        connection = MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor
        connect.return_value = connection

        history = fetch_ticker_history({"dbname": "test"}, "spy")

        self.assertEqual(history.columns.tolist(), ["date", "close", "moving_average", "rolling_std", "z_score", "signal"])
        self.assertEqual(history.iloc[0]["close"], 100)
        self.assertEqual(history.iloc[0]["date"], date(2025, 1, 1))
        self.assertTrue(pd.api.types.is_numeric_dtype(history["close"]))
        self.assertEqual(cursor.execute.call_args.args[1], ("SPY",))
        connection.close.assert_called_once_with()

    @patch("src.dashboard_data.psycopg2.connect")
    def test_fetches_multiple_ticker_histories_in_one_query(self, connect):
        cursor = MagicMock()
        cursor.fetchall.return_value = [
            ("AAPL", date(2025, 1, 1), 100, None, None, None, "insufficient_history"),
            ("SPY", date(2025, 1, 1), 200, None, None, None, "insufficient_history"),
        ]
        connection = MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor
        connect.return_value = connection

        histories = fetch_ticker_histories({"dbname": "test"}, ["aapl", "spy"])

        self.assertEqual(list(histories), ["AAPL", "SPY"])
        self.assertEqual(histories["AAPL"].iloc[0]["close"], 100)
        self.assertEqual(histories["SPY"].iloc[0]["close"], 200)
        self.assertEqual(cursor.execute.call_args.args[1], (["AAPL", "SPY"],))
        connection.close.assert_called_once_with()

    @patch("src.dashboard_data.psycopg2.connect")
    def test_empty_ticker_list_does_not_open_connection(self, connect):
        self.assertEqual(fetch_ticker_histories({"dbname": "test"}, []), {})
        connect.assert_not_called()

    def test_rejects_blank_ticker(self):
        with self.assertRaises(ValueError):
            fetch_ticker_history({}, " ")

    def test_rejects_blank_ticker_in_multiple_ticker_request(self):
        with self.assertRaises(ValueError):
            fetch_ticker_histories({}, ["AAPL", " "])


if __name__ == "__main__":
    unittest.main()
