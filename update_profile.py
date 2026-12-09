"""Gera dark_mode.svg e light_mode.svg do perfil com números atualizados do GitHub."""
import datetime as dt
import json
import os
import urllib.request
from xml.sax.saxutils import escape

USER = "nathalia0ferreira"
WIDTH = 46  # largura de cada linha do lado direito, em caracteres

THEMES = {
    "dark_mode.svg": dict(bg="#2A2A2A", border="#3a3a3a", art="#A78DC0", title="#DCCFF0",
                          key="#A78DC0", dots="#5a5560", value="#FEF4E8"),
    "light_mode.svg": dict(bg="#FEF4E8", border="#DCCFF0", art="#A78DC0", title="#7a5f96",
                           key="#7a5f96", dots="#cbbfd6", value="#2A2A2A"),
}


def star(rows=27, cols=50):
    """Estrela de quatro pontas (o ✦ da marca) desenhada com caracteres."""
    chars = " .:-=+*#%@"
    out = []
    for r in range(rows):
        y = (r - (rows - 1) / 2) / ((rows - 1) / 2)
        line = ""
        for c in range(cols):
            x = (c - (cols - 1) / 2) / ((cols - 1) / 2)
            d = abs(x) ** 0.45 + abs(y) ** 0.45  # estrela côncava: <= 1 fica dentro da estrela
            line += " " if d > 1 else chars[min(len(chars) - 1, int((1 - d) ** 0.45 * len(chars)) + 1)]
        out.append(line.rstrip())
    return out


def gql(query):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"},
    )
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]


def stats():
    u = gql(f"""{{ user(login: "{USER}") {{
        createdAt
        followers {{ totalCount }}
        repositories(ownerAffiliations: OWNER, first: 100, privacy: PUBLIC) {{
          totalCount nodes {{ stargazerCount }} }}
        contributionsCollection {{ contributionCalendar {{ totalContributions }} }}
    }} }}""")["user"]
    return dict(
        created=dt.date.fromisoformat(u["createdAt"][:10]),
        repos=u["repositories"]["totalCount"],
        stars=sum(n["stargazerCount"] for n in u["repositories"]["nodes"]),
        followers=u["followers"]["totalCount"],
        contribs=u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
    )


def tempo(desde, hoje):
    meses = (hoje.year - desde.year) * 12 + hoje.month - desde.month - (hoje.day < desde.day)
    anos, meses = divmod(meses, 12)
    partes = []
    if anos:
        partes.append(f"{anos} ano" + ("s" if anos > 1 else ""))
    if meses or not anos:
        partes.append(f"{meses} " + ("meses" if meses != 1 else "mês"))
    return ", ".join(partes)


def linhas(s, hoje):
    """Cada linha é uma lista de (cor, texto); 'kv' alinha valor à direita com pontos."""
    kv = lambda k, v: ("kv", k, v)
    sec = lambda t: ("sec", t)
    return [
        ("head", f"{USER}@github"),
        None,
        kv("Curso", "Ciência da Computação"),
        kv("Foco", "Front-end · UI/UX"),
        kv("No GitHub há", tempo(s["created"], hoje)),
        kv("Linguagens", "TypeScript, JavaScript"),
        kv("Ferramentas", "React, Node, Figma, Supabase"),
        kv("Projetos", "Saideira, Nexo, AfroMuseu"),
        kv("", "Ciclo, Lume Literário"),
        None,
        sec("Contato"),
        kv("LinkedIn", "in/nathália-souza-15a1a2353"),
        kv("Instagram", "@nathaliaemtech"),
        None,
        sec("GitHub Stats"),
        kv("Repositórios públicos", f"{s['repos']}"),
        kv("Contribuições (1 ano)", f"{s['contribs']:,}".replace(",", ".")),
        kv("Estrelas", f"{s['stars']}"),
        kv("Seguidores", f"{s['followers']}"),
        None,
        ("quote", "✦ transformando ideias em projetos ✦"),
    ]


def render(t, rows):
    art = star()
    h = max(len(art) * 15, len(rows) * 21) + 70
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="840" height="{h}" viewBox="0 0 840 {h}" '
           'font-family="Consolas, Menlo, \'DejaVu Sans Mono\', monospace" font-size="13px">',
           f'<rect x="0.5" y="0.5" width="839" height="{h - 1}" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>']
    top = (h - len(art) * 15) / 2 + 11
    for i, l in enumerate(art):
        out.append(f'<text x="25" y="{top + i * 15:.0f}" fill="{t["art"]}" xml:space="preserve">{escape(l)}</text>')
    y = 45
    span = lambda c, s: f'<tspan fill="{c}">{escape(s)}</tspan>'
    for r in rows:
        if r is None:
            y += 21
            continue
        kind = r[0]
        if kind == "head":
            body = span(t["title"], r[1] + " ") + span(t["dots"], "─" * (WIDTH - len(r[1]) - 1))
        elif kind == "sec":
            body = span(t["title"], f"─ {r[1]} ") + span(t["dots"], "─" * (WIDTH - len(r[1]) - 3))
        elif kind == "quote":
            body = span(t["key"], r[1])
        else:
            k, v = r[1], r[2]
            key = f"{k}: " if k else ""
            dots = "." * max(1, WIDTH - len(key) - len(v) - 1) if k else " " * (WIDTH - len(v) - 1)
            body = span(t["key"], key) + span(t["dots"], dots + " ") + span(t["value"], v)
        out.append(f'<text x="420" y="{y}" xml:space="preserve">{body}</text>')
        y += 21
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    hoje = dt.date.today()
    rows = linhas(stats(), hoje)
    here = os.path.dirname(os.path.abspath(__file__))
    for name, theme in THEMES.items():
        with open(os.path.join(here, name), "w", encoding="utf-8") as f:
            f.write(render(theme, rows))


if __name__ == "__main__":
    main()
