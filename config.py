# ============================================================
#  config.py — Edit this file to customize your tracker
# ============================================================

# Your watchlist — NSE tickers (add .NS), BSE use .BO
STOCKS = {
    "ITC":            "ITC.NS",
    "IDFC First Bank": "IDFCFIRSTB.NS",
    # Add more below:
    # "Reliance":     "RELIANCE.NS",
    # "Infosys":      "INFY.NS",
    # "HDFC Bank":    "HDFCBANK.NS",
    # "Tata Motors":  "TATAMOTORS.NS",
}

# ── Alerts ──────────────────────────────────────────────────
# Price move alert threshold (e.g. 3 = alert if stock moves ±3% in a day)
ALERT_THRESHOLD_PCT = 3.0

# Telegram alerts (free) — set these after creating your bot
# Leave empty strings to skip Telegram
TELEGRAM_BOT_TOKEN = ""        # e.g. "123456:ABC-DEF..."
TELEGRAM_CHAT_ID   = ""        # e.g. "987654321"

# Email alerts (Gmail SMTP) — optional alternative to Telegram
EMAIL_SENDER   = ""            # your Gmail address
EMAIL_PASSWORD = ""            # Gmail app password (not your login password)
EMAIL_RECEIVER = ""            # where to send alerts

# ── Data sources ────────────────────────────────────────────
# RSS feeds for Indian financial news (no API key needed)
RSS_FEEDS = [
    "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",   # ET Markets
    "https://www.moneycontrol.com/rss/MCtopnews.xml",                         # Moneycontrol
    "https://www.business-standard.com/rss/markets-106.rss",                  # Business Standard
    "https://feeds.feedburner.com/ndtvprofit-latest",                         # NDTV Profit
]

# How many days of news to show in report
NEWS_LOOKBACK_DAYS = 7

# ── Screener.in ─────────────────────────────────────────────
# Maps your stock name to its Screener.in URL slug
SCREENER_SLUGS = {
    "ITC":             "ITC",
    "IDFC First Bank": "IDFC-FIRST-BANK",
    # "Reliance":      "RELIANCE",
    # "Infosys":       "INFOSYS",
}

# ── Output ──────────────────────────────────────────────────
# Google Sheets — fill in after setting up service account
GOOGLE_SHEET_ID = ""           # from the sheet URL

# Local report folder
REPORT_DIR = "reports"
