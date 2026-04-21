# ============================================================
#  fetcher.py — Pulls prices, fundamentals & news (all free)
# ============================================================

import yfinance as yf
import feedparser
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import pandas as pd
import time
import logging
from config import STOCKS, RSS_FEEDS, NEWS_LOOKBACK_DAYS, SCREENER_SLUGS

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (personal stock tracker, educational use)"
}


# ── 1. PRICE & FUNDAMENTALS via yfinance ────────────────────

def fetch_quote(name: str, ticker: str) -> dict:
    """Fetch price snapshot + key fundamentals for one stock."""
    log.info(f"Fetching quote: {name} ({ticker})")
    try:
        tk = yf.Ticker(ticker)
        info = tk.info

        # 52-week high/low
        hist = tk.history(period="1y")
        high_52w = round(hist["High"].max(), 2) if not hist.empty else None
        low_52w  = round(hist["Low"].min(), 2)  if not hist.empty else None

        # Today's change
        prev_close = info.get("previousClose") or info.get("regularMarketPreviousClose")
        curr_price = info.get("currentPrice") or info.get("regularMarketPrice")
        day_chg_pct = None
        if prev_close and curr_price:
            day_chg_pct = round((curr_price - prev_close) / prev_close * 100, 2)

        return {
            "name":              name,
            "ticker":            ticker,
            "price":             curr_price,
            "prev_close":        prev_close,
            "day_change_pct":    day_chg_pct,
            "open":              info.get("open"),
            "day_high":          info.get("dayHigh"),
            "day_low":           info.get("dayLow"),
            "volume":            info.get("volume"),
            "avg_volume":        info.get("averageVolume"),
            "market_cap_cr":     round(info.get("marketCap", 0) / 1e7, 2),  # in Crores
            "52w_high":          high_52w,
            "52w_low":           low_52w,
            # Fundamentals
            "pe_ratio":          info.get("trailingPE"),
            "pb_ratio":          info.get("priceToBook"),
            "eps":               info.get("trailingEps"),
            "roe":               round(info.get("returnOnEquity", 0) * 100, 2) if info.get("returnOnEquity") else None,
            "debt_to_equity":    info.get("debtToEquity"),
            "dividend_yield":    round(info.get("dividendYield", 0) * 100, 2) if info.get("dividendYield") else None,
            "book_value":        info.get("bookValue"),
            "revenue_cr":        round(info.get("totalRevenue", 0) / 1e7, 2) if info.get("totalRevenue") else None,
            "net_profit_cr":     round(info.get("netIncomeToCommon", 0) / 1e7, 2) if info.get("netIncomeToCommon") else None,
            "profit_margin_pct": round(info.get("profitMargins", 0) * 100, 2) if info.get("profitMargins") else None,
            "sector":            info.get("sector"),
            "industry":          info.get("industry"),
            "fetched_at":        datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
    except Exception as e:
        log.error(f"Error fetching {ticker}: {e}")
        return {"name": name, "ticker": ticker, "error": str(e)}


def fetch_all_quotes() -> list[dict]:
    results = []
    for name, ticker in STOCKS.items():
        results.append(fetch_quote(name, ticker))
        time.sleep(1)   # be polite to yfinance
    return results


# ── 2. HISTORICAL PRICES ─────────────────────────────────────

def fetch_history(ticker: str, period: str = "6mo") -> pd.DataFrame:
    """Returns OHLCV DataFrame. period: 1mo, 3mo, 6mo, 1y, 2y, 5y"""
    tk = yf.Ticker(ticker)
    df = tk.history(period=period)
    df.index = df.index.tz_localize(None)
    return df[["Open", "High", "Low", "Close", "Volume"]]


# ── 3. QUARTERLY RESULTS via yfinance ────────────────────────

def fetch_financials(ticker: str) -> dict:
    """Income statement, balance sheet, cashflow — last 4 quarters."""
    log.info(f"Fetching financials: {ticker}")
    tk = yf.Ticker(ticker)
    try:
        return {
            "income_stmt":  tk.quarterly_income_stmt,
            "balance_sheet": tk.quarterly_balance_sheet,
            "cashflow":     tk.quarterly_cashflow,
        }
    except Exception as e:
        log.error(f"Financials error {ticker}: {e}")
        return {}


# ── 4. EARNINGS CALENDAR ─────────────────────────────────────

def fetch_earnings_dates(ticker: str) -> pd.DataFrame | None:
    """Upcoming earnings dates."""
    try:
        tk = yf.Ticker(ticker)
        cal = tk.calendar
        return cal
    except Exception as e:
        log.error(f"Earnings calendar error {ticker}: {e}")
        return None


# ── 5. NEWS via RSS (no API key needed) ──────────────────────

def fetch_news_rss() -> list[dict]:
    """
    Pull headlines from Indian finance RSS feeds.
    Filters for articles mentioning any stock in your watchlist.
    """
    log.info("Fetching news from RSS feeds...")
    cutoff = datetime.now() - timedelta(days=NEWS_LOOKBACK_DAYS)
    keywords = list(STOCKS.keys())   # ["ITC", "IDFC First Bank", ...]
    articles = []

    for url in RSS_FEEDS:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries:
                title   = entry.get("title", "")
                summary = entry.get("summary", "")
                link    = entry.get("link", "")

                # Parse publish date
                pub = entry.get("published_parsed")
                if pub:
                    pub_dt = datetime(*pub[:6])
                    if pub_dt < cutoff:
                        continue
                    pub_str = pub_dt.strftime("%d %b %Y %H:%M")
                else:
                    pub_str = "Unknown date"

                # Check if any watched stock is mentioned
                matched = [k for k in keywords if k.lower() in title.lower() or k.lower() in summary.lower()]
                if matched:
                    articles.append({
                        "stocks":    matched,
                        "headline":  title,
                        "summary":   BeautifulSoup(summary, "html.parser").get_text()[:300],
                        "published": pub_str,
                        "source":    feed.feed.get("title", url),
                        "link":      link,
                    })
        except Exception as e:
            log.error(f"RSS error ({url}): {e}")

    # Deduplicate by headline
    seen = set()
    unique = []
    for a in articles:
        if a["headline"] not in seen:
            seen.add(a["headline"])
            unique.append(a)

    log.info(f"Found {len(unique)} relevant news articles")
    return sorted(unique, key=lambda x: x["published"], reverse=True)


# ── 6. FUNDAMENTALS from Screener.in ─────────────────────────

def fetch_screener(stock_name: str) -> dict:
    """
    Scrape key ratios from Screener.in for deeper fundamental data.
    Returns a dict of ratios (P/E, ROE, ROCE, promoter holding, etc.)
    """
    slug = SCREENER_SLUGS.get(stock_name)
    if not slug:
        return {}

    url = f"https://www.screener.in/company/{slug}/consolidated/"
    log.info(f"Fetching Screener.in: {url}")
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")

        ratios = {}
        # Screener shows key ratios in a #top-ratios section
        top_ratios = soup.select("#top-ratios li")
        for li in top_ratios:
            name_el  = li.select_one(".name")
            value_el = li.select_one(".value, .nowrap")
            if name_el and value_el:
                ratios[name_el.get_text(strip=True)] = value_el.get_text(strip=True)

        # Promoter holding from shareholding table
        holding_rows = soup.select(".shareholding-table tr")
        for row in holding_rows:
            cols = row.select("td")
            if cols and "Promoter" in cols[0].get_text():
                ratios["Promoter Holding"] = cols[-1].get_text(strip=True)
                break

        return ratios
    except Exception as e:
        log.error(f"Screener error ({stock_name}): {e}")
        return {}


# ── 7. NSE ANNOUNCEMENTS ─────────────────────────────────────

def fetch_nse_announcements(symbol: str) -> list[dict]:
    """
    Fetch recent corporate announcements from NSE for a symbol.
    symbol: plain NSE symbol e.g. 'ITC', 'IDFCFIRSTB'
    """
    url = f"https://www.nseindia.com/api/corp-info?symbol={symbol}&corpType=announcements&market=equities"
    log.info(f"Fetching NSE announcements: {symbol}")
    try:
        session = requests.Session()
        # NSE requires a prior visit to set cookies
        session.get("https://www.nseindia.com", headers=HEADERS, timeout=10)
        time.sleep(1)
        resp = session.get(url, headers=HEADERS, timeout=10)
        data = resp.json()
        announcements = data.get("data", [])[:10]  # last 10
        return [
            {
                "date":    a.get("an_dt", ""),
                "subject": a.get("subject", ""),
                "desc":    a.get("desc", "")[:200],
            }
            for a in announcements
        ]
    except Exception as e:
        log.error(f"NSE announcement error ({symbol}): {e}")
        return []


if __name__ == "__main__":
    # Quick test
    quotes = fetch_all_quotes()
    for q in quotes:
        print(f"\n{'='*50}")
        print(f"{q['name']} ({q['ticker']})")
        print(f"  Price:      ₹{q.get('price')}  ({q.get('day_change_pct')}%)")
        print(f"  Market Cap: ₹{q.get('market_cap_cr')} Cr")
        print(f"  P/E:        {q.get('pe_ratio')}")
        print(f"  ROE:        {q.get('roe')}%")
        print(f"  Div Yield:  {q.get('dividend_yield')}%")

    news = fetch_news_rss()
    print(f"\n── NEWS ({len(news)} articles) ──")
    for n in news[:5]:
        print(f"  [{', '.join(n['stocks'])}] {n['headline']}")
        print(f"  {n['source']} · {n['published']}")
