import logging
import yfinance as yf
import pandas as pd
from typing import Optional

logger = logging.getLogger(__name__)


def fetch_historical_data(
    symbol: str,
    start_date: str,
    end_date: str,
    interval: str = "1d",
) -> Optional[pd.DataFrame]:
    try:
        ticker = yf.Ticker(symbol)
        df = ticker.history(start=start_date, end=end_date, interval=interval)
        if df.empty:
            logger.warning("No historical data returned for %s [%s -> %s]", symbol, start_date, end_date)
            return None
        df.columns = [c.lower().replace(" ", "_") for c in df.columns]
        return df
    except yf.YFRateLimitError:
        logger.error("Rate limit hit fetching historical data for %s", symbol)
        raise
    except yf.YFInvalidSymbolError:
        logger.error("Invalid symbol: %s", symbol)
        raise
    except Exception as e:
        logger.exception("Unexpected error fetching historical data for %s: %s", symbol, e)
        return None


def fetch_latest_price(symbol: str) -> Optional[float]:
    try:
        ticker = yf.Ticker(symbol)
        data = ticker.history(period="1d", interval="1m")
        if data.empty:
            logger.warning("No latest price data for %s", symbol)
            return None
        return float(data["Close"].iloc[-1])
    except yf.YFRateLimitError:
        logger.error("Rate limit hit fetching latest price for %s", symbol)
        raise
    except Exception as e:
        logger.exception("Unexpected error fetching latest price for %s: %s", symbol, e)
        return None


def fetch_intraday_data(symbol: str, period: str = "5d", interval: str = "15m") -> Optional[pd.DataFrame]:
    try:
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=interval)
        if df.empty:
            logger.warning("No intraday data for %s [period=%s, interval=%s]", symbol, period, interval)
            return None
        df.columns = [c.lower().replace(" ", "_") for c in df.columns]
        return df
    except yf.YFRateLimitError:
        logger.error("Rate limit hit fetching intraday data for %s", symbol)
        raise
    except Exception as e:
        logger.exception("Unexpected error fetching intraday data for %s: %s", symbol, e)
        return None
