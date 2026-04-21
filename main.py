# ============================================================
#  main.py — Run this daily (or via GitHub Actions cron)
# ============================================================
#
#  Usage:
#    python main.py              # full run (prices + news + alerts + report)
#    python main.py --report     # generate HTML report only
#    python main.py --alert      # price alerts only
#    python main.py --news       # news only
# ============================================================

import argparse
import logging
from fetcher import fetch_all_quotes, fetch_news_rss, fetch_screener, fetch_nse_announcements
from alerts  import check_price_alerts, send_daily_digest
from sheets  import push_prices, push_news, push_announcements
from report  import generate_html_report
from config  import STOCKS, SCREENER_SLUGS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler("logs/tracker.log"),
        logging.StreamHandler(),
    ]
)
log = logging.getLogger(__name__)


def run(mode: str = "full"):
    log.info(f"=== Stock Tracker started | mode={mode} ===")

    # ── 1. Fetch prices & fundamentals ──────────────────────
    if mode in ("full", "alert", "report"):
        log.info("Fetching quotes...")
        quotes = fetch_all_quotes()
    else:
        quotes = []

    # ── 2. Fetch news ────────────────────────────────────────
    if mode in ("full", "news", "report"):
        log.info("Fetching news...")
        news = fetch_news_rss()
    else:
        news = []

    # ── 3. NSE announcements ─────────────────────────────────
    announcements = {}
    if mode == "full":
        log.info("Fetching NSE announcements...")
        nse_symbols = {
            "ITC":             "ITC",
            "IDFC First Bank": "IDFCFIRSTB",
            # Add yours here
        }
        for name, sym in nse_symbols.items():
            announcements[name] = fetch_nse_announcements(sym)

    # ── 4. Screener.in deep fundamentals ─────────────────────
    screener_data = {}
    if mode == "full":
        log.info("Fetching Screener.in data...")
        for name in SCREENER_SLUGS:
            data = fetch_screener(name)
            if data:
                screener_data[name] = data
                log.info(f"  {name}: {data}")

    # ── 5. Push to Google Sheets ─────────────────────────────
    if mode in ("full", "report") and quotes:
        push_prices(quotes)
        push_news(news)
        if announcements:
            push_announcements(announcements)

    # ── 6. Send alerts ───────────────────────────────────────
    if mode in ("full", "alert") and quotes:
        check_price_alerts(quotes)

    # ── 7. Daily digest ──────────────────────────────────────
    if mode == "full":
        send_daily_digest(quotes, news)

    # ── 8. Generate HTML report ──────────────────────────────
    if mode in ("full", "report"):
        report_path = generate_html_report(quotes, news, announcements)
        log.info(f"Report: {report_path}")

    log.info("=== Done ===")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Indian Stock Tracker")
    parser.add_argument("--mode", default="full",
                        choices=["full", "alert", "news", "report"],
                        help="What to run")
    args = parser.parse_args()
    run(mode=args.mode)
