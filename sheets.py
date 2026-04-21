# ============================================================
#  sheets.py — Push data to Google Sheets (free)
# ============================================================
#
#  SETUP (one-time, ~10 minutes):
#  1. Go to console.cloud.google.com → New Project
#  2. Enable "Google Sheets API" and "Google Drive API"
#  3. Create a Service Account → download JSON key
#  4. Save the JSON file as "service_account.json" in this folder
#  5. Create a Google Sheet → copy its ID from the URL
#  6. Share the sheet with the service account email (as Editor)
#  7. Paste the Sheet ID into config.py → GOOGLE_SHEET_ID
# ============================================================

import gspread
import pandas as pd
from datetime import datetime
import logging
from config import GOOGLE_SHEET_ID

log = logging.getLogger(__name__)

SERVICE_ACCOUNT_FILE = "service_account.json"

SHEET_TABS = {
    "Prices":       "price data updated daily",
    "Fundamentals": "P/E, ROE, margins, etc.",
    "News":         "recent news by stock",
    "Announcements":"NSE corporate announcements",
}


def get_client():
    import gspread
    from google.oauth2.service_account import Credentials
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    creds  = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=scopes)
    return gspread.authorize(creds)


def ensure_tabs(sheet):
    """Create worksheet tabs if they don't exist."""
    existing = [ws.title for ws in sheet.worksheets()]
    for tab in SHEET_TABS:
        if tab not in existing:
            sheet.add_worksheet(title=tab, rows=500, cols=30)
            log.info(f"Created tab: {tab}")


def push_prices(quotes: list[dict]):
    if not GOOGLE_SHEET_ID:
        log.info("Google Sheet ID not set, skipping.")
        return
    try:
        gc     = get_client()
        sheet  = gc.open_by_key(GOOGLE_SHEET_ID)
        ensure_tabs(sheet)
        ws     = sheet.worksheet("Prices")

        headers = [
            "Date", "Stock", "Ticker", "Price (₹)", "Change (%)",
            "Day High", "Day Low", "Volume", "52W High", "52W Low",
            "Market Cap (Cr)", "P/E", "P/B", "EPS", "ROE (%)",
            "Div Yield (%)", "Debt/Equity", "Profit Margin (%)"
        ]

        today = datetime.now().strftime("%Y-%m-%d")
        rows  = [headers]
        for q in quotes:
            rows.append([
                today,
                q.get("name"),
                q.get("ticker"),
                q.get("price"),
                q.get("day_change_pct"),
                q.get("day_high"),
                q.get("day_low"),
                q.get("volume"),
                q.get("52w_high"),
                q.get("52w_low"),
                q.get("market_cap_cr"),
                q.get("pe_ratio"),
                q.get("pb_ratio"),
                q.get("eps"),
                q.get("roe"),
                q.get("dividend_yield"),
                q.get("debt_to_equity"),
                q.get("profit_margin_pct"),
            ])

        # Append rows (keep history)
        if ws.row_count < 2 or ws.cell(1, 1).value != "Date":
            ws.clear()
            ws.append_rows(rows)
        else:
            ws.append_rows(rows[1:])  # skip header if already exists

        log.info(f"Pushed {len(quotes)} price rows to Sheets.")
    except Exception as e:
        log.error(f"Sheets push error (prices): {e}")


def push_news(news: list[dict]):
    if not GOOGLE_SHEET_ID:
        return
    try:
        gc    = get_client()
        sheet = gc.open_by_key(GOOGLE_SHEET_ID)
        ws    = sheet.worksheet("News")

        headers = ["Published", "Stocks", "Headline", "Summary", "Source", "Link"]
        rows = [headers] + [
            [
                n["published"],
                ", ".join(n["stocks"]),
                n["headline"],
                n["summary"],
                n["source"],
                n["link"],
            ]
            for n in news
        ]
        ws.clear()
        ws.append_rows(rows)
        log.info(f"Pushed {len(news)} news rows to Sheets.")
    except Exception as e:
        log.error(f"Sheets push error (news): {e}")


def push_announcements(all_announcements: dict):
    """all_announcements: {stock_name: [announcements]}"""
    if not GOOGLE_SHEET_ID:
        return
    try:
        gc    = get_client()
        sheet = gc.open_by_key(GOOGLE_SHEET_ID)
        ws    = sheet.worksheet("Announcements")

        headers = ["Stock", "Date", "Subject", "Description"]
        rows = [headers]
        for stock, anns in all_announcements.items():
            for a in anns:
                rows.append([stock, a["date"], a["subject"], a["desc"]])

        ws.clear()
        ws.append_rows(rows)
        log.info("Pushed announcements to Sheets.")
    except Exception as e:
        log.error(f"Sheets push error (announcements): {e}")
