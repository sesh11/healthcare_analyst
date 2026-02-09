"""Collect daily stock market data for tracked healthcare tickers."""

import logging
import sqlite3
from datetime import datetime

from collectors.base_collector import BaseCollector
from config.watchlist import ALL_TICKERS
from storage.database import get_connection, init_db

logger = logging.getLogger(__name__)


class MarketCollector(BaseCollector):
    """Collects daily stock prices via yfinance for tracked tickers."""

    name = "market"

    def collect(self) -> int:
        """Fetch latest market data for all public tickers."""
        try:
            import yfinance as yf
        except ImportError:
            logger.error("yfinance not installed. Run: pip install yfinance")
            return 0

        init_db()
        conn = get_connection()
        new_count = 0

        try:
            # Fetch all tickers in a single batch (yfinance supports this)
            tickers_str = " ".join(ALL_TICKERS)
            logger.info("Fetching market data for %d tickers", len(ALL_TICKERS))

            data = yf.download(tickers_str, period="5d", group_by="ticker", progress=False)

            if data.empty:
                logger.warning("No market data returned")
                return 0

            for ticker in ALL_TICKERS:
                try:
                    if len(ALL_TICKERS) == 1:
                        ticker_data = data
                    else:
                        ticker_data = data[ticker] if ticker in data.columns.get_level_values(0) else None

                    if ticker_data is None or ticker_data.empty:
                        self.stats["skipped"] += 1
                        continue

                    # Drop rows where all OHLCV are NaN
                    ticker_data = ticker_data.dropna(how="all")

                    for date_idx, row in ticker_data.iterrows():
                        date_str = date_idx.strftime("%Y-%m-%d")
                        open_price = float(row.get("Open", 0) or 0)
                        close_price = float(row.get("Close", 0) or 0)
                        high = float(row.get("High", 0) or 0)
                        low = float(row.get("Low", 0) or 0)
                        volume = int(row.get("Volume", 0) or 0)

                        change_pct = 0.0
                        if open_price > 0:
                            change_pct = round(((close_price - open_price) / open_price) * 100, 2)

                        try:
                            conn.execute(
                                """INSERT INTO market_data
                                   (ticker, date, open, high, low, close, volume, change_pct)
                                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                                (ticker, date_str, open_price, high, low, close_price, volume, change_pct),
                            )
                            new_count += 1
                        except sqlite3.IntegrityError:
                            self.stats["skipped"] += 1

                except Exception:
                    self.stats["errors"] += 1
                    logger.exception("Error processing ticker %s", ticker)

            conn.commit()
        finally:
            conn.close()

        return new_count
