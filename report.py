# ============================================================
#  report.py — Generates a beautiful local HTML report
# ============================================================

import os
from datetime import datetime
from config import REPORT_DIR

os.makedirs(REPORT_DIR, exist_ok=True)


def generate_html_report(quotes: list[dict], news: list[dict], announcements: dict) -> str:
    today = datetime.now().strftime("%d %B %Y, %I:%M %p")
    fname = os.path.join(REPORT_DIR, f"report_{datetime.now().strftime('%Y%m%d')}.html")

    # Build stock cards
    stock_cards = ""
    for q in quotes:
        chg      = q.get("day_change_pct") or 0
        chg_col  = "#16a34a" if chg >= 0 else "#dc2626"
        chg_icon = "▲" if chg >= 0 else "▼"
        err      = q.get("error")

        if err:
            stock_cards += f'<div class="card error"><h3>{q["name"]}</h3><p>Error: {err}</p></div>'
            continue

        stock_cards += f"""
        <div class="card">
          <div class="card-header">
            <div>
              <h3>{q['name']}</h3>
              <span class="ticker">{q['ticker']}</span>
              <span class="sector">{q.get('sector','') or ''}</span>
            </div>
            <div class="price-block">
              <div class="price">₹{q.get('price', '–')}</div>
              <div class="change" style="color:{chg_col}">{chg_icon} {abs(chg):.2f}%</div>
            </div>
          </div>

          <div class="grid-4">
            <div class="metric"><label>Market Cap</label><span>₹{q.get('market_cap_cr','–')} Cr</span></div>
            <div class="metric"><label>52W High</label><span>₹{q.get('52w_high','–')}</span></div>
            <div class="metric"><label>52W Low</label><span>₹{q.get('52w_low','–')}</span></div>
            <div class="metric"><label>Volume</label><span>{(q.get('volume') or 0):,}</span></div>
          </div>

          <div class="divider"></div>
          <div class="section-label">Fundamentals</div>
          <div class="grid-4">
            <div class="metric"><label>P/E Ratio</label><span>{q.get('pe_ratio','–')}</span></div>
            <div class="metric"><label>P/B Ratio</label><span>{q.get('pb_ratio','–')}</span></div>
            <div class="metric"><label>EPS</label><span>₹{q.get('eps','–')}</span></div>
            <div class="metric"><label>ROE</label><span>{q.get('roe','–')}%</span></div>
            <div class="metric"><label>Div Yield</label><span>{q.get('dividend_yield','–')}%</span></div>
            <div class="metric"><label>Debt/Equity</label><span>{q.get('debt_to_equity','–')}</span></div>
            <div class="metric"><label>Net Profit</label><span>₹{q.get('net_profit_cr','–')} Cr</span></div>
            <div class="metric"><label>Revenue</label><span>₹{q.get('revenue_cr','–')} Cr</span></div>
          </div>

          {"".join([
              f'<div class="announcement"><b>📢 {a["date"]}</b> — {a["subject"]}</div>'
              for a in announcements.get(q['name'], [])[:3]
          ])}
        </div>
        """

    # Build news section
    news_html = ""
    for n in news:
        stocks_tag = " ".join([f'<span class="badge">{s}</span>' for s in n["stocks"]])
        news_html += f"""
        <div class="news-item">
          <div class="news-meta">{stocks_tag} <span class="news-source">{n['source']}</span> · {n['published']}</div>
          <a class="news-title" href="{n['link']}" target="_blank">{n['headline']}</a>
          <p class="news-summary">{n['summary']}</p>
        </div>
        """

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Stock Tracker — {today}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         background: #f4f4f5; color: #18181b; font-size: 14px; line-height: 1.5; }}
  .header {{ background: #18181b; color: white; padding: 20px 32px;
             display: flex; justify-content: space-between; align-items: center; }}
  .header h1 {{ font-size: 20px; font-weight: 600; }}
  .header .date {{ color: #a1a1aa; font-size: 13px; }}
  .container {{ max-width: 1100px; margin: 0 auto; padding: 24px 16px; }}
  .section-title {{ font-size: 16px; font-weight: 600; margin: 28px 0 14px;
                    color: #3f3f46; border-left: 3px solid #6366f1; padding-left: 10px; }}
  .card {{ background: white; border-radius: 12px; padding: 20px 24px;
           margin-bottom: 16px; border: 1px solid #e4e4e7; }}
  .card.error {{ border-color: #fca5a5; background: #fef2f2; }}
  .card-header {{ display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 16px; }}
  h3 {{ font-size: 17px; font-weight: 600; margin-bottom: 2px; }}
  .ticker {{ background: #f4f4f5; color: #52525b; font-size: 11px;
             padding: 2px 8px; border-radius: 4px; margin-right: 6px; }}
  .sector {{ color: #71717a; font-size: 12px; }}
  .price {{ font-size: 24px; font-weight: 700; text-align: right; }}
  .change {{ font-size: 14px; font-weight: 500; text-align: right; margin-top: 2px; }}
  .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 12px 0; }}
  .metric label {{ display: block; color: #71717a; font-size: 11px; margin-bottom: 2px; text-transform: uppercase; letter-spacing: 0.03em; }}
  .metric span {{ font-size: 14px; font-weight: 500; }}
  .divider {{ border-top: 1px solid #f4f4f5; margin: 14px 0; }}
  .section-label {{ font-size: 11px; font-weight: 600; color: #6366f1;
                    text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 8px; }}
  .announcement {{ background: #fafafa; border-left: 3px solid #f59e0b;
                   padding: 8px 12px; margin-top: 10px; border-radius: 0 6px 6px 0; font-size: 13px; }}
  .news-item {{ background: white; border-radius: 10px; padding: 16px 20px;
                margin-bottom: 10px; border: 1px solid #e4e4e7; }}
  .news-meta {{ margin-bottom: 6px; }}
  .badge {{ background: #eef2ff; color: #4f46e5; font-size: 11px; font-weight: 600;
            padding: 2px 8px; border-radius: 4px; margin-right: 4px; }}
  .news-source {{ color: #71717a; font-size: 12px; }}
  .news-title {{ color: #18181b; font-weight: 500; text-decoration: none; font-size: 14px; }}
  .news-title:hover {{ color: #6366f1; text-decoration: underline; }}
  .news-summary {{ color: #52525b; font-size: 13px; margin-top: 6px; }}
  @media (max-width: 640px) {{ .grid-4 {{ grid-template-columns: repeat(2, 1fr); }} }}
</style>
</head>
<body>
<div class="header">
  <h1>📈 Personal Stock Tracker</h1>
  <span class="date">Generated: {today}</span>
</div>
<div class="container">
  <div class="section-title">Watchlist</div>
  {stock_cards}
  <div class="section-title">News ({len(news)} articles)</div>
  {news_html if news_html else '<p style="color:#71717a">No relevant news found for this period.</p>'}
</div>
</body>
</html>"""

    with open(fname, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"\n✅ Report saved: {fname}")
    return fname
