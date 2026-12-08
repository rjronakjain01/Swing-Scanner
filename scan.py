import re, os, html, requests
from datetime import datetime, timezone, timedelta
from bs4 import BeautifulSoup

BASE = "https://getmarketstrength.com/"
MAIN = "relative-strength-leaders-today"
BONUS = {
    "vcp-stocks-today": ("VCP", 3),
    "darvas-box-stocks-today": ("Darvas", 2),
    "pocket-pivot-stocks-today": ("Pocket pivot", 2),
    "stocks-near-52-week-high-today": ("Near high", 1),
    "stage-2-stocks-today": ("Stage 2", 1),
}
HEADERS = {"User-Agent": "Mozilla/5.0 (personal swing scanner)"}


def pct(s):
    m = re.search(r"-?\d+(\.\d+)?", s.replace("+", ""))
    return float(m.group()) if m else None


def get_rows(slug):
    page = requests.get(BASE + slug, headers=HEADERS, timeout=30).text
    table = BeautifulSoup(page, "html.parser").find("table")
    rows = []
    if not table:
        return rows
    for tr in table.find_all("tr")[1:]:
        tds = tr.find_all("td")
        if len(tds) < 2:
            continue
        strong = tds[1].find("strong")
        name = strong.get_text(strip=True) if strong else tds[1].get_text(strip=True)
        symbol = tds[1].get_text(strip=True).replace(name, "").strip() or name
        rows.append((symbol, name, [t.get_text(strip=True) for t in tds]))
    return rows


def main():
    picks = {}
    for symbol, name, c in get_rows(MAIN):
        try:
            rs, hi, m1, m3 = int(c[3]), pct(c[4]), pct(c[5]), pct(c[6])
        except (ValueError, IndexError):
            continue
        if rs >= 95 and hi is not None and hi >= -5 and m1 > 0 and m3 > 0:
            picks[symbol] = dict(name=name, sector=c[2], rs=rs, hi=hi, m1=m1, m3=m3,
                                 score=rs / 10 - abs(hi) / 2, tags=[])
    for slug, (label, pts) in BONUS.items():
        try:
            for symbol, _, _ in get_rows(slug):
                if symbol in picks:
                    picks[symbol]["score"] += pts
                    picks[symbol]["tags"].append(label)
        except Exception as e:
            print("skip", slug, e)

    top = sorted(picks.items(), key=lambda kv: kv[1]["score"], reverse=True)[:20]
    ist = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %I:%M %p IST")

    rows_html = ""
    for i, (sym, p) in enumerate(top, 1):
        tags = " ".join(f"<span class='tag'>{html.escape(t)}</span>" for t in p["tags"])
        rows_html += (f"<tr><td>{i}</td><td><b>{html.escape(sym)}</b><br>"
                      f"<small>{html.escape(p['name'])}</small></td><td>{html.escape(p['sector'])}</td>"
                      f"<td>{p['rs']}</td><td>{p['hi']}%</td><td>{p['m1']}%</td><td>{p['m3']}%</td>"
                      f"<td>{tags}</td></tr>")
    if not rows_html:
        rows_html = "<tr><td colspan='8'>No stocks passed the filter today.</td></tr>"

    page = f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Daily Swing Picks</title>
<style>
body{{font-family:system-ui,sans-serif;margin:0;padding:16px;background:#f6f8f7;color:#1b1b1b}}
h1{{font-size:20px;margin:0 0 4px}} p{{margin:4px 0 12px;color:#555;font-size:13px}}
.wrap{{overflow-x:auto}} table{{border-collapse:collapse;width:100%;background:#fff;font-size:14px}}
th,td{{padding:8px 10px;border-bottom:1px solid #e3e8e5;text-align:left;white-space:nowrap}}
th{{background:#1b3a2b;color:#fff}} .tag{{background:#dff2e6;border-radius:8px;padding:2px 6px;font-size:12px;margin-right:3px}}
@media(prefers-color-scheme:dark){{body{{background:#111;color:#eee}}table{{background:#1b1b1b}}td{{border-color:#333}}p{{color:#aaa}}}}
</style></head><body>
<h1>Top swing-trade candidates (NSE)</h1>
<p>Updated {ist} &middot; Source: getmarketstrength.com &middot; Screening output, not investment advice.</p>
<div class="wrap"><table>
<tr><th>#</th><th>Stock</th><th>Sector</th><th>RS</th><th>From 52w high</th><th>1M</th><th>3M</th><th>Signals</th></tr>
{rows_html}
</table></div></body></html>"""

    os.makedirs("docs", exist_ok=True)
    with open("docs/index.html", "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Wrote {len(top)} picks")


if __name__ == "__main__":
    main()
