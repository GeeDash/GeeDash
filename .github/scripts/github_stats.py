#!/usr/bin/env python3
"""Genera assets/github-stats.svg con datos reales de la API de GitHub.
Sin dependencias externas. Uso: GITHUB_TOKEN=... python github_stats.py <usuario>
Sin token (o si la API falla) genera una versión placeholder."""
import json, os, sys, urllib.request, datetime as dt

USER = sys.argv[1] if len(sys.argv) > 1 else "GeeDash"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "github-stats.svg")
G = "#7ee05a"
SANS = "'Segoe UI','Helvetica Neue',Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

QUERY = """query($login:String!){user(login:$login){
 followers{totalCount}
 repositories(ownerAffiliations:OWNER,isFork:false,first:100,privacy:PUBLIC){totalCount nodes{stargazerCount
  languages(first:8,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
 contributionsCollection{totalCommitContributions totalPullRequestContributions
  contributionCalendar{weeks{contributionDays{contributionCount date}}}}}}"""

def fetch(token):
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        u = json.load(r)["data"]["user"]
    repos = u["repositories"]["nodes"]
    langs = {}
    for rp in repos:
        for e in rp["languages"]["edges"]:
            n = e["node"]; d = langs.setdefault(n["name"], [0, n["color"] or G]); d[0] += e["size"]
    days = [d for w in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])
    best = cur = 0
    for d in days:
        cur = cur + 1 if d["contributionCount"] > 0 else 0; best = max(best, cur)
    now = 0
    for d in reversed(days):
        if d["contributionCount"] > 0: now += 1
        elif d is days[-1]: continue   # hoy aún sin actividad no corta la racha
        else: break
    total = sum(v[0] for v in langs.values()) or 1
    top = sorted(((k, v[0] / total, v[1]) for k, v in langs.items()), key=lambda x: -x[1])[:5]
    return dict(repos=u["repositories"]["totalCount"], stars=sum(r["stargazerCount"] for r in repos),
        commits=u["contributionsCollection"]["totalCommitContributions"], followers=u["followers"]["totalCount"],
        streak=now, best=best, days=[d["contributionCount"] for d in days][-168:], langs=top, live=True)

def placeholder():
    return dict(repos="—", stars="—", commits="—", followers="—", streak="—", best="—", days=[], langs=[], live=False)

def level(c, mx):
    if c <= 0: return 0
    r = c / mx
    return 1 if r < .25 else 2 if r < .5 else 3 if r < .75 else 4

def render(d):
    live = d["live"]
    stats = [("Repositorios", d["repos"]), ("Estrellas", d["stars"]), ("Commits / año", d["commits"]), ("Seguidores", d["followers"])]
    st = "".join(f'<g class="in" style="animation-delay:{.3+i*.1}s"><text x="{34+(i%2)*170}" y="{104+(i//2)*86}" font-family="{SANS}" font-size="38" font-weight="800" fill="#f2f6f4">{v}</text>'
                 f'<text x="{34+(i%2)*170}" y="{128+(i//2)*86}" font-family="{MONO}" font-size="12" letter-spacing="1.5" fill="{G}">{l.upper()}</text></g>' for i, (l, v) in enumerate(stats))
    # heatmap 24 semanas x 7
    cells = ""
    days = d["days"][-168:]
    mx = max(days) if days and max(days) > 0 else 1
    if not days: days = [0] * 168
    ops = [0.06, .3, .5, .75, 1]
    for i, c in enumerate(days):
        w, r = divmod(i, 7)
        lv = level(c, mx)
        cells += f'<rect class="cell" style="animation-delay:{.4+w*.035}s" x="{w*14}" y="{r*14}" width="11" height="11" rx="2.5" fill="{G if lv else "#7ee05a"}" fill-opacity="{ops[lv]}"/>'
    langs = ""
    if d["langs"]:
        for i, (n, p, col) in enumerate(d["langs"]):
            y = 112 + i * 38
            langs += (f'<g class="in" style="animation-delay:{.5+i*.1}s"><text x="30" y="{y}" font-family="{SANS}" font-size="15" fill="#e6edf3">{n}</text>'
                      f'<text x="330" y="{y}" text-anchor="end" font-family="{MONO}" font-size="13" fill="#9fb0aa">{p*100:.1f}%</text>'
                      f'<rect x="30" y="{y+8}" width="300" height="6" rx="3" fill="#ffffff" fill-opacity=".07"/>'
                      f'<rect class="fill" style="animation-delay:{.7+i*.12}s" x="30" y="{y+8}" width="{max(p*300,4):.1f}" height="6" rx="3" fill="{col}"/></g>')
    else:
        langs = f'<text x="30" y="130" font-family="{MONO}" font-size="13" fill="#9fb0aa">Se actualizará con la</text><text x="30" y="152" font-family="{MONO}" font-size="13" fill="#9fb0aa">primera ejecución del Action.</text>'
    def card(x, w, title, body):
        return (f'<g transform="translate({x},12)"><g class="in"><rect width="{w}" height="296" rx="16" fill="url(#card)" stroke="{G}" stroke-opacity=".18"/>'
                f'<rect class="glow" width="{w}" height="296" rx="16" fill="url(#hl)"/>'
                f'<text x="30" y="44" font-family="{MONO}" font-size="13" letter-spacing="3" fill="{G}">{title}</text>'
                f'<line x1="30" y1="58" x2="{w-30}" y2="58" stroke="{G}" stroke-opacity=".15"/></g>{body}</g>')
    streak = (f'<g class="in" style="animation-delay:.9s"><text x="30" y="258" font-family="{SANS}" font-size="30" font-weight="800" fill="#f2f6f4">{d["streak"]}'
              f'<tspan font-size="13" font-weight="400" fill="#9fb0aa" font-family="{MONO}"> días de racha</tspan></text>'
              f'<text x="350" y="258" text-anchor="end" font-family="{MONO}" font-size="12" fill="#9fb0aa">mejor: {d["best"]}</text></g>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 320" width="1200" height="320" role="img" aria-label="Estadísticas de GitHub de {USER}: repositorios {d["repos"]}, estrellas {d["stars"]}, commits al año {d["commits"]}, seguidores {d["followers"]}">
<style>
.in{{opacity:0;animation:in .8s cubic-bezier(.16,1,.3,1) forwards}}
@keyframes in{{from{{opacity:0;transform:translateY(18px)}}to{{opacity:1;transform:none}}}}
.cell{{opacity:0;animation:cl .5s ease forwards}}@keyframes cl{{to{{opacity:1}}}}
.fill{{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:fl 1.1s cubic-bezier(.65,0,.35,1) forwards}}
@keyframes fl{{to{{transform:scaleX(1)}}}}
.glow{{animation:gw 5s ease-in-out infinite}}@keyframes gw{{0%,100%{{opacity:.5}}50%{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.in,.cell{{opacity:1}}.fill{{transform:none}}}}
</style>
<defs><linearGradient id="card" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0f1917"/><stop offset="1" stop-color="#0a100e"/></linearGradient>
<radialGradient id="hl" cx=".1" cy="0" r=".9"><stop offset="0" stop-color="{G}" stop-opacity=".12"/><stop offset="1" stop-color="{G}" stop-opacity="0"/></radialGradient></defs>
{card(20,370,"// ESTADÍSTICAS",st)}
{card(410,380,"// ACTIVIDAD · 24 SEMANAS",f'<g transform="translate(30,82)">{cells}</g>'+streak)}
{card(810,370,"// LENGUAJES",langs)}
</svg>'''
    return svg

if __name__ == "__main__":
    tok = os.environ.get("GITHUB_TOKEN")
    try:
        data = fetch(tok) if tok else placeholder()
    except Exception as e:
        print("API falló, usando placeholder:", e, file=sys.stderr); data = placeholder()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(render(data))
    print("OK", "live" if data["live"] else "placeholder")
