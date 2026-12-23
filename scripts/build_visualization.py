#!/usr/bin/env python3
"""
Gera visualizacao_arvore.html (aplicação web local 100% autônoma/offline) diretamente a partir
de 00_master/database.json, permitindo navegação interativa da árvore ascendente (22 gerações,
1364–2026), busca de todos os 249 indivíduos, filtros GPS, conflitos, hipóteses e fontes.

Uso:
    python3 scripts/build_visualization.py
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = REPO_ROOT / "00_master" / "database.json"
OUT_PATH = REPO_ROOT / "visualizacao_arvore.html"


def build_compact_payload(db: dict) -> dict:
    """Prepara payload completo e limpo de database.json para embutir no HTML."""
    # Computa pertinência aos ramos-âncora I001 e I002
    fam_by_child: dict[str, list[dict]] = {}
    for f in db.get("families", []):
        for cid in f.get("children_ids", []):
            fam_by_child.setdefault(cid, []).append(f)

    def reachable(root: str) -> set[str]:
        seen: set[str] = set()
        stack = [root]
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            for f in fam_by_child.get(cur, []):
                for k in ("husband_id", "wife_id"):
                    if f.get(k):
                        stack.append(f[k])
        return seen

    r1 = reachable("I001")
    r2 = reachable("I002")

    individuals = []
    for p in db["individuals"]:
        pid = p["id"]
        side = "I001" if pid in r1 else ("I002" if pid in r2 else "I002")
        individuals.append({
            "id": pid,
            "full_name": p["full_name"],
            "branch": p.get("branch") or "",
            "generation": p.get("generation", 0),
            "sex": p.get("sex", "U"),
            "status": p.get("status", "PROVAVEL"),
            "is_living": p.get("is_living", "UNKNOWN"),
            "side": side,
            "name_variants": p.get("name_variants", []),
            "dossier_path": p.get("dossier_path", ""),
            "external_ids": p.get("external_ids", {}),
            "events": [
                {
                    "type": ev.get("type", "EVEN"),
                    "date": ev.get("date") or "",
                    "place": ev.get("place") or "",
                    "status": ev.get("status", "PROVAVEL"),
                    "description": ev.get("description") or "",
                    "source_ids": ev.get("source_ids", []),
                }
                for ev in p.get("events", [])
            ],
            "notes": p.get("notes", []),
            "source_ids": p.get("source_ids", []),
        })

    families = [
        {
            "id": f["id"],
            "husband_id": f.get("husband_id"),
            "wife_id": f.get("wife_id"),
            "children_ids": f.get("children_ids", []),
            "status": f.get("status", "PROVAVEL"),
            "events": [
                {
                    "type": ev.get("type", "MARR"),
                    "date": ev.get("date") or "",
                    "place": ev.get("place") or "",
                    "status": ev.get("status", "PROVAVEL"),
                    "description": ev.get("description") or "",
                    "source_ids": ev.get("source_ids", []),
                }
                for ev in f.get("events", [])
            ],
            "source_ids": f.get("source_ids", []),
        }
        for f in db.get("families", [])
    ]

    return {
        "metadata": {
            "project_name": db["metadata"]["project_name"],
            "updated_at": db["metadata"]["updated_at"],
            "schema_version": db["metadata"]["schema_version"],
        },
        "individuals": individuals,
        "families": families,
        "sources": db.get("sources", []),
        "conflicts": db.get("conflicts", []),
        "hypotheses": db.get("hypothesized_relations", []),
    }


def render_html(payload: dict, mode: str = "standalone_offline") -> str:
    """
    mode == 'standalone_offline': HTML 100% offline com CSS próprio e alternância Claro/Escuro (para o repositório local).
    mode == 'antigravity_artifact': HTML seguindo a skill generative_ui (Tailwind allowlisted + variáveis semânticas var(--...)).
    """
    json_blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    if mode == "antigravity_artifact":
        head_assets = """  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
  <style>
    .tree-branch { position: relative; }
    .tree-node-card { transition: border-color 140ms ease, transform 140ms ease; }
    .tree-node-card:hover { transform: translateY(-1px); border-color: var(--primary); }
    .status-CONFIRMADO { background: color-mix(in srgb, var(--success) 16%, transparent); color: var(--success); border: 1px solid color-mix(in srgb, var(--success) 40%, transparent); }
    .status-PROVAVEL { background: color-mix(in srgb, var(--warning) 16%, transparent); color: var(--warning); border: 1px solid color-mix(in srgb, var(--warning) 40%, transparent); }
    .status-HIPOTESE { background: color-mix(in srgb, var(--error) 16%, transparent); color: var(--error); border: 1px solid color-mix(in srgb, var(--error) 40%, transparent); }
    .badge-RESOLVIDO { background: color-mix(in srgb, var(--success) 16%, transparent); color: var(--success); }
    .badge-PREFERENCIA_PRIMARIA, .badge-ABERTO_PREFERENCIA_PRIMARIA { background: color-mix(in srgb, var(--primary) 16%, transparent); color: var(--primary); }
    .badge-ABERTO { background: color-mix(in srgb, var(--warning) 16%, transparent); color: var(--warning); }
    .pedigree-line { border-left: 2px solid var(--border); padding-left: 14px; margin-left: 10px; }
  </style>"""
        theme_btn = ""
        body_cls = "bg-[var(--background)] text-[var(--foreground)] antialiased min-h-screen"
    else:
        head_assets = """  <style>
    :root {
      --background: #f8f7f4;
      --card: #ffffff;
      --sidebar: #f2f0eb;
      --border: #e2dfd7;
      --card-border: #e2dfd7;
      --foreground: #1b1f23;
      --muted-foreground: #586069;
      --primary: #1f5c87;
      --primary-foreground: #ffffff;
      --secondary: #eae7df;
      --secondary-foreground: #1b1f23;
      --link: #1f5c87;
      --success: #1a7f37;
      --warning: #9a6700;
      --error: #cf222e;
    }
    html.dark {
      --background: #0f1419;
      --card: #161d24;
      --sidebar: #131920;
      --border: #2a3440;
      --card-border: #2a3440;
      --foreground: #e6edf3;
      --muted-foreground: #8b949e;
      --primary: #58a6ff;
      --primary-foreground: #0b1117;
      --secondary: #212b36;
      --secondary-foreground: #e6edf3;
      --link: #58a6ff;
      --success: #3fb950;
      --warning: #d29922;
      --error: #f85149;
    }
    * { box-sizing: border-box; }
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif; font-size: 14px; background: var(--background); color: var(--foreground); line-height: 1.45; }
    .max-w-7xl { max-width: 1280px; margin: 0 auto; }
    .px-4 { padding-left: 16px; padding-right: 16px; }
    .py-4 { padding-top: 16px; padding-bottom: 16px; }
    .p-3 { padding: 12px; } .p-4 { padding: 16px; } .p-2 { padding: 8px; }
    .px-3 { padding-left: 12px; padding-right: 12px; } .py-1\\.5 { padding-top: 6px; padding-bottom: 6px; }
    .px-2 { padding-left: 8px; padding-right: 8px; } .py-0\\.5 { padding-top: 2px; padding-bottom: 2px; }
    .mb-2 { margin-bottom: 8px; } .mb-3 { margin-bottom: 12px; } .mb-4 { margin-bottom: 16px; } .mt-1 { margin-top: 4px; } .mt-2 { margin-top: 8px; } .mt-3 { margin-top: 12px; }
    .flex { display: flex; } .flex-wrap { flex-wrap: wrap; } .flex-col { flex-direction: column; } .items-center { align-items: center; } .items-start { align-items: flex-start; } .justify-between { justify-content: space-between; }
    .gap-1\\.5 { gap: 6px; } .gap-2 { gap: 8px; } .gap-3 { gap: 12px; } .gap-4 { gap: 16px; }
    .grid { display: grid; } .grid-cols-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); } .grid-cols-1 { grid-template-columns: 1fr; }
    @media (min-width: 640px) { .sm\\:grid-cols-5 { grid-template-columns: repeat(5, minmax(0, 1fr)); } .sm\\:grid-cols-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    @media (min-width: 1024px) { .lg\\:grid-cols-12 { grid-template-columns: repeat(12, minmax(0, 1fr)); } .lg\\:col-span-7 { grid-column: span 7 / span 7; } .lg\\:col-span-5 { grid-column: span 5 / span 5; } .lg\\:sticky { position: sticky; } .lg\\:top-4 { top: 16px; } .lg\\:max-h-\\[calc\\(100vh-2rem\\)\\] { max-height: calc(100vh - 2rem); } }
    .rounded-xl { border-radius: 12px; } .rounded-lg { border-radius: 8px; } .rounded-full { border-radius: 9999px; } .rounded { border-radius: 6px; }
    .border { border: 1px solid var(--border); } .border-b { border-bottom: 1px solid var(--border); } .border-t { border-top: 1px solid var(--border); }
    .bg-card { background: var(--card); } .bg-secondary { background: var(--secondary); } .bg-bg { background: var(--background); }
    .text-xs { font-size: 12px; } .text-sm { font-size: 13.5px; } .text-base { font-size: 15px; } .text-lg { font-size: 18px; } .text-xl { font-size: 20px; } .text-2xl { font-size: 22px; }
    .font-bold { font-weight: 700; } .font-semibold { font-weight: 600; } .font-medium { font-weight: 500; } .font-mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
    .text-muted { color: var(--muted-foreground); } .text-primary { color: var(--primary); } .text-link { color: var(--link); }
    .w-full { width: 100%; } .min-w-0 { min-width: 0; } .overflow-x-auto { overflow-x: auto; } .overflow-y-auto { overflow-y: auto; } .whitespace-nowrap { white-space: nowrap; }
    .space-y-2 > * + * { margin-top: 8px; } .space-y-3 > * + * { margin-top: 12px; } .space-y-4 > * + * { margin-top: 16px; }
    .cursor-pointer { cursor: pointer; }
    button, select, input { font: inherit; color: inherit; }
    .btn { background: var(--secondary); border: 1px solid var(--border); border-radius: 8px; padding: 6px 11px; cursor: pointer; font-size: 12px; font-weight: 500; }
    .btn:hover { border-color: var(--primary); }
    .btn-active, .btn-primary { background: var(--primary); color: var(--primary-foreground); border-color: var(--primary); }
    .input { background: var(--background); border: 1px solid var(--border); border-radius: 8px; padding: 7px 10px; font-size: 13px; }
    .tree-node-card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 9px 12px; cursor: pointer; transition: border-color 140ms ease, transform 140ms ease; }
    .tree-node-card:hover { transform: translateY(-1px); border-color: var(--primary); }
    .tree-node-card.selected { border-color: var(--primary); box-shadow: 0 0 0 2px color-mix(in srgb, var(--primary) 25%, transparent); }
    .pedigree-line { border-left: 2px solid var(--border); padding-left: 14px; margin-left: 10px; margin-top: 6px; }
    .status-CONFIRMADO { background: color-mix(in srgb, var(--success) 15%, transparent); color: var(--success); border: 1px solid color-mix(in srgb, var(--success) 38%, transparent); }
    .status-PROVAVEL { background: color-mix(in srgb, var(--warning) 15%, transparent); color: var(--warning); border: 1px solid color-mix(in srgb, var(--warning) 38%, transparent); }
    .status-HIPOTESE { background: color-mix(in srgb, var(--error) 15%, transparent); color: var(--error); border: 1px solid color-mix(in srgb, var(--error) 38%, transparent); }
    .badge-RESOLVIDO { background: color-mix(in srgb, var(--success) 15%, transparent); color: var(--success); }
    .badge-PREFERENCIA_PRIMARIA, .badge-ABERTO_PREFERENCIA_PRIMARIA { background: color-mix(in srgb, var(--primary) 15%, transparent); color: var(--primary); }
    .badge-ABERTO { background: color-mix(in srgb, var(--warning) 15%, transparent); color: var(--warning); }
    .hidden { display: none !important; }
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,0.55); z-index: 50; display: flex; align-items: flex-end; justify-content: center; padding: 12px; }
    .modal-sheet { background: var(--card); border: 1px solid var(--border); border-radius: 14px; width: 100%; max-width: 640px; max-height: 88vh; overflow-y: auto; padding: 16px; }
    .input, select { max-width: 100%; min-width: 0; text-overflow: ellipsis; }
    .flex-wrap > .flex, .flex-wrap > div { max-width: 100%; min-width: 0; }
    @media (max-width: 640px) { #treeRootSelect { flex: 1 1 100%; width: 100%; } }
    .tree-node-card, .modal-sheet, main, aside { overflow-wrap: anywhere; }
    html, body { overflow-x: hidden; }
    @media (max-width: 640px) {
      .px-4 { padding-left: 10px; padding-right: 10px; }
      .p-4 { padding: 12px; }
      .text-2xl { font-size: 19px; }
      .pedigree-line { padding-left: 8px; margin-left: 4px; }
      .btn, .input { font-size: 13px; padding: 8px 11px; }
    }
  </style>"""
        theme_btn = '<a href="index.html" class="btn text-xs" style="text-decoration:none;color:inherit;">← Portal</a><button id="themeToggle" class="btn text-xs">Alternar Tema</button>'
        body_cls = ""

    # Classes compatíveis tanto com Tailwind (artifact) quanto com utilitários locais (offline)
    is_tw = mode == "antigravity_artifact"
    card_cls = "bg-[var(--card)] border border-[var(--border)] rounded-xl" if is_tw else "bg-card border rounded-xl"
    subcard_cls = "bg-[var(--background)] border border-[var(--border)] rounded-lg" if is_tw else "bg-bg border rounded-lg"
    muted_cls = "text-[var(--muted-foreground)]" if is_tw else "text-muted"
    btn_cls = "bg-[var(--secondary)] text-[var(--secondary-foreground)] border border-[var(--border)] rounded-lg px-3 py-1.5 text-xs font-medium cursor-pointer hover:border-[var(--primary)]" if is_tw else "btn"
    btn_pri = "bg-[var(--primary)] text-[var(--primary-foreground)] border border-[var(--primary)] rounded-lg px-3 py-1.5 text-xs font-medium cursor-pointer" if is_tw else "btn btn-primary"
    inp_cls = "bg-[var(--background)] text-[var(--foreground)] border border-[var(--border)] rounded-lg px-3 py-1.5 text-xs" if is_tw else "input"
    modal_bg = "fixed inset-0 bg-black/60 z-50 flex items-end justify-center p-3" if is_tw else "modal-backdrop"
    modal_box = "bg-[var(--card)] border border-[var(--border)] rounded-xl w-full max-w-2xl max-h-[88vh] overflow-y-auto p-4" if is_tw else "modal-sheet"

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Árvore Genealógica Interativa — Famílias Corradi &amp; Bustamante (1364–2026)</title>
{head_assets}
</head>
<body class="{body_cls}">
  <div class="max-w-7xl px-4 py-4 space-y-4">
    <!-- Cabeçalho -->
    <header class="{card_cls} p-4">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div class="min-w-0">
          <div class="text-xs font-semibold uppercase tracking-wide {muted_cls}">Arquivo Histórico Familiar · Genealogical Proof Standard (GPS)</div>
          <h1 class="text-xl font-bold mt-1">Árvore Genealógica — Famílias Corradi &amp; Bustamante</h1>
          <p class="text-xs {muted_cls} mt-1">Arco documental de <strong>10/08/1364</strong> (Astúrias) a <strong>2026</strong> (Itaúna, MG) · 22 gerações contínuas · Atualizado em 23/12/2026</p>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          {theme_btn}
        </div>
      </div>

      <!-- KPIs -->
      <div id="kpiGrid" class="grid grid-cols-2 sm:grid-cols-5 gap-2 mt-3"></div>
    </header>

    <!-- Navegação por Abas -->
    <nav class="flex items-center gap-2 overflow-x-auto whitespace-nowrap pb-1" aria-label="Modos de visualização">
      <button data-tab="tree" class="tab-btn {btn_pri}">Árvore Ascendente</button>
      <button data-tab="directory" class="tab-btn {btn_cls}">Diretório &amp; Gerações (249)</button>
      <button data-tab="conflicts" class="tab-btn {btn_cls}">Conflitos &amp; Hipóteses (19)</button>
      <button data-tab="sources" class="tab-btn {btn_cls}">Fontes Catalogadas (36)</button>
    </nav>

    <!-- Layout Principal (Mestre + Inspetor de Dossiê) -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
      <main class="lg:col-span-7 space-y-3 min-w-0">

        <!-- ABA 1: ÁRVORE ASCENDENTE -->
        <section id="tab-tree" class="{card_cls} p-4 space-y-3">
          <div class="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-[var(--border)]">
            <div class="flex flex-wrap items-center gap-2">
              <label class="text-xs {muted_cls} font-medium">Raiz:</label>
              <select id="treeRootSelect" class="{inp_cls}"></select>
              <label class="text-xs {muted_cls} font-medium">Profundidade:</label>
              <select id="treeDepthSelect" class="{inp_cls}">
                <option value="3">3 gerações</option>
                <option value="5" selected>5 gerações</option>
                <option value="8">8 gerações</option>
                <option value="14">14 gerações</option>
                <option value="22">Todas (22 gerações)</option>
              </select>
            </div>
            <div class="flex items-center gap-1.5 text-xs">
              <span class="px-2 py-0.5 rounded-full status-CONFIRMADO">Confirmado</span>
              <span class="px-2 py-0.5 rounded-full status-PROVAVEL">Provável</span>
              <span class="px-2 py-0.5 rounded-full status-HIPOTESE">Hipótese</span>
            </div>
          </div>

          <!-- Atalhos Históricos -->
          <div class="space-y-1">
            <div class="text-xs {muted_cls} font-medium">Atalhos para ancestrais marcantes:</div>
            <div id="quickAnchors" class="flex flex-wrap gap-1.5"></div>
          </div>

          <!-- Renderização da Árvore -->
          <div id="treeContainer" class="space-y-2 overflow-x-auto pt-1"></div>
        </section>

        <!-- ABA 2: DIRETÓRIO & GERAÇÕES -->
        <section id="tab-directory" class="{card_cls} p-4 space-y-3 hidden">
          <div class="flex flex-wrap gap-2">
            <input id="searchInput" type="search" placeholder="Buscar por nome, ID (ex: I181), cidade, navio, ofício..." class="{inp_cls} flex-1 min-w-0 w-full" />
          </div>
          <div class="flex flex-wrap gap-2">
            <select id="filterSide" class="{inp_cls}">
              <option value="ALL">Todos os lados (249)</option>
              <option value="I001">Lado I001 — Corradi / Faria / Cabral / Nogueira</option>
              <option value="I002">Lado I002 — Bustamante / Mendes Nogueira / Oliveira Vilela</option>
            </select>
            <select id="filterStatus" class="{inp_cls}">
              <option value="ALL">Todos os status GPS</option>
              <option value="CONFIRMADO">Somente [CONFIRMADO]</option>
              <option value="PROVAVEL">Somente [PROVÁVEL]</option>
              <option value="HIPOTESE">Somente [HIPÓTESE]</option>
            </select>
            <select id="filterGen" class="{inp_cls}">
              <option value="ALL">Todas as gerações (0 a -22)</option>
            </select>
          </div>
          <div id="dirSummary" class="text-xs {muted_cls}"></div>
          <div id="dirList" class="space-y-2"></div>
        </section>

        <!-- ABA 3: CONFLITOS & HIPÓTESES -->
        <section id="tab-conflicts" class="{card_cls} p-4 space-y-4 hidden">
          <div>
            <h2 class="text-base font-bold mb-2">Conflitos Documentais Auditados (C001–C012)</h2>
            <div id="conflictsList" class="space-y-2"></div>
          </div>
          <div class="pt-3 border-t border-[var(--border)]">
            <h2 class="text-base font-bold mb-2">Hipóteses &amp; Lendas Segregadas (H004–H010)</h2>
            <div id="hypothesesList" class="space-y-2"></div>
          </div>
        </section>

        <!-- ABA 4: FONTES -->
        <section id="tab-sources" class="{card_cls} p-4 space-y-3 hidden">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <h2 class="text-base font-bold">Catálogo de Fontes (S001–S036)</h2>
            <input id="sourceSearch" type="search" placeholder="Filtrar fonte..." class="{inp_cls}" />
          </div>
          <div id="sourcesList" class="space-y-2"></div>
        </section>
      </main>

      <!-- INSPETOR DE DOSSIÊ (Desktop Sticky) -->
      <aside id="desktopDetail" class="lg:col-span-5 {card_cls} p-4 lg:sticky lg:top-4 lg:max-h-[calc(100vh-2rem)] overflow-y-auto min-w-0">
        <div id="detailContent"></div>
      </aside>
    </div>
  </div>

  <!-- Modal Mobile para Dossiê -->
  <div id="mobileModal" class="{modal_bg} hidden" role="dialog" aria-modal="true">
    <div class="{modal_box}">
      <div class="flex items-center justify-between pb-2 mb-3 border-b border-[var(--border)]">
        <span class="text-xs font-semibold uppercase {muted_cls}">Dossiê Individual</span>
        <button id="closeModalBtn" class="{btn_cls}">Fechar</button>
      </div>
      <div id="mobileDetailContent"></div>
    </div>
  </div>

  <script id="genealogy-data" type="application/json">{json_blob}</script>
  <script>
  (function() {{
    const DATA = JSON.parse(document.getElementById('genealogy-data').textContent);
    const IS_TW = {str(is_tw).lower()};
    const CARD_SUB = "{subcard_cls}";
    const MUTED = "{muted_cls}";
    const BTN = "{btn_cls}";
    const BTN_PRI = "{btn_pri}";

    const byId = Object.fromEntries(DATA.individuals.map(p => [p.id, p]));
    const srcById = Object.fromEntries(DATA.sources.map(s => [s.id, s]));
    const famsByChild = {{}};
    const famsBySpouse = {{}};
    DATA.families.forEach(f => {{
      (f.children_ids || []).forEach(c => (famsByChild[c] ||= []).push(f));
      if (f.husband_id) (famsBySpouse[f.husband_id] ||= []).push(f);
      if (f.wife_id) (famsBySpouse[f.wife_id] ||= []).push(f);
    }});

    const EV_LABELS = {{
      BIRT: 'Nascimento', BAPM: 'Batismo', DEAT: 'Óbito', BURI: 'Sepultamento',
      MARR: 'Casamento', IMMI: 'Imigração', OCCU: 'Ofício / Atuação', RESI: 'Residência',
      PROB: 'Inventário / Testamento', EVEN: 'Fato Histórico'
    }};

    const STATUS_LABEL = {{ CONFIRMADO: 'Confirmado', PROVAVEL: 'Provável', HIPOTESE: 'Hipótese' }};

    let state = {{
      tab: 'tree',
      treeRoot: 'I001',
      treeDepth: 5,
      selectedId: 'I001',
      search: '',
      side: 'ALL',
      status: 'ALL',
      gen: 'ALL',
      sourceFilter: ''
    }};

    function esc(str) {{
      return String(str ?? '').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
    }}

    function lifeSpan(p) {{
      const b = p.events.find(e => e.type === 'BIRT' || e.type === 'BAPM');
      const d = p.events.find(e => e.type === 'DEAT' || e.type === 'BURI');
      const parts = [];
      if (b && b.date) parts.push('*' + b.date);
      if (d && d.date) parts.push('†' + d.date);
      return parts.join(' · ');
    }}

    function primaryPlace(p) {{
      const ev = p.events.find(e => e.place);
      return ev ? ev.place : '';
    }}

    function badge(status) {{
      return `<span class="px-2 py-0.5 rounded-full text-xs font-medium whitespace-nowrap status-${{esc(status)}}">${{esc(STATUS_LABEL[status] || status)}}</span>`;
    }}

    // KPIs
    function renderKPIs() {{
      const conf = DATA.individuals.filter(p => p.status === 'CONFIRMADO').length;
      const prov = DATA.individuals.filter(p => p.status === 'PROVAVEL').length;
      const minGen = Math.min(...DATA.individuals.map(p => Number(p.generation) || 0));
      const items = [
        {{ label: 'Indivíduos', val: DATA.individuals.length, sub: `${{conf}} conf. · ${{prov}} prov.` }},
        {{ label: 'Famílias (FAM)', val: DATA.families.length, sub: '100% ramos conectados' }},
        {{ label: 'Profundidade', val: `${{Math.abs(minGen)}} ger.`, sub: '1364 (Astúrias) – 2026' }},
        {{ label: 'Fontes (SOUR)', val: DATA.sources.length, sub: 'Arquivos, imprensa e acervo' }},
        {{ label: 'Conflitos GPS', val: DATA.conflicts.length, sub: `${{DATA.conflicts.filter(c=>c.status==='RESOLVIDO').length}} resolvidos · ${{DATA.hypotheses.length}} hip.` }}
      ];
      document.getElementById('kpiGrid').innerHTML = items.map(k => `
        <div class="${{CARD_SUB}} p-3">
          <div class="text-xs ${{MUTED}}">${{esc(k.label)}}</div>
          <div class="text-lg font-bold mt-0.5">${{esc(k.val)}}</div>
          <div class="text-xs ${{MUTED}} mt-0.5">${{esc(k.sub)}}</div>
        </div>
      `).join('');
    }}

    // Quick Anchors & Root Selector
    const QUICK = [
      {{ id: 'I001', label: 'Alberto Jr. (I001)' }},
      {{ id: 'I002', label: 'Gláucia (I002)' }},
      {{ id: 'I011', label: 'Marcellino Corradi (Tibet 1888)' }},
      {{ id: 'I181', label: 'Dr. Antônio Bustamante' }},
      {{ id: 'I182', label: 'Raimunda "Nenzú"' }},
      {{ id: 'I246', label: 'João Nogueira de Faria' }},
      {{ id: 'I192', label: 'Maj. Antônio Luiz (Sagarana)' }},
      {{ id: 'I214', label: 'Antônio Vilela Frazão (1813)' }},
      {{ id: 'I234', label: 'Ambrósio Caldeira Brant' }},
      {{ id: 'I136', label: 'Juiz de Fora Luiz Fortes' }},
      {{ id: 'I163', label: 'Gonzalo Fuertes (1364)' }},
      {{ id: 'I030', label: 'Joaquim P. Barbosa Cabral' }},
      {{ id: 'I101', label: 'João do Prado (1597)' }}
    ];

    function initControls() {{
      const rootSel = document.getElementById('treeRootSelect');
      const sorted = [...DATA.individuals].sort((a,b) => (b.generation - a.generation) || a.id.localeCompare(b.id));
      rootSel.innerHTML = sorted.map(p =>
        `<option value="${{esc(p.id)}}">${{esc(p.id)}} — ${{esc(p.full_name)}} (Gen ${{p.generation}})</option>`
      ).join('');
      rootSel.value = state.treeRoot;
      rootSel.addEventListener('change', e => {{
        state.treeRoot = e.target.value;
        selectPerson(state.treeRoot, false);
        renderTree();
      }});

      document.getElementById('treeDepthSelect').addEventListener('change', e => {{
        state.treeDepth = Number(e.target.value);
        renderTree();
      }});

      document.getElementById('quickAnchors').innerHTML = QUICK.filter(q => byId[q.id]).map(q =>
        `<button data-jump="${{esc(q.id)}}" class="${{BTN}}">${{esc(q.label)}}</button>`
      ).join('');
      document.getElementById('quickAnchors').addEventListener('click', e => {{
        const btn = e.target.closest('[data-jump]');
        if (!btn) return;
        const id = btn.getAttribute('data-jump');
        state.treeRoot = id;
        rootSel.value = id;
        selectPerson(id, false);
        renderTree();
      }});

      const gens = [...new Set(DATA.individuals.map(p => p.generation))].sort((a,b) => b - a);
      document.getElementById('filterGen').innerHTML = '<option value="ALL">Todas as gerações (0 a -22)</option>' +
        gens.map(g => `<option value="${{g}}">Geração ${{g}} (${{DATA.individuals.filter(p=>p.generation===g).length}})</option>`).join('');

      document.getElementById('searchInput').addEventListener('input', e => {{ state.search = e.target.value.trim().toLowerCase(); renderDirectory(); }});
      document.getElementById('filterSide').addEventListener('change', e => {{ state.side = e.target.value; renderDirectory(); }});
      document.getElementById('filterStatus').addEventListener('change', e => {{ state.status = e.target.value; renderDirectory(); }});
      document.getElementById('filterGen').addEventListener('change', e => {{ state.gen = e.target.value; renderDirectory(); }});
      document.getElementById('sourceSearch').addEventListener('input', e => {{ state.sourceFilter = e.target.value.trim().toLowerCase(); renderSources(); }});

      // Tabs
      document.querySelectorAll('.tab-btn').forEach(btn => {{
        btn.addEventListener('click', () => {{
          const tab = btn.getAttribute('data-tab');
          state.tab = tab;
          document.querySelectorAll('.tab-btn').forEach(b => {{
            b.className = 'tab-btn ' + (b.getAttribute('data-tab') === tab ? BTN_PRI : BTN);
          }});
          ['tree', 'directory', 'conflicts', 'sources'].forEach(t => {{
            document.getElementById('tab-' + t).classList.toggle('hidden', t !== tab);
          }});
        }});
      }});

      // Mobile modal close
      const modal = document.getElementById('mobileModal');
      document.getElementById('closeModalBtn').addEventListener('click', () => modal.classList.add('hidden'));
      modal.addEventListener('click', e => {{ if (e.target === modal) modal.classList.add('hidden'); }});

      // Theme toggle (offline copy)
      const tBtn = document.getElementById('themeToggle');
      if (tBtn) {{
        tBtn.addEventListener('click', () => document.documentElement.classList.toggle('dark'));
      }}
    }}

    // Pedigree Tree Renderer (Ascendente recursivo seguro contra ciclos)
    function renderPedigreeNode(id, depth, roleLabel, visited) {{
      const p = byId[id];
      if (!p) return '';
      const isSelected = p.id === state.selectedId;
      const span = lifeSpan(p);
      const place = primaryPlace(p);
      const famParents = famsByChild[id] || [];
      const hasMoreParents = famParents.some(f => f.husband_id || f.wife_id);
      const selStyle = isSelected
        ? (IS_TW ? 'border-[var(--primary)] ring-2 ring-[var(--primary)]/25' : 'selected')
        : '';

      let childrenHtml = '';
      if (depth < state.treeDepth && hasMoreParents && !visited.has(id)) {{
        const nextVisited = new Set(visited);
        nextVisited.add(id);
        const parentBlocks = [];
        famParents.forEach(f => {{
          if (f.husband_id) parentBlocks.push(renderPedigreeNode(f.husband_id, depth + 1, 'Pai', nextVisited));
          if (f.wife_id) parentBlocks.push(renderPedigreeNode(f.wife_id, depth + 1, 'Mãe', nextVisited));
        }});
        if (parentBlocks.length) {{
          childrenHtml = `<div class="pedigree-line space-y-2">${{parentBlocks.join('')}}</div>`;
        }}
      }} else if (hasMoreParents && depth >= state.treeDepth) {{
        childrenHtml = `<div class="pedigree-line"><button data-recenter="${{esc(id)}}" class="text-xs ${{BTN}} mt-1">Expandir ascendência de ${{esc(p.full_name)}} →</button></div>`;
      }}

      const cardBase = IS_TW
        ? `tree-node-card bg-[var(--background)] border border-[var(--border)] rounded-lg p-2.5 cursor-pointer ${{selStyle}}`
        : `tree-node-card ${{selStyle}}`;

      return `
        <div class="tree-branch">
          <div class="${{cardBase}}" data-select="${{esc(p.id)}}">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex items-center gap-2 min-w-0">
                ${{roleLabel ? `<span class="text-xs font-mono ${{MUTED}}">${{esc(roleLabel)}}</span>` : ''}}
                <span class="font-semibold text-sm">${{esc(p.full_name)}}</span>
                <span class="text-xs font-mono ${{MUTED}}">${{esc(p.id)}} · Gen ${{p.generation}}</span>
              </div>
              ${{badge(p.status)}}
            </div>
            <div class="text-xs ${{MUTED}} mt-1 flex flex-wrap gap-x-3 gap-y-0.5">
              ${{span ? `<span>${{esc(span)}}</span>` : ''}}
              ${{p.branch ? `<span>${{esc(p.branch)}}</span>` : ''}}
              ${{place ? `<span>${{esc(place)}}</span>` : ''}}
            </div>
          </div>
          ${{childrenHtml}}
        </div>
      `;
    }}

    function renderTree() {{
      const el = document.getElementById('treeContainer');
      el.innerHTML = renderPedigreeNode(state.treeRoot, 0, 'Raiz', new Set());
    }}

    // Directory Renderer
    function renderDirectory() {{
      const q = state.search;
      const filtered = DATA.individuals.filter(p => {{
        if (state.side !== 'ALL' && p.side !== state.side) return false;
        if (state.status !== 'ALL' && p.status !== state.status) return false;
        if (state.gen !== 'ALL' && String(p.generation) !== state.gen) return false;
        if (q) {{
          const hay = [
            p.id, p.full_name, p.branch,
            ...(p.name_variants || []),
            ...p.events.map(e => `${{e.date}} ${{e.place}} ${{e.description}}`),
            ...p.notes.map(n => n.text)
          ].join(' ').toLowerCase();
          if (!hay.includes(q)) return false;
        }}
        return true;
      }}).sort((a,b) => (b.generation - a.generation) || a.id.localeCompare(b.id));

      document.getElementById('dirSummary').textContent = `Exibindo ${{filtered.length}} de ${{DATA.individuals.length}} indivíduos.`;
      const el = document.getElementById('dirList');
      if (!filtered.length) {{
        el.innerHTML = `<div class="text-xs ${{MUTED}} p-4">Nenhum indivíduo encontrado com os filtros atuais.</div>`;
        return;
      }}
      el.innerHTML = filtered.map(p => {{
        const span = lifeSpan(p);
        const cardBase = IS_TW
          ? `tree-node-card bg-[var(--background)] border border-[var(--border)] rounded-lg p-3 cursor-pointer ${{p.id === state.selectedId ? 'border-[var(--primary)]' : ''}}`
          : `tree-node-card ${{p.id === state.selectedId ? 'selected' : ''}}`;
        return `
          <div class="${{cardBase}}" data-select="${{esc(p.id)}}">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span class="font-semibold text-sm">${{esc(p.full_name)}}</span>
                <span class="text-xs font-mono ${{MUTED}} ml-1">${{esc(p.id)}} · Gen ${{p.generation}}</span>
              </div>
              ${{badge(p.status)}}
            </div>
            <div class="text-xs ${{MUTED}} mt-1">${{esc(p.branch)}}${{span ? ' · ' + esc(span) : ''}}</div>
          </div>
        `;
      }}).join('');
    }}

    // Conflicts & Hypotheses Renderer
    function renderConflictsAndHypotheses() {{
      document.getElementById('conflictsList').innerHTML = DATA.conflicts.map(c => {{
        const p = byId[c.individual_id];
        return `
          <div class="${{CARD_SUB}} p-3 space-y-1.5">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex items-center gap-2">
                <span class="font-mono font-bold text-xs">${{esc(c.id)}}</span>
                <button data-select="${{esc(c.individual_id)}}" class="text-xs font-semibold underline cursor-pointer">${{esc(p ? p.full_name : c.individual_id)}}</button>
              </div>
              <span class="px-2 py-0.5 rounded-full text-xs font-medium badge-${{esc(c.status)}}">${{esc(c.status)}}</span>
            </div>
            <div class="text-xs"><strong>Versão A:</strong> ${{esc(c.claim_a)}}</div>
            <div class="text-xs"><strong>Versão B:</strong> ${{esc(c.claim_b)}}</div>
            <div class="text-xs ${{MUTED}}"><strong>Análise GPS:</strong> ${{esc(c.resolution)}}</div>
          </div>
        `;
      }}).join('');

      document.getElementById('hypothesesList').innerHTML = DATA.hypotheses.map(h => `
        <div class="${{CARD_SUB}} p-3 space-y-1.5">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <span class="font-mono font-bold text-xs">${{esc(h.id)}} · ${{esc(h.type)}}</span>
            ${{badge(h.status)}}
          </div>
          <div class="text-xs">${{esc(h.basis)}}</div>
          <div class="flex flex-wrap gap-1.5 pt-1">
            ${{(h.individual_ids || []).filter(id => byId[id]).map(id =>
              `<button data-select="${{esc(id)}}" class="${{BTN}}">${{esc(id)}} ${{esc(byId[id].full_name)}}</button>`
            ).join('')}}
          </div>
        </div>
      `).join('');
    }}

    // Sources Renderer
    function renderSources() {{
      const q = state.sourceFilter;
      const list = DATA.sources.filter(s => {{
        if (!q) return true;
        return `${{s.id}} ${{s.title}} ${{s.repository}} ${{s.citation}}`.toLowerCase().includes(q);
      }});
      document.getElementById('sourcesList').innerHTML = list.map(s => {{
        const linked = DATA.individuals.filter(p => (p.source_ids || []).includes(s.id));
        return `
          <div class="${{CARD_SUB}} p-3 space-y-1">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="font-semibold text-xs"><span class="font-mono">${{esc(s.id)}}</span> — ${{esc(s.title)}}</div>
              <span class="text-xs ${{MUTED}} whitespace-nowrap">${{linked.length}} perfis</span>
            </div>
            <div class="text-xs ${{MUTED}}"><strong>Acervo:</strong> ${{esc(s.repository)}}</div>
            <div class="text-xs">${{esc(s.citation)}}</div>
            <div class="flex flex-wrap gap-3 text-xs pt-1">
              ${{s.url ? `<a href="${{esc(s.url)}}" target="_blank" rel="noopener" class="underline text-[var(--link)]">Abrir fonte externa ↗</a>` : ''}}
              ${{s.local_file ? `<span class="font-mono ${{MUTED}}">Local: ${{esc(s.local_file)}}</span>` : ''}}
            </div>
          </div>
        `;
      }}).join('');
    }}

    // Individual Detail Inspector
    function buildDetailHtml(id) {{
      const p = byId[id];
      if (!p) return '<div class="text-xs">Selecione um indivíduo.</div>';

      const parentFams = famsByChild[id] || [];
      const spouseFams = famsBySpouse[id] || [];
      const relatedConflicts = DATA.conflicts.filter(c => c.individual_id === id);
      const relatedHyps = DATA.hypotheses.filter(h => (h.individual_ids || []).includes(id));

      const chip = (pid, role) => {{
        const rp = byId[pid];
        if (!rp) return '';
        return `<button data-select="${{esc(pid)}}" class="${{BTN}}">${{esc(role)}}: ${{esc(rp.full_name)}} (${{esc(pid)}})</button>`;
      }};

      const parentChips = [];
      parentFams.forEach(f => {{
        if (f.husband_id) parentChips.push(chip(f.husband_id, 'Pai'));
        if (f.wife_id) parentChips.push(chip(f.wife_id, 'Mãe'));
      }});

      const familyChips = [];
      spouseFams.forEach(f => {{
        const sp = f.husband_id === id ? f.wife_id : f.husband_id;
        if (sp) familyChips.push(chip(sp, 'Cônjuge'));
        (f.children_ids || []).forEach(c => familyChips.push(chip(c, 'Filho(a)')));
      }});

      const eventsHtml = (p.events || []).length
        ? p.events.map(ev => `
          <div class="${{CARD_SUB}} p-2.5 space-y-1">
            <div class="flex flex-wrap items-center justify-between gap-1">
              <span class="text-xs font-semibold">${{esc(EV_LABELS[ev.type] || ev.type)}}${{ev.date ? ' · ' + esc(ev.date) : ''}}</span>
              ${{badge(ev.status)}}
            </div>
            ${{ev.place ? `<div class="text-xs ${{MUTED}}">${{esc(ev.place)}}</div>` : ''}}
            ${{ev.description ? `<div class="text-xs">${{esc(ev.description)}}</div>` : ''}}
            ${{(ev.source_ids || []).length ? `<div class="text-xs font-mono ${{MUTED}}">Fontes: ${{ev.source_ids.map(esc).join(', ')}}</div>` : ''}}
          </div>
        `).join('')
        : `<div class="text-xs ${{MUTED}}">Sem eventos individuais detalhados além dos vínculos familiares.</div>`;

      const notesHtml = (p.notes || []).length
        ? `<div class="space-y-1.5">
            <div class="text-xs font-bold uppercase ${{MUTED}}">Notas Analíticas</div>
            ${{p.notes.map(n => `<div class="${{CARD_SUB}} p-2.5 text-xs">${{badge(n.status)}} <span class="ml-1">${{esc(n.text)}}</span></div>`).join('')}}
          </div>`
        : '';

      const confHtml = relatedConflicts.length
        ? `<div class="space-y-1.5">
            <div class="text-xs font-bold uppercase ${{MUTED}}">Conflitos Documentais</div>
            ${{relatedConflicts.map(c => `<div class="${{CARD_SUB}} p-2.5 text-xs"><strong>${{esc(c.id)}} [${{esc(c.status)}}]:</strong> ${{esc(c.resolution)}}</div>`).join('')}}
          </div>`
        : '';

      const hypHtml = relatedHyps.length
        ? `<div class="space-y-1.5">
            <div class="text-xs font-bold uppercase ${{MUTED}}">Hipóteses Associadas</div>
            ${{relatedHyps.map(h => `<div class="${{CARD_SUB}} p-2.5 text-xs"><strong>${{esc(h.id)}} [${{esc(h.status)}}]:</strong> ${{esc(h.basis)}}</div>`).join('')}}
          </div>`
        : '';

      const srcHtml = (p.source_ids || []).length
        ? `<div class="space-y-1">
            <div class="text-xs font-bold uppercase ${{MUTED}}">Fontes Citadas (${{p.source_ids.length}})</div>
            <ul class="space-y-1 text-xs">
              ${{p.source_ids.map(sid => {{
                const s = srcById[sid];
                return s ? `<li class="${{CARD_SUB}} p-2"><strong class="font-mono">${{esc(sid)}}</strong> — ${{esc(s.title)}}</li>` : '';
              }}).join('')}}
            </ul>
          </div>`
        : '';

      const fsId = p.external_ids && p.external_ids.familysearch;

      return `
        <div class="space-y-3">
          <div class="flex flex-wrap items-start justify-between gap-2 pb-2 border-b border-[var(--border)]">
            <div class="min-w-0">
              <div class="text-xs font-mono ${{MUTED}}">${{esc(p.id)}} · Geração ${{p.generation}}${{fsId ? ' · FamilySearch ' + esc(fsId) : ''}}</div>
              <h2 class="text-lg font-bold mt-0.5">${{esc(p.full_name)}}</h2>
              <div class="text-xs ${{MUTED}} mt-0.5">${{esc(p.branch)}}</div>
            </div>
            ${{badge(p.status)}}
          </div>

          <div class="flex flex-wrap gap-2">
            <button data-recenter="${{esc(p.id)}}" class="${{BTN_PRI}}">Centralizar na Árvore</button>
            ${{fsId ? `<a href="https://ancestors.familysearch.org/pt/${{esc(fsId)}}" target="_blank" rel="noopener" class="${{BTN}}">FamilySearch ↗</a>` : ''}}
          </div>

          ${{(p.name_variants || []).length > 1 ? `<div class="text-xs ${{MUTED}}"><strong>Grafias/Variantes:</strong> ${{p.name_variants.map(esc).join(' · ')}}</div>` : ''}}

          <div class="space-y-1.5">
            <div class="text-xs font-bold uppercase ${{MUTED}}">Vínculos Familiares</div>
            <div class="flex flex-wrap gap-1.5">
              ${{parentChips.join('') || `<span class="text-xs ${{MUTED}}">Pais não documentados (limite atual do ramo).</span>`}}
            </div>
            ${{familyChips.length ? `<div class="flex flex-wrap gap-1.5 pt-1">${{familyChips.join('')}}</div>` : ''}}
          </div>

          <div class="space-y-1.5">
            <div class="text-xs font-bold uppercase ${{MUTED}}">Linha do Tempo &amp; Eventos</div>
            <div class="space-y-2">${{eventsHtml}}</div>
          </div>

          ${{notesHtml}}
          ${{confHtml}}
          ${{hypHtml}}
          ${{srcHtml}}
        </div>
      `;
    }}

    function selectPerson(id, openMobileIfSmall = true) {{
      if (!byId[id]) return;
      state.selectedId = id;
      const html = buildDetailHtml(id);
      document.getElementById('detailContent').innerHTML = html;
      document.getElementById('mobileDetailContent').innerHTML = html;
      if (openMobileIfSmall && window.innerWidth < 1024) {{
        document.getElementById('mobileModal').classList.remove('hidden');
      }}
    }}

    // Delegated click handler
    document.body.addEventListener('click', e => {{
      const recenter = e.target.closest('[data-recenter]');
      if (recenter) {{
        const id = recenter.getAttribute('data-recenter');
        state.treeRoot = id;
        document.getElementById('treeRootSelect').value = id;
        document.querySelector('[data-tab="tree"]').click();
        document.getElementById('mobileModal').classList.add('hidden');
        selectPerson(id, false);
        renderTree();
        return;
      }}
      const sel = e.target.closest('[data-select]');
      if (sel) {{
        const id = sel.getAttribute('data-select');
        selectPerson(id, true);
        if (state.tab === 'tree') renderTree();
        if (state.tab === 'directory') renderDirectory();
      }}
    }});

    renderKPIs();
    initControls();
    selectPerson(state.selectedId, false);
    renderTree();
    renderDirectory();
    renderConflictsAndHypotheses();
    renderSources();
  }})();
  </script>
</body>
</html>
"""


def main() -> None:
    db = json.loads(DB_PATH.read_text(encoding="utf-8"))
    payload = build_compact_payload(db)
    html = render_html(payload, mode="standalone_offline")
    OUT_PATH.write_text(html, encoding="utf-8")
    print(f"Visualização interativa gerada em {OUT_PATH} ({len(html):,} bytes, {len(payload['individuals'])} indivíduos).")


if __name__ == "__main__":
    main()
