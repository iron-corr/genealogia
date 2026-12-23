#!/usr/bin/env python3
"""
Gera o portal familiar estático para GitHub Pages na raiz do repositório:
  - index.html      : Portal da Família Corradi & Bustamante (1364–2026) com acesso ao Grafo,
                      Árvore/Fichas, Relatório Histórico, 7 Casas Heráldicas, Retratos e GEDCOM.
  - relatorio.html  : Versão web responsiva (com modo claro/escuro e impressão PDF) de RELATORIO_GENEALOGICO.md.
  - .nojekyll       : Garante publicação estática limpa no GitHub Pages sem processamento Jekyll.

Uso:
    python3 scripts/build_site.py
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

from build_graph_visualization import COUNTRIES, LANES, DB_PATH, REPO_ROOT

RELATORIO_MD = REPO_ROOT / "RELATORIO_GENEALOGICO.md"
INDEX_OUT = REPO_ROOT / "index.html"
RELATORIO_OUT = REPO_ROOT / "relatorio.html"
NOJEKYLL_OUT = REPO_ROOT / ".nojekyll"


def flag_svg(code: str, w: int = 18, h: int = 12) -> str:
    title = html.escape(COUNTRIES.get(code, {}).get("name", code))
    if code == "BR":
        inner = '<rect width="24" height="16" fill="#009c3b"/><polygon points="12,2 22,8 12,14 2,8" fill="#ffdf00"/><circle cx="12" cy="8" r="3.4" fill="#002776"/><path d="M8.8,7.4 Q12,6.4 15.2,8.4" stroke="#fff" stroke-width="0.9" fill="none"/>'
    elif code == "AT":
        inner = '<rect width="24" height="5.33" y="0" fill="#ed2939"/><rect width="24" height="5.34" y="5.33" fill="#ffffff"/><rect width="24" height="5.33" y="10.67" fill="#ed2939"/>'
    elif code == "IT":
        inner = '<rect width="8" height="16" x="0" fill="#009246"/><rect width="8" height="16" x="8" fill="#ffffff"/><rect width="8" height="16" x="16" fill="#ce2b37"/>'
    elif code == "ES":
        inner = '<rect width="24" height="4" y="0" fill="#aa151b"/><rect width="24" height="8" y="4" fill="#f1bf00"/><rect width="24" height="4" y="12" fill="#aa151b"/><rect x="5" y="6" width="3.2" height="4" rx="0.6" fill="#aa151b"/>'
    elif code == "PT":
        inner = '<rect width="9.6" height="16" x="0" fill="#006600"/><rect width="14.4" height="16" x="9.6" fill="#ff0000"/><circle cx="9.6" cy="8" r="3.2" fill="#ffff00" stroke="#b45309" stroke-width="0.6"/><rect x="8.3" y="6.6" width="2.6" height="2.8" rx="0.5" fill="#fff" stroke="#cc0000" stroke-width="0.6"/>'
    elif code == "BE":
        inner = '<rect width="8" height="16" x="0" fill="#111111"/><rect width="8" height="16" x="8" fill="#fae042"/><rect width="8" height="16" x="16" fill="#ed2939"/>'
    else:
        inner = '<rect width="24" height="16" fill="#64748b"/>'
    return f'<svg class="flag-svg" width="{w}" height="{h}" viewBox="0 0 24 16" role="img" aria-label="{title}"><title>{title}</title>{inner}</svg>'


def coat_svg(lane_id: str, size: int = 54) -> str:
    uid = f"idx_sh_{lane_id}"
    shield_path = "M8,6 H56 V34 C56,50 42,60 32,66 C22,60 8,50 8,34 Z"
    if lane_id == "corradi":
        charge = """
          <rect x="6" y="4" width="52" height="64" fill="#1e3a8a"/>
          <path d="M12,10 H52 V14 H48 V20 H44 V14 H34 V20 H30 V14 H20 V20 H16 V14 H12 Z" fill="#dc2626"/>
          <g fill="#facc15"><circle cx="25" cy="17" r="2.2"/><path d="M25,13 L27,18 L23,18 Z"/><circle cx="39" cy="17" r="2.2"/><path d="M39,13 L41,18 L37,18 Z"/></g>
          <line x1="8" y1="22" x2="56" y2="22" stroke="#facc15" stroke-width="1"/>
          <path d="M22,34 C22,30 17,30 17,34 C17,38 22,41 22,42 C22,41 27,38 27,34 C27,30 22,30 22,34 Z" fill="#dc2626" stroke="#fde047" stroke-width="0.7"/>
          <path d="M35,56 L33,47 L28,44 L29,39 L26,36 L30,34 L33,29 C35,27 40,28 40,32 C40,34 38,36 39,39 L44,44 L47,36 C49,33 52,35 50,39 L46,48 L43,56 L39,55 L40,49 L37,49 L38,56 Z" fill="#facc15" stroke="#92400e" stroke-width="0.7"/>
        """
    elif lane_id == "oliveira_nog":
        charge = """
          <rect x="6" y="4" width="52" height="64" fill="#991b1b"/>
          <path d="M32,46 C27,48 22,52 19,56 M32,46 C32,51 32,55 32,59 M32,46 C37,48 42,52 45,56" stroke="#d97706" stroke-width="2.5" stroke-linecap="round" fill="none"/>
          <rect x="29.5" y="34" width="5" height="14" fill="#92400e"/>
          <circle cx="32" cy="24" r="11" fill="#15803d" stroke="#bbf7d0" stroke-width="0.7"/>
          <circle cx="22" cy="29" r="7.5" fill="#166534"/><circle cx="42" cy="29" r="7.5" fill="#166534"/>
          <g fill="#facc15"><circle cx="26" cy="22" r="1.8"/><circle cx="35" cy="19" r="1.8"/><circle cx="39" cy="28" r="1.8"/><circle cx="23" cy="30" r="1.8"/><circle cx="32" cy="28" r="1.8"/></g>
        """
    elif lane_id == "faria":
        charge = """
          <rect x="6" y="4" width="52" height="64" fill="#b91c1c"/>
          <g fill="#f8fafc" stroke="#475569" stroke-width="0.4">
            <path d="M18,12 L20,17 L16,17 Z M15,16 H21 M18,17 L18,21"/>
            <path d="M32,10 L34,15 L30,15 Z M29,14 H35 M32,15 L32,19"/>
            <path d="M46,12 L48,17 L44,17 Z M43,16 H49 M46,17 L46,21"/>
            <path d="M15,34 L17,39 L13,39 Z M12,38 H18 M15,39 L15,43"/>
            <path d="M49,34 L51,39 L47,39 Z M46,38 H52 M49,39 L49,43"/>
          </g>
          <path d="M23,28 H27 V24 H30 V28 H34 V24 H37 V28 H41 V54 H23 Z" fill="#f1f5f9" stroke="#1e293b" stroke-width="1"/>
          <path d="M29,54 V44 C29,41 35,41 35,44 V54 Z" fill="#1e293b"/>
          <rect x="26.5" y="33" width="3" height="4.5" fill="#1e293b"/><rect x="34.5" y="33" width="3" height="4.5" fill="#1e293b"/>
        """
    elif lane_id == "cabral":
        charge = """
          <rect x="6" y="4" width="52" height="64" fill="#f1f5f9"/>
          <g fill="#7e22ce" stroke="#4c1d95" stroke-width="0.6">
            <path d="M18,26 C21,22 25,22 28,24 H42 C45,24 46,27 44,29 L45,35 H42 L41,30 H27 L25,35 H22 L23,29 L18,27 Z"/>
            <path d="M20,23 C18,18 22,16 24,20" fill="none" stroke="#4c1d95" stroke-width="1.6"/>
            <path d="M19,44 C22,40 26,40 29,42 H41 C44,42 45,45 43,47 L44,53 H41 L40,48 H28 L26,53 H23 L24,47 L19,45 Z"/>
            <path d="M21,41 C19,36 23,34 25,38" fill="none" stroke="#4c1d95" stroke-width="1.6"/>
          </g>
        """
    elif lane_id == "bustamante":
        pts = [(20,24),(20,33),(20,42),(20,51),(32,22),(32,31),(32,40),(32,49),(32,58),(44,24),(44,33),(44,42),(44,51)]
        dots = "".join(f'<circle cx="{cx}" cy="{cy}" r="3.4" fill="#1d4ed8" stroke="#1e3a8a" stroke-width="0.6"/>' for cx, cy in pts)
        charge = f'<rect x="6" y="4" width="52" height="64" fill="#facc15"/><rect x="8" y="6" width="48" height="12" fill="#1d4ed8"/><path d="M32,8 L34.5,13 L29.5,13 Z M28,12.5 H36 M32,13 L32,16.5" fill="#facc15" stroke="#facc15" stroke-width="1"/>{dots}'
    elif lane_id == "mendes_nog":
        sq = "".join(
            f'<rect x="{6+i*7.5}" y="{6+i*7.5-7}" width="7.5" height="7.5" fill="{"#15803d" if i%2==0 else "#f8fafc"}"/>'
            f'<rect x="{6+i*7.5-7.5}" y="{6+i*7.5}" width="7.5" height="7.5" fill="{"#f8fafc" if i%2==0 else "#15803d"}"/>'
            for i in range(-2, 8)
        )
        charge = f'<rect x="6" y="4" width="52" height="64" fill="#facc15"/><g transform="rotate(4 32 32)">{sq}</g><line x1="8" y1="8" x2="56" y2="56" stroke="#dc2626" stroke-width="3.6"/>'
    else:  # vilela
        def cald(cx: int, cy: int) -> str:
            return (
                f'<path d="M{cx-6},{cy-4} C{cx-6},{cy-9} {cx+6},{cy-9} {cx+6},{cy-4}" fill="none" stroke="#111827" stroke-width="1.6"/>'
                f'<path d="M{cx-7},{cy-3} H{cx+7} C{cx+7},{cy+6} {cx+4},{cy+9} {cx},{cy+9} C{cx-4},{cy+9} {cx-7},{cy+6} {cx-7},{cy-3} Z" fill="#111827"/>'
                f'<line x1="{cx-5}" y1="{cy+1}" x2="{cx+5}" y2="{cy+1}" stroke="#facc15" stroke-width="1.2"/>'
            )
        charge = (
            '<rect x="6" y="4" width="52" height="64" fill="#facc15"/>'
            '<polygon points="32,10 33.8,14 38,14 34.6,16.5 35.8,20.5 32,18 28.2,20.5 29.4,16.5 26,14 30.2,14" fill="#b91c1c"/>'
            + cald(21, 31) + cald(43, 31) + cald(32, 50)
        )
    return (
        f'<svg width="{size}" height="{round(size*1.12)}" viewBox="0 0 64 72" style="flex-shrink:0;filter:drop-shadow(0 2px 4px rgba(0,0,0,0.2));">'
        f'<defs><clipPath id="{uid}"><path d="{shield_path}"/></clipPath></defs>'
        f'<g clip-path="url(#{uid})">{charge}</g>'
        f'<path d="{shield_path}" fill="none" stroke="#b45309" stroke-width="2.4"/>'
        f"</svg>"
    )


def md_inline(text: str) -> str:
    s = html.escape(text)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s


def markdown_to_html(md_text: str) -> tuple[str, list[tuple[str, str]]]:
    lines = md_text.splitlines()
    out: list[str] = []
    toc: list[tuple[str, str]] = []
    in_ul = False
    in_ol = False
    in_table = False
    table_rows: list[list[str]] = []
    sec_idx = 0

    def flush_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    def flush_table() -> None:
        nonlocal in_table, table_rows
        if not in_table:
            return
        if table_rows:
            out.append('<div class="tbl-wrap"><table><thead><tr>')
            for cell in table_rows[0]:
                out.append(f"<th>{md_inline(cell)}</th>")
            out.append("</tr></thead><tbody>")
            for row in table_rows[1:]:
                out.append("<tr>" + "".join(f"<td>{md_inline(c)}</td>" for c in row) + "</tr>")
            out.append("</tbody></table></div>")
        in_table = False
        table_rows = []

    for raw in lines:
        line = raw.rstrip()
        stripped = line.strip()

        if stripped.startswith("|") and stripped.endswith("|"):
            flush_lists()
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c or "-") for c in cells):
                continue
            in_table = True
            table_rows.append(cells)
            continue
        else:
            flush_table()

        if not stripped:
            flush_lists()
            continue

        if stripped == "---":
            flush_lists()
            out.append("<hr />")
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m:
            flush_lists()
            lvl = len(m.group(1))
            title = m.group(2).strip()
            sec_idx += 1
            anchor = f"sec-{sec_idx}"
            if lvl == 2:
                toc.append((anchor, title))
            out.append(f'<h{lvl} id="{anchor}">{md_inline(title)}</h{lvl}>')
            continue

        if stripped.startswith("> "):
            flush_lists()
            out.append(f"<blockquote>{md_inline(stripped[2:])}</blockquote>")
            continue

        m_ul = re.match(r"^[-*]\s+(.*)$", stripped)
        if m_ul:
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{md_inline(m_ul.group(1))}</li>")
            continue

        m_ol = re.match(r"^\d+\.\s+(.*)$", stripped)
        if m_ol:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            out.append(f"<li>{md_inline(m_ol.group(1))}</li>")
            continue

        flush_lists()
        out.append(f"<p>{md_inline(stripped)}</p>")

    flush_lists()
    flush_table()
    return "\n".join(out), toc


def build_index_html(db: dict) -> str:
    n_ind = len(db.get("individuals", []))
    n_fam = len(db.get("families", []))
    n_src = len(db.get("sources", []))
    n_conf = sum(1 for p in db.get("individuals", []) if p.get("status") == "CONFIRMADO")

    all_flags = "".join(
        f'<span class="flag-pill">{flag_svg(code, 18, 12)} {html.escape(COUNTRIES[code]["short"])}</span>'
        for code in ("ES", "PT", "BE", "AT", "IT", "BR")
    )

    houses_cards = []
    for l in LANES:
        fl = "".join(flag_svg(c, 16, 11) for c in l["flags"])
        houses_cards.append(f"""
          <a href="grafo_genealogico.html" class="house-card" style="border-top:4px solid {l['light']};">
            <div class="house-top">
              {coat_svg(l['id'], 52)}
              <div>
                <h3>{html.escape(l['label'])}</h3>
                <p class="muted xs">{html.escape(l['subtitle'])}</p>
                <div class="flag-row">{fl}</div>
              </div>
            </div>
            <p class="xs muted house-route">{html.escape(l['route'])}</p>
          </a>
        """)

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Famílias Corradi &amp; Bustamante — Arquivo Histórico e Genealógico (1364–2026)</title>
  <meta name="description" content="Árvore genealógica, atlas heráldico, linha do tempo migratória e arquivo histórico das famílias Corradi, Bustamante, Faria Sodré, Cabral, Oliveira Vilela e Caldeira Brant (1364–2026)." />
  <style>
    :root {{
      --bg: #f6f4ee;
      --card: #ffffff;
      --border: #ddd8cc;
      --fg: #181c20;
      --muted: #58626e;
      --primary: #1f5c87;
      --primary-fg: #ffffff;
      --secondary: #ece8de;
      --accent: #b45309;
      --success: #1a7f37;
    }}
    html.dark {{
      --bg: #0d1218;
      --card: #141c24;
      --border: #263342;
      --fg: #e6edf3;
      --muted: #8b98a6;
      --primary: #58a6ff;
      --primary-fg: #091017;
      --secondary: #1e2834;
      --accent: #fbbf24;
      --success: #3fb950;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background: var(--bg); color: var(--fg); line-height: 1.55;
    }}
    a {{ color: inherit; text-decoration: none; }}
    .wrap {{ max-width: 1180px; margin: 0 auto; padding: 0 18px; }}
    header.nav {{
      position: sticky; top: 0; z-index: 20;
      background: color-mix(in srgb, var(--card) 92%, transparent);
      backdrop-filter: blur(8px);
      border-bottom: 1px solid var(--border);
    }}
    .nav-inner {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; padding-top: 12px; padding-bottom: 12px; }}
    .brand {{ font-weight: 800; font-size: 15px; letter-spacing: -0.01em; }}
    .nav-links {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }}
    .btn {{
      display: inline-flex; align-items: center; gap: 6px; padding: 7px 13px; border-radius: 9px;
      border: 1px solid var(--border); background: var(--secondary); color: var(--fg);
      font-size: 13px; font-weight: 600; cursor: pointer; transition: border-color 140ms, transform 140ms;
    }}
    .btn:hover {{ border-color: var(--primary); transform: translateY(-1px); }}
    .btn.primary {{ background: var(--primary); color: var(--primary-fg); border-color: var(--primary); }}
    .hero {{
      padding: 42px 0 28px;
      background: radial-gradient(circle at 18% 10%, color-mix(in srgb, var(--primary) 11%, transparent), transparent 55%),
                  radial-gradient(circle at 86% 20%, color-mix(in srgb, var(--accent) 10%, transparent), transparent 50%);
      border-bottom: 1px solid var(--border);
    }}
    .eyebrow {{ font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: var(--primary); }}
    h1 {{ font-size: clamp(26px, 4vw, 40px); line-height: 1.15; margin: 8px 0 12px; letter-spacing: -0.02em; }}
    .lead {{ font-size: 16px; color: var(--muted); max-width: 780px; margin: 0 0 18px; }}
    .flag-bar {{ display: flex; flex-wrap: wrap; gap: 7px; margin-bottom: 22px; }}
    .flag-svg {{ display: inline-block; vertical-align: -2px; border-radius: 2px; box-shadow: 0 0 0 1px rgba(0,0,0,0.16); }}
    .flag-pill {{
      display: inline-flex; align-items: center; gap: 6px; background: var(--card); border: 1px solid var(--border);
      border-radius: 999px; padding: 4px 10px; font-size: 12px; font-weight: 600;
    }}
    .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(145px, 1fr)); gap: 10px; margin-top: 22px; }}
    .stat {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 12px 14px; }}
    .stat-v {{ font-size: 24px; font-weight: 800; color: var(--primary); line-height: 1.1; }}
    .stat-l {{ font-size: 12px; color: var(--muted); margin-top: 3px; }}
    section.block {{ padding: 34px 0; }}
    h2 {{ font-size: 22px; margin: 0 0 6px; letter-spacing: -0.01em; }}
    .sub {{ color: var(--muted); font-size: 14px; margin: 0 0 18px; }}
    .cta-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 16px; }}
    .cta-card {{
      background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 20px;
      display: flex; flex-direction: column; gap: 10px; transition: border-color 150ms, transform 150ms, box-shadow 150ms;
    }}
    .cta-card:hover {{ border-color: var(--primary); transform: translateY(-2px); box-shadow: 0 10px 26px rgba(0,0,0,0.08); }}
    .tag {{ display: inline-block; align-self: flex-start; font-size: 11px; font-weight: 700; padding: 2px 9px; border-radius: 999px; background: var(--secondary); color: var(--primary); }}
    .cta-card h3 {{ margin: 0; font-size: 18px; }}
    .cta-card p {{ margin: 0; font-size: 13.5px; color: var(--muted); flex: 1; }}
    .houses-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 14px; }}
    .house-card {{
      background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 14px;
      display: flex; flex-direction: column; gap: 9px; transition: transform 140ms, border-color 140ms;
    }}
    .house-card:hover {{ transform: translateY(-2px); border-color: var(--primary); }}
    .house-top {{ display: flex; gap: 12px; align-items: flex-start; }}
    .house-top h3 {{ margin: 0; font-size: 15px; }}
    .house-top p {{ margin: 2px 0 6px; }}
    .flag-row {{ display: flex; gap: 5px; align-items: center; }}
    .house-route {{ margin: 0; border-top: 1px solid var(--border); padding-top: 8px; }}
    .muted {{ color: var(--muted); }}
    .xs {{ font-size: 12px; }}
    .gallery {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 14px; }}
    .photo-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; overflow: hidden; display: flex; flex-direction: column; }}
    .photo-card img {{ width: 100%; height: 220px; object-fit: cover; object-position: center top; background: var(--secondary); display: block; }}
    .photo-cap {{ padding: 11px 13px; }}
    .photo-cap strong {{ display: block; font-size: 14px; }}
    .photo-cap span {{ font-size: 12px; color: var(--muted); }}
    .highlight-box {{
      background: var(--card); border: 1px solid var(--border); border-left: 4px solid #dc2626;
      border-radius: 12px; padding: 16px 18px; margin-top: 16px; font-size: 13.5px;
    }}
    footer {{
      border-top: 1px solid var(--border); padding: 26px 0 38px; color: var(--muted); font-size: 12.5px;
      background: var(--card);
    }}
    .foot-row {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; }}
    img {{ max-width: 100%; }}
    @media (max-width: 640px) {{
      header.nav {{ position: static; }}
      .nav-inner {{ padding-top: 10px; padding-bottom: 10px; gap: 8px; }}
      header.nav .nav-links {{ flex-wrap: nowrap; overflow-x: auto; width: 100%; padding-bottom: 2px; -webkit-overflow-scrolling: touch; scrollbar-width: none; }}
      header.nav .nav-links .btn {{ flex: 0 0 auto; }}
      .hero {{ padding: 26px 0 20px; }}
      .lead {{ font-size: 15px; }}
      .hero .nav-links .btn {{ flex: 1 1 100%; justify-content: center; }}
      .foot-row .nav-links .btn {{ flex: 1 1 auto; justify-content: center; }}
    }}
  </style>
</head>
<body>
  <header class="nav">
    <div class="wrap nav-inner">
      <a href="index.html" class="brand">Corradi &amp; Bustamante · 1364–2026</a>
      <nav class="nav-links">
        <a href="grafo_genealogico.html" class="btn primary">Atlas &amp; Grafo Interativo</a>
        <a href="visualizacao_arvore.html" class="btn">Árvore &amp; Fichas GPS</a>
        <a href="relatorio.html" class="btn">Relatório Histórico</a>
        <a href="00_master/arvore_mestra.ged" download class="btn">Baixar GEDCOM</a>
        <button id="themeBtn" class="btn" type="button">Tema</button>
      </nav>
    </div>
  </header>

  <section class="hero">
    <div class="wrap">
      <div class="eyebrow">Arquivo Histórico &amp; Genealogia Documental (Padrão GPS)</div>
      <h1>História e Raízes das Famílias Corradi &amp; Bustamante</h1>
      <p class="lead">
        Uma jornada documentada de <strong>662 anos</strong> conectando Itaúna (MG) às montanhas dos
        <em>XIII Comuni Cimbri</em> sob o Império Austríaco (Verona), às Astúrias medievais (1364),
        à Antuérpia flamenga (1643) e aos solares portugueses do Minho, Porto e Ilha da Madeira.
      </p>
      <p style="margin:4px 0 10px;font-size:14px;color:var(--muted);">Pesquisa e site feitos por <strong style="color:var(--fg);">Luca Bustamante Corradi</strong></p>
      <div class="flag-bar">{all_flags}</div>
      <div class="nav-links">
        <a href="grafo_genealogico.html" class="btn primary">Explorar o Grafo &amp; Heráldica →</a>
        <a href="visualizacao_arvore.html" class="btn">Abrir Navegador de Dossiês</a>
        <a href="relatorio.html" class="btn">Ler Relatório Executivo</a>
      </div>

      <div class="stats">
        <div class="stat"><div class="stat-v">{n_ind}</div><div class="stat-l">Ancestrais mapeados ({n_conf} confirmados)</div></div>
        <div class="stat"><div class="stat-v">22</div><div class="stat-l">Gerações documentadas (1364–2026)</div></div>
        <div class="stat"><div class="stat-v">{n_fam}</div><div class="stat-l">Núcleos familiares estruturados</div></div>
        <div class="stat"><div class="stat-v">7</div><div class="stat-l">Grandes Casas ascendentes</div></div>
        <div class="stat"><div class="stat-v">{n_src}</div><div class="stat-l">Fontes primárias e arquivísticas</div></div>
        <div class="stat"><div class="stat-v">6</div><div class="stat-l">Países &amp; soberanias históricas</div></div>
      </div>
    </div>
  </section>

  <section class="block">
    <div class="wrap">
      <h2>Explore o Acervo Familiar</h2>
      <p class="sub">Escolha a melhor forma de navegar pela árvore no computador ou celular.</p>
      <div class="cta-grid">
        <a href="grafo_genealogico.html" class="cta-card">
          <span class="tag">Visualização Principal</span>
          <h3>Atlas &amp; Grafo Interativo por Casas</h3>
          <p>Nós flutuantes divididos em 7 faixas ascendentes limpas, escudos heráldicos clicáveis, bandeirinhas por geração, mapa Europa ↔ Brasil (1364–2026) e mitos fundacionais.</p>
          <span class="btn primary" style="align-self:flex-start;">Abrir Grafo Interativo →</span>
        </a>
        <a href="visualizacao_arvore.html" class="cta-card">
          <span class="tag">Pesquisa &amp; Provas GPS</span>
          <h3>Árvore Completa &amp; Dossiês</h3>
          <p>Busque qualquer um dos {n_ind} indivíduos por nome, geração, ramo ou cidade; consulte eventos, notas críticas, conflitos resolvidos e citações exatas de fontes.</p>
          <span class="btn" style="align-self:flex-start;">Abrir Navegador de Fichas →</span>
        </a>
        <a href="relatorio.html" class="cta-card">
          <span class="tag">Leitura &amp; Impressão PDF</span>
          <h3>Relatório Histórico Narrativo</h3>
          <p>A narrativa completa por ramo familiar: a chegada no Vapor <em>Tibet</em> (02/05/1888), o legado médico do Dr. Antônio Bustamante em Itaúna, os Fortes Bustamante (1364) e os Caldeira Brant.</p>
          <span class="btn" style="align-self:flex-start;">Ler Relatório Completo →</span>
        </a>
      </div>
    </div>
  </section>

  <section class="block" style="padding-top:8px;">
    <div class="wrap">
      <h2>As 7 Casas Ascendentes &amp; Heráldica</h2>
      <p class="sub">Clique em qualquer Casa para abrir o grafo interativo com os brasões detalhados, mitos fundacionais e avaliação crítica GPS.</p>
      <div class="houses-grid">
        {"".join(houses_cards)}
      </div>

      <div class="highlight-box">
        <strong>🇦🇹 Destaque Histórico — A Raiz Austríaca dos Corradi:</strong>
        A memória familiar de que os Corradi vieram da <strong>Áustria</strong> tem lastro geopolítico real:
        <strong>Roverè Veronese</strong> (<em>Roverè di Velo</em>), onde nasceram Marcellino Corradi (*21/02/1857),
        Maria Vereconda Corlaiti (*16/01/1860), seus pais (*1830–1835) e avós, foi o 1º dos <em>Tredici Comuni Cimbri</em>
        (colônia germânica bávaro-tirolesa de 1287) e integrou o <strong>Império Austríaco (1815–1866)</strong>!
        Em <strong>02/05/1888</strong> (11 dias antes da Lei Áurea), desembarcaram no Rio de Janeiro a bordo do <strong>Vapor <em>Tibet</em></strong>.
      </div>
    </div>
  </section>

  <section class="block" style="padding-top:8px;">
    <div class="wrap">
      <h2>Retratos &amp; Documentos Primários do Acervo</h2>
      <p class="sub">Fotografias históricas verificadas e documento original de desembarque preservados no repositório.</p>
      <div class="gallery">
        <figure class="photo-card" style="margin:0;">
          <img src="01_fontes_brutas/certidoes_e_registros/retratos_historicos/I005_glaucio_bustamante_crop.jpg" alt="Gláucio Nogueira Bustamante" />
          <figcaption class="photo-cap">
            <strong>Gláucio Nogueira Bustamante (I005)</strong>
            <span>Itaúna, MG · Mapa da Diversidade Cultural (S012)</span>
          </figcaption>
        </figure>
        <figure class="photo-card" style="margin:0;">
          <img src="01_fontes_brutas/certidoes_e_registros/retratos_historicos/I181_dr_antonio_bustamante_1933_crop.jpg" alt="Dr. Antônio Bustamante da Costa" />
          <figcaption class="photo-cap">
            <strong>Dr. Antônio Bustamante da Costa (I181)</strong>
            <span>Médico em Itaúna · Foto de 10/11/1933, ITA VOX (S033)</span>
          </figcaption>
        </figure>
        <figure class="photo-card" style="margin:0;">
          <img src="01_fontes_brutas/certidoes_e_registros/retratos_historicos/I192_major_antonio_luiz_1919_crop.jpg" alt="Major Antônio Luiz de Oliveira Vilela" />
          <figcaption class="photo-cap">
            <strong>Major Antônio Luiz de Oliveira Vilela (I192)</strong>
            <span>Itaguara / Itaúna · Out/1919, SECULT-MG (S022)</span>
          </figcaption>
        </figure>
        <figure class="photo-card" style="margin:0;">
          <img src="01_fontes_brutas/imigracao_e_arquivos/acervo_familiar_imigracao_corradi/manifesto_bordo_marcellino_corradi_1888.png" alt="Manifesto do Vapor Tibet 1888" style="object-position:center;" />
          <figcaption class="photo-cap">
            <strong>Manifesto do Vapor <em>Tibet</em> (02/05/1888)</strong>
            <span>Marcellino Corradi (31), Vereconda (28), Teresa, Virgílio e Orázio (S036)</span>
          </figcaption>
        </figure>
      </div>
    </div>
  </section>

  <footer>
    <div class="wrap foot-row">
      <div>
        <strong>Arquivo Genealógico Corradi &amp; Bustamante</strong> · Metodologia <em>Genealogical Proof Standard (GPS)</em>:
        distinção rigorosa entre fatos confirmados, evidências prováveis e mitos/hipóteses.
        <div style="margin-top:6px;font-size:13.5px;color:var(--fg);">Feito por <strong>Luca Bustamante Corradi</strong> ❤️</div>
      </div>
      <div class="nav-links">
        <a href="00_master/arvore_mestra.ged" download class="btn">GEDCOM 5.5.1 (.ged)</a>
        <a href="00_master/database.json" class="btn">Banco JSON</a>
        <a href="https://github.com/iron-corr/genealogia" target="_blank" rel="noopener" class="btn">Repositório GitHub</a>
      </div>
    </div>
  </footer>

  <script>
    const btn = document.getElementById('themeBtn');
    if (localStorage.getItem('theme') === 'dark') document.documentElement.classList.add('dark');
    btn.addEventListener('click', () => {{
      document.documentElement.classList.toggle('dark');
      localStorage.setItem('theme', document.documentElement.classList.contains('dark') ? 'dark' : 'light');
    }});
  </script>
</body>
</html>
"""


def build_relatorio_html(md_text: str) -> str:
    body_html, toc = markdown_to_html(md_text)
    toc_links = "".join(f'<a href="#{a}">{html.escape(t.replace('`', ''))}</a>' for a, t in toc)
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Relatório Genealógico — Famílias Corradi &amp; Bustamante (1364–2026)</title>
  <style>
    :root {{
      --bg: #f6f4ee; --card: #ffffff; --border: #ddd8cc; --fg: #181c20;
      --muted: #58626e; --primary: #1f5c87; --secondary: #ece8de;
    }}
    html.dark {{
      --bg: #0d1218; --card: #141c24; --border: #263342; --fg: #e6edf3;
      --muted: #8b98a6; --primary: #58a6ff; --secondary: #1e2834;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: Georgia, "Times New Roman", serif; background: var(--bg); color: var(--fg); line-height: 1.72; }}
    header.nav {{
      position: sticky; top: 0; z-index: 20; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: color-mix(in srgb, var(--card) 94%, transparent); backdrop-filter: blur(8px);
      border-bottom: 1px solid var(--border); padding: 10px 16px;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px;
    }}
    .btn {{
      display: inline-flex; align-items: center; gap: 5px; padding: 6px 11px; border-radius: 8px;
      border: 1px solid var(--border); background: var(--secondary); color: var(--fg);
      font-size: 12.5px; font-weight: 600; text-decoration: none; cursor: pointer;
    }}
    .btn:hover {{ border-color: var(--primary); }}
    .layout {{ max-width: 1120px; margin: 22px auto; padding: 0 16px 48px; display: grid; grid-template-columns: 240px 1fr; gap: 22px; }}
    aside.toc {{
      position: sticky; top: 64px; align-self: start; background: var(--card); border: 1px solid var(--border);
      border-radius: 12px; padding: 14px; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      max-height: calc(100vh - 88px); overflow-y: auto;
    }}
    aside.toc h4 {{ margin: 0 0 8px; font-size: 12px; text-transform: uppercase; color: var(--muted); }}
    aside.toc a {{ display: block; padding: 4px 0; font-size: 12.5px; color: var(--fg); text-decoration: none; border-bottom: 1px dashed var(--border); }}
    aside.toc a:hover {{ color: var(--primary); }}
    article {{ background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 28px 34px; min-width: 0; }}
    article, article code, article a, article em {{ overflow-wrap: anywhere; word-break: normal; }}
    article img {{ max-width: 100%; height: auto; }}
    h1, h2, h3, h4 {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; line-height: 1.25; }}
    h1 {{ font-size: 28px; margin-top: 0; }}
    h2 {{ font-size: 20px; margin-top: 32px; padding-bottom: 6px; border-bottom: 2px solid var(--border); color: var(--primary); }}
    h3 {{ font-size: 16.5px; margin-top: 22px; }}
    code {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.88em; background: var(--secondary); padding: 1px 5px; border-radius: 4px; }}
    blockquote {{ margin: 14px 0; padding: 10px 16px; border-left: 4px solid var(--primary); background: var(--bg); border-radius: 0 8px 8px 0; font-style: italic; }}
    .tbl-wrap {{ overflow-x: auto; margin: 16px 0; }}
    table {{ width: 100%; border-collapse: collapse; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; font-size: 13px; }}
    th, td {{ border: 1px solid var(--border); padding: 7px 10px; text-align: left; vertical-align: top; }}
    th {{ background: var(--secondary); font-weight: 700; }}
    hr {{ border: none; border-top: 1px solid var(--border); margin: 26px 0; }}
    a {{ color: var(--primary); }}
    @media (max-width: 860px) {{
      .layout {{ grid-template-columns: 1fr; }}
      aside.toc {{ position: static; max-height: none; }}
      article {{ padding: 20px 16px; }}
      .layout {{ margin: 12px auto; padding: 0 10px 32px; gap: 12px; }}
      h1 {{ font-size: 23px; }}
      header.nav {{ position: static; }}
      header.nav > div {{ flex-wrap: nowrap !important; overflow-x: auto; max-width: 100%; }}
      header.nav .btn {{ flex: 0 0 auto; }}
    }}
    @media print {{
      header.nav, aside.toc {{ display: none !important; }}
      .layout {{ display: block; margin: 0; padding: 0; }}
      article {{ border: none; padding: 0; }}
    }}
  </style>
</head>
<body>
  <header class="nav">
    <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
      <a href="index.html" class="btn">← Portal da Família</a>
      <a href="grafo_genealogico.html" class="btn">Atlas &amp; Grafo</a>
      <a href="visualizacao_arvore.html" class="btn">Árvore &amp; Fichas</a>
    </div>
    <div style="display:flex;gap:8px;">
      <button onclick="window.print()" class="btn" type="button">Imprimir / Salvar PDF</button>
      <button id="themeBtn" class="btn" type="button">Tema</button>
    </div>
  </header>

  <div class="layout">
    <aside class="toc">
      <h4>Sumário</h4>
      {toc_links}
    </aside>
    <article>{body_html}
      <hr />
      <p style="text-align:center;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;font-size:13.5px;color:var(--muted);">
        Feito por <strong style="color:var(--fg);">Luca Bustamante Corradi</strong> ❤️ · Arquivo Genealógico Corradi &amp; Bustamante
      </p>
    </article>
  </div>

  <script>
    if (localStorage.getItem('theme') === 'dark') document.documentElement.classList.add('dark');
    document.getElementById('themeBtn').addEventListener('click', () => {{
      document.documentElement.classList.toggle('dark');
      localStorage.setItem('theme', document.documentElement.classList.contains('dark') ? 'dark' : 'light');
    }});
  </script>
</body>
</html>
"""


def main() -> None:
    db = json.loads(DB_PATH.read_text(encoding="utf-8"))
    index_html = build_index_html(db)
    INDEX_OUT.write_text(index_html, encoding="utf-8")

    rel_html = build_relatorio_html(RELATORIO_MD.read_text(encoding="utf-8"))
    RELATORIO_OUT.write_text(rel_html, encoding="utf-8")

    NOJEKYLL_OUT.write_text("", encoding="utf-8")
    print(
        f"Site gerado com sucesso: {INDEX_OUT.name} ({len(index_html):,} bytes), "
        f"{RELATORIO_OUT.name} ({len(rel_html):,} bytes) e .nojekyll."
    )


if __name__ == "__main__":
    main()
