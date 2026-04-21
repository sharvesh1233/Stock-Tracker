# ============================================================
#  alerts.py — Telegram & Email alerts (both free)
# ============================================================
#
#  TELEGRAM SETUP (5 minutes, completely free):
#  1. Message @BotFather on Telegram → /newbot → copy the token
#  2. Start a chat with your new bot
#  3. Visit: https://api.telegram.org/bot<TOKEN>/getUpdates
#     Copy your "chat_id" from the response
#  4. Paste both into config.py
#
#  EMAIL SETUP (Gmail):
#  1. Enable 2FA on your Google account
#  2. Go to myaccount.google.com → Security → App Passwords
#  3. Create an app password → paste into config.py
# ============================================================

import smtplib
import requests
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import (
    TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID,
    EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECEIVER,
    ALERT_THRESHOLD_PCT
)

log = logging.getLogger(__name__)


# ── Telegram ─────────────────────────────────────────────────

def send_telegram(message: str) -> bool:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        log.info("Telegram not configured, skipping.")
        return False
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        resp = requests.post(url, json={
            "chat_id":    TELEGRAM_CHAT_ID,
            "text":       message,
            "parse_mode": "Markdown",
        }, timeout=10)
        return resp.status_code == 200
    except Exception as e:
        log.error(f"Telegram error: {e}")
        return False


# ── Email ────────────────────────────────────────────────────

def send_email(subject: str, body_html: str) -> bool:
    if not EMAIL_SENDER or not EMAIL_PASSWORD:
        log.info("Email not configured, skipping.")
        return False
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = EMAIL_SENDER
        msg["To"]      = EMAIL_RECEIVER
        msg.attach(MIMEText(body_html, "html"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.sendmail(EMAIL_SENDER, EMAIL_RECEIVER, msg.as_string())
        log.info("Email sent.")
        return True
    except Exception as e:
        log.error(f"Email error: {e}")
        return False


# ── Price move alerts ────────────────────────────────────────

def check_price_alerts(quotes: list[dict]):
    """Send alert if any stock moved more than ALERT_THRESHOLD_PCT."""
    alerts = []
    for q in quotes:
        chg = q.get("day_change_pct")
        if chg is None:
            continue
        if abs(chg) >= ALERT_THRESHOLD_PCT:
            direction = "▲" if chg > 0 else "▼"
            alerts.append(
                f"{direction} *{q['name']}* moved *{chg:+.2f}%* today\n"
                f"   Price: ₹{q['price']}  |  Vol: {q.get('volume', 'N/A'):,}"
            )

    if alerts:
        msg = "🔔 *Stock Alert — Price Move*\n\n" + "\n\n".join(alerts)
        send_telegram(msg)
        send_email(
            subject="Stock Alert: Price Move Detected",
            body_html=f"<pre>{msg.replace('*','')}</pre>"
        )
    else:
        log.info("No price alerts triggered.")


# ── Daily digest ─────────────────────────────────────────────

def send_daily_digest(quotes: list[dict], news: list[dict]):
    """Send a morning summary of all tracked stocks + top news."""
    lines = ["📊 *Daily Stock Digest*\n"]

    # Price table
    lines.append("*Prices*")
    for q in quotes:
        chg  = q.get("day_change_pct")
        icon = "🟢" if (chg or 0) >= 0 else "🔴"
        lines.append(
            f"{icon} {q['name']}: ₹{q.get('price')} "
            f"({chg:+.2f}%)" if chg is not None else f"  {q['name']}: ₹{q.get('price')}"
        )

    # Top 5 news
    if news:
        lines.append("\n*Top News*")
        for n in news[:5]:
            stocks_tag = ", ".join(n["stocks"])
            lines.append(f"• [{stocks_tag}] {n['headline']}\n  _{n['source']} · {n['published']}_")

    msg = "\n".join(lines)
    send_telegram(msg)

    # Richer HTML for email
    html = "<h2>Daily Stock Digest</h2><table border='1' cellpadding='6'>"
    html += "<tr><th>Stock</th><th>Price</th><th>Change</th><th>P/E</th><th>Market Cap (Cr)</th></tr>"
    for q in quotes:
        chg    = q.get("day_change_pct") or 0
        color  = "green" if chg >= 0 else "red"
        html  += (
            f"<tr><td>{q['name']}</td>"
            f"<td>₹{q.get('price')}</td>"
            f"<td style='color:{color}'>{chg:+.2f}%</td>"
            f"<td>{q.get('pe_ratio', '–')}</td>"
            f"<td>{q.get('market_cap_cr', '–')}</td></tr>"
        )
    html += "</table><h3>News</h3><ul>"
    for n in news[:8]:
        html += f"<li><b>[{', '.join(n['stocks'])}]</b> <a href='{n['link']}'>{n['headline']}</a><br><small>{n['source']} · {n['published']}</small></li>"
    html += "</ul>"

    send_email(subject="Daily Stock Digest", body_html=html)
