"""One small page for each team, with its own share picture: _site/det/, _site/bos/ and so on.

When somebody sends a link like .../det/, the message shows that team's picture, and the link
opens the story on that team."""
import base64
import html
import os
from datetime import timedelta

from work_out import DAY0

HERE = os.path.dirname(os.path.abspath(__file__))
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
short = lambda name: "Blazers" if name.endswith("Trail Blazers") else name.split()[-1]


def day(n):
    d = DAY0 + timedelta(n)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def season(n):
    d = DAY0 + timedelta(n)
    return (d.year if d.month >= 10 and not (d.year == 2020 and d.month < 12) else d.year - 1) - 2018


def nights(n, team):
    """The games this team played on a back-to-back against a team that wasn't on one."""
    k = n["teams"].index(team)
    return sorted(g for g in n["games"] if g[4] and (g[1] if g[4] > 0 else g[2]) == k)


def picture(n, team, names, word):
    g, years = nights(n, team), [s[0] for s in n["seasons"]]
    high = 513 / len(years)
    step, r, x0, y0 = 22.6, min(8.4, high * .4), 84, 40
    low, used, o = min(g, key=lambda q: q[5]), [0] * len(years), []
    for i, y in enumerate(years):
        o.append(f'<text x="0" y="{y0 + (i + .5) * high + 6}" class="m">{y}</text>')
    for q in g:
        s = season(q[0])
        x, y = x0 + (used[s] + .5) * step, y0 + (s + .5) * high
        used[s] += 1
        colour = "#1a1817" if q is low else "#1f5f9e"
        o.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{colour if q[3] * q[4] > 0 or q is low else "#fff"}" stroke="{colour}" stroke-width="2"/>')
    o.append(f'<circle cx="{x0 + 9}" cy="20" r="7" fill="#1f5f9e"/><text x="{x0 + 22}" y="26" class="m">won</text>'
             f'<circle cx="{x0 + 79}" cy="20" r="6.4" fill="#fff" stroke="#1f5f9e" stroke-width="2"/><text x="{x0 + 92}" y="26" class="m">lost</text>'
             f'<circle cx="{x0 + 149}" cy="20" r="7" fill="#1a1817"/><text x="{x0 + 162}" y="26" class="m">the worst one</text>')
    won, home = sum(q[3] * q[4] > 0 for q in g), low[4] > 0
    other = short(names[n["teams"][low[2] if home else low[1]]])
    small = ' style="font-size:70px"' if team == "MIN" else ""
    return f'''<div class="c"><section><h1{small}>The {short(names[team])} had <b>{len(g)}</b> back-to-backs.</h1>
<p>Two nights in a row, against a team that had the night off. They won {won}.</p>
<p class="w">Their worst one<br><b>{day(low[0])}: lost by {abs(low[3])} {"at home to" if home else "at"} the {other}</b></p>
<p class="f">Was it tired legs? {word(len(years)).capitalize()} NBA seasons</p></section>
<svg width="430" height="570" viewBox="0 0 430 570">{"".join(o)}</svg></div>'''


def css():
    b64 = lambda f: base64.b64encode(open(os.path.join(HERE, "page", f), "rb").read()).decode()
    return f'''@font-face{{font-family:S;src:url(data:font/woff2;base64,{b64("serif.woff2")}) format("woff2");font-weight:200 900}}
@font-face{{font-family:I;src:url(data:font/woff2;base64,{b64("inter.woff2")}) format("woff2");font-weight:100 900}}
*{{margin:0;box-sizing:border-box}}body{{width:1200px;height:630px;background:#fff;color:#1a1817;font:450 27px/1.35 I}}
.c{{display:flex;justify-content:space-between;align-items:center;height:630px;padding:0 74px 0 64px}}
section{{width:590px;height:530px;display:flex;flex-direction:column}}
h1{{font:740 74px/1.02 S;letter-spacing:-.02em;margin-bottom:22px;text-wrap:balance}}h1 b{{color:#1f5f9e;font-weight:740}}p{{color:#69635b}}
.w{{margin-top:auto;font-size:24px}}.w b{{color:#1a1817;font-weight:640}}.f{{margin-top:22px;color:#1f5f9e;font-weight:640;font-size:24px}}
.m{{font:560 16px I;fill:#69635b}}'''


def write(n, names, out, site, word, pictures=True):
    for t in n["teams"]:
        folder = os.path.join(out, t.lower())
        os.makedirs(folder, exist_ok=True)
        url = f"{site}{t.lower()}/"
        title = html.escape(f"The {short(names[t])} and {len(nights(n, t))} back-to-backs")
        about = f"What they cost over {word(len(n['seasons']))} seasons, and the worst one."
        image = f"{url}share.jpg" if pictures else f"{site}share.jpg"
        with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{about}">
<meta property="og:type" content="article"><meta property="og:url" content="{url}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{about}">
<meta property="og:image" content="{image}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{html.escape(names[t])}: every back-to-back against a team with the night off, one dot each">
<meta name="twitter:card" content="summary_large_image">
<script>location.replace('../?team={t}')</script></head>
<body><p><a href="../?team={t}">{title}</a></p></body></html>
''')
    if not pictures:
        return
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        view = browser.new_page(viewport={"width": 1200, "height": 630})
        view.set_content(f"<style>{css()}</style><body></body>")
        view.evaluate("document.fonts.load('740 74px S').then(() => document.fonts.load('450 27px I'))")
        for t in n["teams"]:
            view.evaluate("h => { document.body.innerHTML = h }", picture(n, t, names, word))
            view.wait_for_timeout(60)
            if view.evaluate("[...document.querySelectorAll('section')].some(s => s.scrollHeight > s.clientHeight + 1 || s.scrollWidth > s.clientWidth + 1)"):
                raise SystemExit(f"the words on the picture of {t} don't fit")
            view.screenshot(path=os.path.join(out, t.lower(), "share.jpg"), type="jpeg", quality=88)
        browser.close()
    print(f"{len(n['teams'])} team pictures", flush=True)
