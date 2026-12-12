#!/usr/bin/env python3
"""Draws assets/stats.svg from public GitHub data. Standard library only.

Usage: python3 scripts/build_stats.py <github-user> <output.svg>
Reads GITHUB_TOKEN from the environment (GitHub Actions provides it for free).
For a local preview without the API: add --sample repos=24 stars=5 contrib=81 langs=HTML:8,JavaScript:6
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from xml.sax.saxutils import escape as esc

API = "https://api.github.com"
BG, PANEL, LINE = "#0a1628", "#0f2138", "#1d3556"
CYAN, BLUE, CORAL, INK, MUTED = "#2ee6d6", "#3b82f6", "#ff7a59", "#e6edf3", "#8ba3bf"
SANS = "'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"
LANG_COLORS = {
    "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "Python": "#3572A5", "HTML": "#e34c26",
    "CSS": "#663399", "Shell": "#89e051", "Java": "#b07219", "Dart": "#00B4AB", "Kotlin": "#A97BFF",
}


def call(url, token, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "profile-stats-card")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def collect(user, token):
    repos, page = [], 1
    while True:
        batch = call(f"{API}/users/{user}/repos?type=owner&per_page=100&page={page}", token)
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r.get("fork") and not r.get("private")]
    langs = {}
    for r in own:
        if r.get("language"):
            langs[r["language"]] = langs.get(r["language"], 0) + 1
    contrib = None
    try:
        q = {"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions}}}}",
             "variables": {"u": user}}
        data = call(f"{API}/graphql", token, q)
        contrib = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    except Exception as e:  # the card still draws without this number
        print("contributions not available:", e, file=sys.stderr)
    return {"repos": len(own), "stars": sum(r.get("stargazers_count", 0) for r in own),
            "contrib": contrib, "langs": langs}


def draw(d, stamp):
    tiles = [("Public repos", d["repos"]), ("Stars earned", d["stars"]),
             ("Contributions|in the last year", "n/a" if d["contrib"] is None else d["contrib"])]
    t = []
    for i, (label, val) in enumerate(tiles):
        x = 28 + i * 190
        t.append(f'<g transform="translate({x},70)"><rect width="176" height="118" rx="14" fill="{PANEL}" stroke="{LINE}"/>'
                 f'<text x="18" y="58" style="font:800 44px {SANS};fill:{CYAN}">{esc(str(val))}</text>'
                 + "".join(f'<text x="18" y="{90 + 18*j}" style="font:500 14px {SANS};fill:{MUTED}">{esc(part)}</text>' for j, part in enumerate(label.split("|"))) + '</g>')
    top = sorted(d["langs"].items(), key=lambda kv: -kv[1])[:5]
    total = sum(v for _, v in top) or 1
    bars, x0, y0, bw = [], 640, 70, 532
    seg_x = x0
    for name, v in top:
        w = bw * v / total
        bars.append(f'<rect x="{seg_x:.1f}" y="{y0}" width="{max(w-3,2):.1f}" height="14" rx="5" fill="{LANG_COLORS.get(name, BLUE)}"/>')
        seg_x += w
    for i, (name, v) in enumerate(top):
        col, row = i % 2, i // 2
        lx, ly = x0 + col * 270, y0 + 50 + row * 32
        pct = round(100 * v / total)
        bars.append(f'<circle cx="{lx+6}" cy="{ly-5}" r="6" fill="{LANG_COLORS.get(name, BLUE)}"/>'
                    f'<text x="{lx+20}" y="{ly}" style="font:600 15px {SANS};fill:{INK}">{esc(name)}</text>'
                    f'<text x="{lx+240}" y="{ly}" text-anchor="end" style="font:500 15px {SANS};fill:{MUTED}">{pct}%</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 220" width="1200" height="220" role="img" aria-label="GitHub stats">
<title>GitHub stats</title>
<rect x="1" y="1" width="1198" height="218" rx="18" fill="{BG}" stroke="{LINE}" stroke-width="2"/>
<text x="28" y="44" style="font:700 18px {SANS};fill:{CYAN}">GitHub at a glance</text>
<text x="640" y="44" style="font:700 18px {SANS};fill:{CYAN}">Top languages <tspan style="font-weight:500;fill:{MUTED};font-size:14px">by public repos</tspan></text>
<text x="1172" y="206" text-anchor="end" style="font:500 12px {SANS};fill:{MUTED}">Updated {esc(stamp)}</text>
{''.join(t)}
{''.join(bars)}
</svg>
'''


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        sys.exit(__doc__)
    user, out = args[0], args[1]
    if "--sample" in args:
        kv = dict(a.split("=", 1) for a in args[args.index("--sample") + 1:])
        d = {"repos": int(kv["repos"]), "stars": int(kv["stars"]), "contrib": int(kv["contrib"]),
             "langs": {k: int(v) for k, v in (p.split(":") for p in kv["langs"].split(","))}}
    else:
        d = collect(user, os.environ.get("GITHUB_TOKEN"))
    stamp = datetime.now(timezone.utc).strftime("%d %b %Y")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w") as f:
        f.write(draw(d, stamp))
    print("wrote", out, d)


if __name__ == "__main__":
    main()
