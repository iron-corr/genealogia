#!/usr/bin/env python3
"""
Gera grafo_genealogico.html — visualização interativa completa em 3 módulos:
  1. Grafo por Casas (7 faixas ascendentes limpas sem embaralhamento, escudos heráldicos no topo
     de cada Casa, bandeirinhas vetoriais dos países por nó e por geração, troncos verticais do
     ponto médio dos casais, arcos laterais ciano de irmãos, 3 retratos históricos em Base64);
  2. Mapa & Gerações (1364–2026): mapa esquemático Europa <-> Brasil com rotas migratórias e
     linha do tempo de todas as 23 gerações mostrando onde cada geração estava com bandeirinhas;
  3. Heráldica & Mitos (7 Casas): brasões em SVG fiel aos armoriais, brasonamento técnico,
     mitos fundacionais, explicação geopolítica da origem austríaca/címbria dos Corradi
     (Roverè Veronese — XIII Comuni Cimbri / Império Austríaco 1815–1866) e veredito GPS.

Uso:
    python3 scripts/build_graph_visualization.py
"""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = REPO_ROOT / "00_master" / "database.json"
PORTRAITS_DIR = REPO_ROOT / "01_fontes_brutas" / "certidoes_e_registros" / "retratos_historicos"
OUT_PATH = REPO_ROOT / "grafo_genealogico.html"

PORTRAIT_META = {
    "I005": {
        "file": "I005_glaucio_bustamante_crop.jpg",
        "caption": "Gláucio Nogueira Bustamante — Mapa da Diversidade Cultural de Itaúna (S012)",
    },
    "I181": {
        "file": "I181_dr_antonio_bustamante_1933_crop.jpg",
        "caption": "Dr. Antônio Bustamante da Costa — Foto de 10/11/1933, ITA VOX 1986 (S033)",
    },
    "I192": {
        "file": "I192_major_antonio_luiz_1919_crop.jpg",
        "caption": "Major Antônio Luiz de Oliveira Vilela — Out/1919, Museu Casa Guimarães Rosa / SECULT-MG (S022)",
    },
}

COUNTRIES = {
    "ES": {"code": "ES", "name": "Espanha (Astúrias/Cantábria)", "short": "Espanha", "emoji": "🇪🇸", "color": "#b91c1c"},
    "PT": {"code": "PT", "name": "Portugal (Minho/Porto/Lisboa/Madeira)", "short": "Portugal", "emoji": "🇵🇹", "color": "#15803d"},
    "BE": {"code": "BE", "name": "Flandres / Bélgica (Antuérpia)", "short": "Bélgica", "emoji": "🇧🇪", "color": "#ca8a04"},
    "AT": {"code": "AT", "name": "Império Austríaco (Lombardo-Vêneto / Tirol)", "short": "Áustria (Imp.)", "emoji": "🇦🇹", "color": "#dc2626"},
    "IT": {"code": "IT", "name": "Itália (Vêneto / Gênova pós-1866)", "short": "Itália", "emoji": "🇮🇹", "color": "#16a34a"},
    "BR": {"code": "BR", "name": "Brasil (SP / RJ / Minas Gerais)", "short": "Brasil", "emoji": "🇧🇷", "color": "#0284c7"},
}

GEN_ERAS = {
    0: "1945–2026",
    -1: "1915–1950",
    -2: "1885–1925",
    -3: "1855–1895",
    -4: "1825–1865",
    -5: "1795–1835",
    -6: "1765–1805",
    -7: "1730–1775",
    -8: "1700–1745",
    -9: "1670–1715",
    -10: "1640–1685",
    -11: "1605–1650",
    -12: "1565–1615",
    -13: "1525–1575",
    -14: "1490–1540",
    -15: "1465–1515",
    -16: "1445–1495",
    -17: "1425–1475",
    -18: "1405–1455",
    -19: "1390–1435",
    -20: "1375–1420",
    -21: "1365–1405",
    -22: "1340–1385",
}

LANES = [
    {
        "id": "corradi",
        "label": "Casa Corradi & Corlaiti",
        "subtitle": "Roverè Veronese (XIII Comuni Cimbri / Áustria → Itália → MG)",
        "side": "I001",
        "flags": ["AT", "IT", "BR"],
        "light": "#1d4ed8",
        "dark": "#60a5fa",
        "tintLight": "rgba(29,78,216,0.035)",
        "tintDark": "rgba(96,165,250,0.045)",
        "blazon": "De azul (azur), um leão rampante de ouro segurando um coração de vermelho (armas falantes de 'cuore'/Corradi); chefe de Anjou (três flores-de-lis de ouro sob lambel de vermelho). Fonte: brasão tradicional reproduzido no livro da família (S004). Os Corradi-Gonzaga medievais usavam 3 carneiros de prata em negro (até 1328) e depois faixado de ouro e negro.",
        "heraldry_status": "TRADIÇÃO FAMILIAR / ARMORIAL (sem carta de brasão pessoal para o ramo veronês)",
        "austria_note": "BASE HISTÓRICA REAL DA ORIGEM AUSTRÍACA: Roverè Veronese (até 1908 'Roverè di Velo') é o 1º povoado dos Tredici Comuni Cimbri (colônia germânica bávaro-tirolesa fundada em 05/02/1287 nos Monti Lessini) e integrou o Império Austríaco (Reino Lombardo-Vêneto) de 1815 a 1866! Assim, os avós (G-5), os pais (G-4, *1830–1835) e até o imigrante Marcellino Corradi (*21/02/1857) e Maria Vereconda (*16/01/1860) nasceram súditos do Império Austríaco — passando à Itália apenas em 1866. A vizinha Rovereto (Tirol, ~35 km) permaneceu austríaca até 1919. O próprio nome Corrado vem do germânico Kuonrāt ('conselheiro audaz').",
        "myth_title": "Mito Dinástico: Corradi-Gonzaga (Mântua) & Corradi d'Austria",
        "myth_text": "Tradição de que o sobrenome descende de Filippo Corradi (séc. XII), fundador da poderosa dinastia Corradi-Gonzaga (senhores e duques de Mântua, 1328–1708), ou do ramo nobre Corradi d'Austria (Correggio). Embora a etimologia germânica e a história dos Gonzaga sejam reais, não há elo documental ligando o ramo camponês/alpino de Roverè Veronese à casa ducal de Mântua.",
        "gps_verdict": "CONFIRMADO até 1800 em Roverè Veronese (Império Austríaco → Itália → Vapor Tibet 02/05/1888) | HIPÓTESE H007 (Gonzaga)",
        "route": "🇦🇹 Império Austríaco (Roverè Veronese / XIII Comuni Cimbri, c.1800–1866) → 🇮🇹 Reino da Itália (Verona / Gênova, 1866–1888) → 🇧🇷 Rio de Janeiro (Vapor Tibet, 02/05/1888) → Carandaí / Itabirito → Itaúna (MG)",
    },
    {
        "id": "oliveira_nog",
        "label": "Casa Oliveira & Nogueira",
        "subtitle": "Raízes Luso-Mineiras em Itaúna (MG)",
        "side": "I001",
        "flags": ["PT", "BR"],
        "light": "#475569",
        "dark": "#94a3b8",
        "tintLight": "rgba(71,85,105,0.035)",
        "tintDark": "rgba(148,163,184,0.04)",
        "blazon": "Armas tradicionais dos Oliveira (Armorial Lusitano): de vermelho (gules), uma oliveira arrancada de verde (sinople), frutada de ouro e perfilada de prata.",
        "heraldry_status": "ARMORIAL TRADICIONAL DO SOBRENOME (sem carta pessoal comprovada)",
        "austria_note": "",
        "myth_title": "Tradição dos Solares Minhotos & Oliveira de Guimarães",
        "myth_text": "Os apelidos Oliveira e Nogueira evocam antigos solares rurais do Entre-Douro-e-Minho (Portugal), associados à lendária Oliveira de Guimarães (símbolo de paz, justiça e enraizamento). No ramo de Itaúna, a documentação primária fixa-se em Sant'Ana de São João Acima (séculos XIX–XX), com abertura para aprofundamento paroquial (BW-005).",
        "gps_verdict": "CONFIRMADO em Itaúna/MG (séc. XIX–XX) | Origem portuguesa genérica do sobrenome",
        "route": "🇵🇹 Tradição luso-minhota → 🇧🇷 Sant'Ana de São João Acima / Itaúna (MG, séc. XIX–XXI)",
    },
    {
        "id": "faria",
        "label": "Casa Faria Sodré & Paulistas",
        "subtitle": "Braga & Madeira (c.1470) → São Vicente → Pitangui → Itaúna",
        "side": "I001",
        "flags": ["PT", "BR"],
        "light": "#15803d",
        "dark": "#4ade80",
        "tintLight": "rgba(21,128,61,0.035)",
        "tintDark": "rgba(74,222,128,0.04)",
        "blazon": "Armas clássicas dos Faria (Livro do Armeiro-Mor / Armorial Lusitano): de vermelho (gules), um castelo/torre de prata lavrado de negro, acompanhado de cinco flores-de-lis de prata (três em chefe e uma em cada flanco).",
        "heraldry_status": "ARMORIAL CLÁSSICO DO SOBRENOME (Livro do Armeiro-Mor, 1509)",
        "austria_note": "",
        "myth_title": "Epopeia Heroica do Alcaide do Castelo de Faria (1373)",
        "myth_text": "Imortalizada por Alexandre Herculano ('Lendas e Narrativas'), narra o feito de Nuno Gonçalves de Faria, alcaide do Castelo de Faria (Barcelos, Braga) na guerra contra Castela em 1373: capturado e levado sob ameaça de morte diante dos muros para ordenar a rendição ao filho Gonçalo, gritou-lhe que jamais entregasse a fortaleza mesmo vendo o pai morrer — perecendo sob a espada, mas salvando o castelo.",
        "gps_verdict": "PROVÁVEL / CONFIRMADO até c.1470 (Ilha da Madeira / Braga → São Paulo / Pitangui → Itaúna) | Lenda de 1373 é tradição histórica do apelido",
        "route": "🇵🇹 Braga / Funchal (Madeira) / Abrantes (c.1470–1580) → 🇧🇷 São Vicente / Vila de São Paulo / Mogi (1560–1720) → Pitangui / Igaratinga → Itaúna (MG)",
    },
    {
        "id": "cabral",
        "label": "Casa Cabral & Mattos Pimenta",
        "subtitle": "Campanhã / Porto (1645) → Campos (RJ) → Itaúna",
        "side": "I001",
        "flags": ["PT", "BR"],
        "light": "#6d28d9",
        "dark": "#a78bfa",
        "tintLight": "rgba(109,40,217,0.035)",
        "tintDark": "rgba(167,139,250,0.04)",
        "blazon": "Armas clássicas dos Cabral (Armorial Lusitano): de prata (argent), duas cabras passantes de púrpura, uma sobre a outra (sotopostas). Timbre: uma das cabras do escudo.",
        "heraldry_status": "ARMORIAL CLÁSSICO DO SOBRENOME (Belmonte / Beira)",
        "austria_note": "",
        "myth_title": "A Lenda do Cerco de Belmonte (As Duas Cabras)",
        "myth_text": "Segundo a crônica nobiliárquica da fronteira da Beira, um antigo alcaide sitiado no Castelo de Belmonte e ameaçado pela fome atirou duas cabras esquartejadas do alto das muralhas aos sitiantes inimigos para simular fartura e levá-los a desistir do cerco — originando o apelido Cabral e as duas cabras de púrpura do escudo (mesma casa heráldica de Pedro Álvares Cabral, sem parentesco direto comprovado com o ramo do Porto).",
        "gps_verdict": "PROVÁVEL até 1645 em Campanhã (Porto, Portugal) → Campos dos Goytacazes (RJ) → Itaúna (MG)",
        "route": "🇵🇹 Campanhã / Porto (1645–1760) → 🇧🇷 Campos dos Goytacazes (RJ, séc. XVIII–XIX) → Itaúna (MG)",
    },
    {
        "id": "bustamante",
        "label": "Casa Fortes Bustamante",
        "subtitle": "Astúrias / Cantábria (1364) → Portugal → Barbacena → Itaúna",
        "side": "I002",
        "flags": ["ES", "PT", "BR"],
        "light": "#9f1239",
        "dark": "#fb7185",
        "tintLight": "rgba(159,18,57,0.035)",
        "tintDark": "rgba(251,113,133,0.045)",
        "blazon": "Armas clássicas dos Bustamante (solares da Cantábria/Astúrias, S005 p.15): de ouro (or), treze arruelas (roeles) de azul (azur) dispostas em três palas (4, 5 e 4); variantes trazem chefe de azul com flor-de-lis de ouro ou cruz de Calatrava acolada.",
        "heraldry_status": "HERÁLDICA HISTÓRICA DOCUMENTADA EM SOLARES DA CANTÁBRIA (S005 p.15)",
        "austria_note": "",
        "myth_title": "Mito Carolíngio (Dom Rodrigo, Sobrinho de Carlos Magno) & Castelos de Cangas",
        "myth_text": "1) MITO CAROLÍNGIO [H008 — REFUTADO]: A lenda mais célebre atribui a origem dos Bustamante a Dom Rodrigo de Bustamante, suposto sobrinho de Carlos Magno (séc. VIII–IX), vindo à Reconquista. A própria obra da família (S005 pp. 18–20) classifica-a como lenda sem lastro documental. 2) TRADIÇÃO ASTURIANA: Os Fuertes teriam nascido nas casas fortificadas erguidas no Concelho de Cangas por ordem do rei D. Alfonso II, o Casto (*759–842), após a Batalha de Lutos. 3) FATO REAL (1364): A linhagem documental atinge 22 gerações até Don Suero Fuertes de Cangas (Mosteiro de San Juan de Corias, 10/08/1364)!",
        "gps_verdict": "CONFIRMADO / PROVÁVEL até 10/08/1364 (Astúrias → Portugal → Barbacena → Itanhandu → Itaúna) | Mito Carolíngio H008 REFUTADO",
        "route": "🇪🇸 Astúrias & Cantábria (Cangas del Narcea, Navia, Andés, 1364–1600) → 🇵🇹 Portugal (séc. XVII) → 🇧🇷 Barbacena / Borda do Campo (MG) → Itanhandu → Itaúna (Dr. Antônio Bustamante)",
    },
    {
        "id": "mendes_nog",
        "label": "Casa Nogueira de Faria / Mendes",
        "subtitle": "Tradição Minhota → Praça João Nogueira, Itaúna (MG)",
        "side": "I002",
        "flags": ["PT", "BR"],
        "light": "#b45309",
        "dark": "#fbbf24",
        "tintLight": "rgba(180,83,9,0.035)",
        "tintDark": "rgba(251,191,36,0.045)",
        "blazon": "Armas clássicas dos Nogueira (Armorial Lusitano): de ouro (or), uma banda xadrezada de verde (sinople) e prata (argent) de cinco tiras, com uma cotica de vermelho (gules) sobreposta à tira do meio.",
        "heraldry_status": "ARMORIAL CLÁSSICO DO SOBRENOME (Solar de Nogueira, Minho)",
        "austria_note": "",
        "myth_title": "Solar Medieval de Nogueira & Linhagem de João Nogueira de Faria",
        "myth_text": "Na armaria portuguesa, a banda xadrezada verde e prata simboliza os antigos fidalgos do Solar de Nogueira (Minho), enquanto Mendes deriva do patronímico medieval Mendo (Hermenegildo). Em Itaúna, este ramo foi destravado pelo acervo familiar ITA VOX (S033), ligando Raimunda Mendes Nogueira ('Nenzú') a João Nogueira de Faria (1886–1950, patrono da Praça João Nogueira) e Honório Joaquim de Faria.",
        "gps_verdict": "CONFIRMADO em Itaúna/MG (I248 → I246 → I182 'Nenzú') | Brasão é armorial genérico do apelido",
        "route": "🇵🇹 Tradição luso-minhota → 🇧🇷 Minas Gerais → Itaúna (Praça João Nogueira, séc. XIX–XXI)",
    },
    {
        "id": "vilela",
        "label": "Casa Oliveira Vilela & Caldeira Brant",
        "subtitle": "Antuérpia (1605) & Braga → Ouro Preto → Itaguara → Itaúna",
        "side": "I002",
        "flags": ["BE", "PT", "BR"],
        "light": "#0f766e",
        "dark": "#2dd4bf",
        "tintLight": "rgba(15,118,110,0.035)",
        "tintDark": "rgba(45,212,191,0.045)",
        "blazon": "Armas clássicas dos Caldeira (Aljubarrota 1385 / Armorial Lusitano): de ouro (or), três caldeiras de negro (sable) postas em roquete (2 e 1), acompanhadas aqui de estrela flamenga alusiva aos Brant de Antuérpia.",
        "heraldry_status": "HERÁLDICA HISTÓRICA DOS CALDEIRA BRANT (mesma estirpe do Marquês de Barbacena)",
        "austria_note": "",
        "myth_title": "Feito de Aljubarrota (1385) & Raiz Flamenga dos Brant de Antuérpia (1643)",
        "myth_text": "1) LENDA DE ALJUBARROTA (14/08/1385): O cavaleiro D. Gonçalo Rodrigues teria capturado três caldeiras de bronze do acampamento castelhano e erguido uma no ar diante de D. João I, recebendo por mercê real o apelido Caldeira e as três caldeiras no brasão. 2) RAIZ FLAMENGA DOCUMENTADA (APM): Hans van Brant / João Brant (*10/03/1643, Antuérpia, Flandres/Bélgica) emigrou para Lisboa e fundou os Caldeira Brant em Minas Gerais (a tradição nobiliárquica que os liga aos Duques de Brabante não possui prova documental). Une-se aos Oliveira Vilela (Braga/Guimarães → Pouso Alto → Itaguara → Itaúna, Major Antônio Luiz).",
        "gps_verdict": "CONFIRMADO até 10/03/1643 em Antuérpia (Bélgica) e Braga (Portugal) → Minas Gerais | Ligação a Duques de Brabante é tradição sem prova",
        "route": "🇧🇪 Antuérpia / Flandres (1605–1660) & 🇵🇹 Braga / Guimarães / Lisboa (1600–1730) → 🇧🇷 Congonhas / Ouro Preto / Pouso Alto → Itaguara → Itaúna (MG)",
    },
]


def load_portraits_b64() -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for pid, meta in PORTRAIT_META.items():
        fp = PORTRAITS_DIR / meta["file"]
        if fp.exists():
            b64 = base64.b64encode(fp.read_bytes()).decode("ascii")
            out[pid] = {"data_uri": f"data:image/jpeg;base64,{b64}", "caption": meta["caption"]}
    return out


def infer_countries(p: dict) -> list[str]:
    places = " | ".join((e.get("place") or "") for e in p.get("events", []))
    notes = " | ".join((n.get("text") or "") for n in p.get("notes", []))
    branch = p.get("branch") or ""
    txt = f"{places} || {branch}"
    years = [int(y) for y in re.findall(r"\b(1[3-9]\d{2}|20\d{2})\b", " ".join((e.get("date") or "") for e in p.get("events", [])))]
    min_y = min(years) if years else None
    max_y = max(years) if years else None

    flags: list[str] = []
    is_verona_trento = bool(re.search(r"Rover[èe]|Verona|V[eê]neto|Trentino|Tirol", txt, re.I))
    is_italy_other = bool(re.search(r"It[aá]lia|G[eê]nova", txt, re.I))
    if is_verona_trento:
        # Verona / Roverè Veronese pertenceu ao Império Austríaco (Lombardo-Vêneto) de 1815 a 1866
        if min_y is None or min_y <= 1866:
            flags.append("AT")
        if max_y is None or max_y >= 1866 or is_italy_other:
            flags.append("IT")
    elif is_italy_other:
        flags.append("IT")

    if re.search(r"Antu[eé]rpia|Flandres|B[eé]lgica|Brabant", txt, re.I):
        flags.append("BE")
    if re.search(r"Espanha|Ast[uú]rias|Cant[aá]bria|Cangas|Navia|And[eé]s|Corias", txt, re.I):
        flags.append("ES")
    if re.search(
        r"Portugal|Braga|Porto|Guimar[aã]es|Lisboa|Madeira|Funchal|Abrantes|Barcelos|Celorico|Alentejo|Mogadouro|Santar[eé]m|Oliven[cç]a",
        txt,
        re.I,
    ):
        flags.append("PT")
    if re.search(
        r"Brasil|Minas Gerais|Ita[uú]na|Itabirito|Itaguara|Itanhandu|Barbacena|Pitangui|S[aã]o Paulo|Rio de Janeiro|Campos dos Goytacazes|Caranda[ií]|Igaratinga|Pouso Alto|Ouro Preto|Congonhas|S[aã]o Vicente|Mogi|Sorocaba|Jundia[ií]|Guaratinguet[aá]|Santa Catarina|Par[aá] de Minas",
        txt,
        re.I,
    ):
        flags.append("BR")
    if not flags:
        flags.append("BR")
    # Deduplicate preserving chronological order
    seen: set[str] = set()
    return [c for c in flags if not (c in seen or seen.add(c))]


def build_graph_payload(db: dict, portraits: dict[str, dict[str, str]]) -> dict:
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

    s_corradi = reachable("I007") | {"I004", "I001"}
    s_oliv_nog = reachable("I008") | reachable("I025")
    s_cabral = reachable("I029")
    s_faria = reachable("I028") | {"I026", "I003"}
    s_mendes = reachable("I182")
    s_bustamante = reachable("I181") | {"I005", "I183", "I002"}
    s_vilela = reachable("I006")
    r1 = reachable("I001")

    def assign_lane(pid: str) -> str:
        if pid in s_corradi:
            return "corradi"
        if pid in s_oliv_nog:
            return "oliveira_nog"
        if pid in s_cabral:
            return "cabral"
        if pid in s_faria:
            return "faria"
        if pid in s_mendes:
            return "mendes_nog"
        if pid in s_vilela:
            return "vilela"
        if pid in s_bustamante:
            return "bustamante"
        return "oliveira_nog" if pid in r1 else "bustamante"

    nodes = []
    gen_geo: dict[int, dict] = {}
    for p in db["individuals"]:
        pid = p["id"]
        gen = int(p.get("generation", 0))
        countries = infer_countries(p)
        ev_birth = next((e for e in p.get("events", []) if e.get("type") in ("BIRT", "BAPM")), None)
        ev_death = next((e for e in p.get("events", []) if e.get("type") in ("DEAT", "BURI")), None)
        place = next((e.get("place") for e in p.get("events", []) if e.get("place")), "")
        nodes.append({
            "id": pid,
            "name": p["full_name"],
            "short": " ".join(p["full_name"].replace('"', "").split()[:2]),
            "gen": gen,
            "status": p.get("status", "PROVAVEL"),
            "sex": p.get("sex", "U"),
            "branch": p.get("branch") or "",
            "lane": assign_lane(pid),
            "side": "I001" if pid in r1 else "I002",
            "countries": countries,
            "birth": (ev_birth.get("date") or "") if ev_birth else "",
            "death": (ev_death.get("date") or "") if ev_death else "",
            "place": place,
            "fs": (p.get("external_ids") or {}).get("familysearch") or "",
            "has_photo": pid in portraits,
            "events": [
                {
                    "t": e.get("type", "EVEN"),
                    "d": e.get("date") or "",
                    "p": e.get("place") or "",
                    "s": e.get("status", "PROVAVEL"),
                    "desc": e.get("description") or "",
                    "sids": e.get("source_ids", []),
                }
                for e in p.get("events", [])
            ],
            "notes": [{"s": n.get("status", "PROVAVEL"), "txt": n.get("text", "")} for n in p.get("notes", [])],
            "sids": p.get("source_ids", []),
        })

        grec = gen_geo.setdefault(gen, {"gen": gen, "era": GEN_ERAS.get(gen, ""), "total": 0, "counts": {}, "places": []})
        grec["total"] += 1
        for c in countries:
            grec["counts"][c] = grec["counts"].get(c, 0) + 1
        if place:
            short_pl = place.split(",")[0].strip()
            if short_pl and short_pl not in grec["places"] and len(grec["places"]) < 6:
                grec["places"].append(short_pl)

    families = [
        {
            "id": f["id"],
            "h": f.get("husband_id"),
            "w": f.get("wife_id"),
            "kids": f.get("children_ids", []),
            "status": f.get("status", "PROVAVEL"),
        }
        for f in db.get("families", [])
    ]

    gen_timeline = [gen_geo[g] for g in sorted(gen_geo.keys(), reverse=True)]

    return {
        "lanes": LANES,
        "countries": COUNTRIES,
        "gen_timeline": gen_timeline,
        "nodes": nodes,
        "families": families,
        "portraits": portraits,
        "sources": [
            {"id": s["id"], "title": s["title"], "repo": s.get("repository", ""), "url": s.get("url", "")}
            for s in db.get("sources", [])
        ],
        "conflicts": [
            {"id": c["id"], "pid": c["individual_id"], "status": c["status"], "res": c["resolution"]}
            for c in db.get("conflicts", [])
        ],
        "hypotheses": [
            {"id": h["id"], "status": h["status"], "pids": h.get("individual_ids", []), "basis": h["basis"]}
            for h in db.get("hypothesized_relations", [])
        ],
    }


def render_clean_graph_html(payload: dict) -> str:
    json_blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Atlas Genealógico, Heráldica &amp; Grafo — Famílias Corradi &amp; Bustamante (1364–2026)</title>
  <style>
    :root {{
      --background: #f6f5f0;
      --card: #ffffff;
      --border: #dcd8ce;
      --foreground: #181c20;
      --muted-foreground: #5b6470;
      --primary: #1f5c87;
      --primary-foreground: #ffffff;
      --secondary: #eae7df;
      --secondary-foreground: #181c20;
      --success: #1a7f37;
      --warning: #9a6700;
      --error: #cf222e;
    }}
    html.dark {{
      --background: #0d1218;
      --card: #141c24;
      --border: #263342;
      --foreground: #e6edf3;
      --muted-foreground: #8b98a6;
      --primary: #58a6ff;
      --primary-foreground: #091017;
      --secondary: #1e2834;
      --secondary-foreground: #e6edf3;
      --success: #3fb950;
      --warning: #d29922;
      --error: #f85149;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; height: 100%; overflow: hidden; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif; font-size: 14px; background: var(--background); color: var(--foreground); }}
    canvas {{ touch-action: none; display: block; width: 100%; height: 100%; }}
    .app {{ display: flex; flex-direction: column; height: 100%; width: 100%; }}
    .topbar {{ background: var(--card); border-bottom: 1px solid var(--border); padding: 8px 12px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; flex-shrink: 0; }}
    .row {{ display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }}
    .title {{ font-weight: 700; font-size: 14px; white-space: nowrap; }}
    .muted {{ color: var(--muted-foreground); }}
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
    .xs {{ font-size: 12px; }}
    button, input, select {{ font: inherit; color: inherit; }}
    .ctrl {{ background: var(--secondary); color: var(--secondary-foreground); border: 1px solid var(--border); border-radius: 8px; padding: 5px 10px; font-size: 12px; font-weight: 500; cursor: pointer; display: inline-flex; align-items: center; gap: 5px; }}
    .ctrl:hover {{ border-color: var(--primary); }}
    .ctrl.active {{ background: var(--primary); color: var(--primary-foreground); border-color: var(--primary); }}
    .inp {{ background: var(--background); color: var(--foreground); border: 1px solid var(--border); border-radius: 8px; padding: 5px 10px; font-size: 12px; }}
    .lanebar {{ background: var(--card); border-bottom: 1px solid var(--border); padding: 6px 12px; display: flex; align-items: center; gap: 6px; overflow-x: auto; white-space: nowrap; flex-shrink: 0; }}
    .stage {{ position: relative; flex: 1; width: 100%; overflow: hidden; }}
    .view-panel {{ position: absolute; inset: 0; overflow-y: auto; padding: 18px; background: var(--background); display: none; }}
    .view-panel.active {{ display: block; }}
    .legend {{ position: absolute; left: 12px; bottom: 12px; background: color-mix(in srgb, var(--card) 93%, transparent); border: 1px solid var(--border); border-radius: 10px; padding: 8px 12px; font-size: 12px; z-index: 10; backdrop-filter: blur(6px); max-width: 88vw; }}
    .zoom {{ position: absolute; right: 12px; bottom: 12px; display: flex; gap: 6px; z-index: 10; }}
    .drawer {{ position: fixed; top: 0; right: 0; bottom: 0; width: 410px; max-width: 94vw; background: var(--card); border-left: 1px solid var(--border); z-index: 30; display: flex; flex-direction: column; box-shadow: -8px 0 30px rgba(0,0,0,0.2); transform: translateX(0); transition: transform 180ms ease; }}
    .drawer.closed {{ transform: translateX(105%); }}
    .drawer-head {{ padding: 12px 14px; border-bottom: 1px solid var(--border); display: flex; align-items: center; justify-content: space-between; }}
    .drawer-body {{ padding: 14px; overflow-y: auto; flex: 1; display: flex; flex-direction: column; gap: 10px; }}
    .subcard {{ background: var(--background); border: 1px solid var(--border); border-radius: 8px; padding: 9px 11px; font-size: 12.5px; line-height: 1.45; }}
    .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; }}
    .badge-CONFIRMADO {{ background: color-mix(in srgb, var(--success) 16%, transparent); color: var(--success); border: 1px solid color-mix(in srgb, var(--success) 38%, transparent); }}
    .badge-PROVAVEL {{ background: color-mix(in srgb, var(--warning) 16%, transparent); color: var(--warning); border: 1px solid color-mix(in srgb, var(--warning) 38%, transparent); }}
    .badge-HIPOTESE {{ background: color-mix(in srgb, var(--error) 16%, transparent); color: var(--error); border: 1px solid color-mix(in srgb, var(--error) 38%, transparent); }}
    .grid-cards {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 14px; max-width: 1320px; margin: 0 auto; }}
    .house-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 14px; display: flex; flex-direction: column; gap: 10px; }}
    .flag-svg {{ display: inline-block; vertical-align: -2px; border-radius: 2px; box-shadow: 0 0 0 1px rgba(0,0,0,0.16); flex-shrink: 0; }}
    .flag-pill {{ display: inline-flex; align-items: center; gap: 4px; background: var(--secondary); border: 1px solid var(--border); border-radius: 999px; padding: 2px 7px; font-size: 11px; font-weight: 600; }}
    .geo-wrap {{ max-width: 1240px; margin: 0 auto; display: flex; flex-direction: column; gap: 16px; }}
    .map-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 14px; }}
    .gen-row {{ display: grid; grid-template-columns: 145px 1fr 220px; gap: 10px; align-items: center; padding: 7px 10px; border-bottom: 1px solid var(--border); cursor: pointer; border-radius: 8px; }}
    .gen-row:hover {{ background: var(--secondary); }}
    .bar-track {{ height: 18px; border-radius: 999px; overflow: hidden; display: flex; background: var(--secondary); border: 1px solid var(--border); }}
    .mobile-only {{ display: none; }}
    .hidden-view {{ display: none !important; }}
    @media (max-width: 760px) {{
      .gen-row {{ grid-template-columns: minmax(0, 1fr); gap: 4px; }}
      .gen-row > * {{ min-width: 0; overflow-wrap: anywhere; }}
      .mobile-only {{ display: inline-flex; }}
      .topbar {{ padding: 6px 10px; gap: 6px; }}
      .title {{ display: none; }}
      #modeTabs {{ order: 3; width: 100%; flex-wrap: nowrap; overflow-x: auto; }}
      #modeTabs .ctrl {{ flex: 1 0 auto; justify-content: center; }}
      .credit {{ font-size: 11px; order: 4; flex: 1 1 100%; margin-left: 0 !important; text-align: center; }}
      #controlsToggle {{ margin-left: auto; }}
      #graphControls {{ display: none; width: 100%; }}
      #graphControls.open {{ display: flex; }}
      #graphControls .inp {{ flex: 1 1 140px; min-width: 0; }}
      #counterPill {{ display: none; }}
      .ctrl {{ padding: 7px 11px; font-size: 12.5px; }}
      .legend {{ left: 8px; bottom: 8px; padding: 6px 9px; max-width: calc(100vw - 120px); }}
      .legend .hint {{ display: none; }}
      .zoom {{ right: 8px; bottom: 8px; }}
      .zoom .ctrl {{ width: 42px; height: 42px; justify-content: center; font-size: 18px; }}
      .drawer {{ width: 100vw; max-width: 100vw; }}
      .view-panel {{ padding: 12px; }}
      .grid-cards {{ grid-template-columns: 1fr; }}
    }}
    .grid-cards {{ grid-template-columns: repeat(auto-fill, minmax(min(340px, 100%), 1fr)); }}
    .drawer-body, .subcard, .house-card {{ overflow-wrap: anywhere; }}
  </style>
</head>
<body>
  <div class="app">
    <header class="topbar">
      <div class="row">
        <a id="portalBackLink" href="index.html" class="ctrl" style="text-decoration:none;">← Portal</a>
        <span class="title">Atlas &amp; Grafo Genealógico · 7 Casas (1364–2026)</span>
        <div class="row" id="modeTabs">
          <button data-view="graph" class="ctrl active">Grafo por Casas</button>
          <button data-view="geo" class="ctrl">Mapa &amp; Gerações</button>
          <button data-view="heraldry" class="ctrl">Heráldica &amp; Mitos</button>
        </div>
        <span id="counterPill" class="xs mono muted"></span>
        <span class="xs muted credit" style="margin-left:auto;">Feito por <strong>Luca Bustamante Corradi</strong></span>
        <button id="controlsToggle" class="ctrl mobile-only" type="button" aria-label="Mostrar controles">⚙ Controles</button>
      </div>
      <div class="row" id="graphControls">
        <select id="depthSelect" class="inp">
          <option value="-5" selected>Núcleo Próximo (Gen 0 a -5)</option>
          <option value="-8">Médio Alcance (Gen 0 a -8)</option>
          <option value="-22">Todas as 22 Gerações (249 nós)</option>
        </select>
        <input id="searchBox" list="peopleList" type="search" placeholder="Voar até pessoa..." class="inp" style="width:175px;" />
        <datalist id="peopleList"></datalist>
        <button id="floatBtn" class="ctrl active">Flutuação: ON</button>
        <button id="resetBtn" class="ctrl">Reorganizar</button>
        <button id="fitBtn" class="ctrl">Enquadrar</button>
        <button id="photosBtn" class="ctrl">Fotos (3)</button>
        <button id="themeBtn" class="ctrl">Tema</button>
      </div>
    </header>

    <nav id="laneBar" class="lanebar"></nav>

    <main id="stage" class="stage">
      <canvas id="graphCanvas"></canvas>
      <div id="graphLegend" class="legend">
        <div class="row xs muted" style="gap:12px;">
          <span><strong style="color:var(--primary);">│</strong> Vertical: Pais → Filhos</span>
          <span><strong style="color:#0ea5a4;">┄┄</strong> Lateral: Irmãos</span>
          <span><strong style="color:#d97706;">═</strong> Lateral: Cônjuges</span>
          <span class="hint">Clique no <strong>Escudo da Casa</strong> para heráldica/mito ou num <strong>Nó</strong> para biografia</span>
        </div>
      </div>
      <div id="graphZoom" class="zoom">
        <button id="zoomOutBtn" class="ctrl">−</button>
        <button id="zoomInBtn" class="ctrl">+</button>
      </div>

      <!-- Painel 2: Mapa & Linha do Tempo Geográfica por Geração -->
      <section id="geoView" class="view-panel"></section>

      <!-- Painel 3: Galeria de Heráldica & Mitos das 7 Casas -->
      <section id="heraldryView" class="view-panel"></section>
    </main>
  </div>

  <aside id="bioDrawer" class="drawer closed">
    <div class="drawer-head">
      <span id="drawerTitle" class="xs muted" style="font-weight:700;text-transform:uppercase;">Detalhes Biográficos &amp; GPS</span>
      <button id="closeDrawerBtn" class="ctrl">Fechar ✕</button>
    </div>
    <div id="drawerBody" class="drawer-body"></div>
  </aside>

  <script id="graph-data" type="application/json">{json_blob}</script>
  <script>
  (function() {{
    const DATA = JSON.parse(document.getElementById('graph-data').textContent);
    const EV_LABELS = {{ BIRT:'Nascimento', BAPM:'Batismo', DEAT:'Óbito', BURI:'Sepultamento', MARR:'Casamento', IMMI:'Imigração', OCCU:'Ofício / Atuação', RESI:'Residência', PROB:'Inventário / Testamento', EVEN:'Fato Histórico' }};
    const laneById = Object.fromEntries(DATA.lanes.map(l => [l.id, l]));
    const nodeById = Object.fromEntries(DATA.nodes.map(n => [n.id, n]));
    const srcById = Object.fromEntries(DATA.sources.map(s => [s.id, s]));
    const genTimelineById = Object.fromEntries(DATA.gen_timeline.map(g => [g.gen, g]));

    const portraitImgs = {{}};
    Object.entries(DATA.portraits || {{}}).forEach(([pid, obj]) => {{
      const img = new Image(); img.src = obj.data_uri; portraitImgs[pid] = img;
    }});
    const PHOTO_IDS = Object.keys(DATA.portraits || {{}});

    const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));

    // =========================================================================
    // BANDEIRINHAS VETORIAIS (SVG + CANVAS) — 100% nítidas em Windows/Mac/Linux
    // =========================================================================
    function flagSVG(code, w = 18, h = 12) {{
      const c = DATA.countries[code];
      const title = c ? esc(c.name) : code;
      let inner = '';
      if (code === 'BR') {{
        inner = `<rect width="24" height="16" fill="#009c3b"/><polygon points="12,2 22,8 12,14 2,8" fill="#ffdf00"/><circle cx="12" cy="8" r="3.4" fill="#002776"/><path d="M8.8,7.4 Q12,6.4 15.2,8.4" stroke="#fff" stroke-width="0.9" fill="none"/>`;
      }} else if (code === 'AT') {{
        inner = `<rect width="24" height="5.33" y="0" fill="#ed2939"/><rect width="24" height="5.34" y="5.33" fill="#ffffff"/><rect width="24" height="5.33" y="10.67" fill="#ed2939"/>`;
      }} else if (code === 'IT') {{
        inner = `<rect width="8" height="16" x="0" fill="#009246"/><rect width="8" height="16" x="8" fill="#ffffff"/><rect width="8" height="16" x="16" fill="#ce2b37"/>`;
      }} else if (code === 'ES') {{
        inner = `<rect width="24" height="4" y="0" fill="#aa151b"/><rect width="24" height="8" y="4" fill="#f1bf00"/><rect width="24" height="4" y="12" fill="#aa151b"/><rect x="5" y="6" width="3.2" height="4" rx="0.6" fill="#aa151b"/>`;
      }} else if (code === 'PT') {{
        inner = `<rect width="9.6" height="16" x="0" fill="#006600"/><rect width="14.4" height="16" x="9.6" fill="#ff0000"/><circle cx="9.6" cy="8" r="3.2" fill="#ffff00" stroke="#b45309" stroke-width="0.6"/><rect x="8.3" y="6.6" width="2.6" height="2.8" rx="0.5" fill="#fff" stroke="#cc0000" stroke-width="0.6"/>`;
      }} else if (code === 'BE') {{
        inner = `<rect width="8" height="16" x="0" fill="#111111"/><rect width="8" height="16" x="8" fill="#fae042"/><rect width="8" height="16" x="16" fill="#ed2939"/>`;
      }}
      return `<svg class="flag-svg" width="${{w}}" height="${{h}}" viewBox="0 0 24 16" role="img" aria-label="${{title}}"><title>${{title}}</title>${{inner}}</svg>`;
    }}

    function drawCanvasFlag(ctx, code, x, y, w = 15, h = 10) {{
      ctx.save();
      ctx.beginPath();
      ctx.rect(x, y, w, h);
      ctx.clip();
      if (code === 'BR') {{
        ctx.fillStyle = '#009c3b'; ctx.fillRect(x, y, w, h);
        ctx.fillStyle = '#ffdf00';
        ctx.beginPath();
        ctx.moveTo(x + w/2, y + 1); ctx.lineTo(x + w - 1, y + h/2);
        ctx.lineTo(x + w/2, y + h - 1); ctx.lineTo(x + 1, y + h/2); ctx.closePath(); ctx.fill();
        ctx.fillStyle = '#002776';
        ctx.beginPath(); ctx.arc(x + w/2, y + h/2, h * 0.24, 0, Math.PI * 2); ctx.fill();
      }} else if (code === 'AT') {{
        ctx.fillStyle = '#ed2939'; ctx.fillRect(x, y, w, h/3);
        ctx.fillStyle = '#ffffff'; ctx.fillRect(x, y + h/3, w, h/3);
        ctx.fillStyle = '#ed2939'; ctx.fillRect(x, y + 2*h/3, w, h/3);
      }} else if (code === 'IT') {{
        ctx.fillStyle = '#009246'; ctx.fillRect(x, y, w/3, h);
        ctx.fillStyle = '#ffffff'; ctx.fillRect(x + w/3, y, w/3, h);
        ctx.fillStyle = '#ce2b37'; ctx.fillRect(x + 2*w/3, y, w/3, h);
      }} else if (code === 'ES') {{
        ctx.fillStyle = '#aa151b'; ctx.fillRect(x, y, w, h*0.25);
        ctx.fillStyle = '#f1bf00'; ctx.fillRect(x, y + h*0.25, w, h*0.5);
        ctx.fillStyle = '#aa151b'; ctx.fillRect(x, y + h*0.75, w, h*0.25);
        ctx.fillRect(x + w*0.22, y + h*0.36, w*0.14, h*0.28);
      }} else if (code === 'PT') {{
        ctx.fillStyle = '#006600'; ctx.fillRect(x, y, w*0.4, h);
        ctx.fillStyle = '#ff0000'; ctx.fillRect(x + w*0.4, y, w*0.6, h);
        ctx.fillStyle = '#ffdf00';
        ctx.beginPath(); ctx.arc(x + w*0.4, y + h/2, h*0.22, 0, Math.PI * 2); ctx.fill();
      }} else if (code === 'BE') {{
        ctx.fillStyle = '#111111'; ctx.fillRect(x, y, w/3, h);
        ctx.fillStyle = '#fae042'; ctx.fillRect(x + w/3, y, w/3, h);
        ctx.fillStyle = '#ed2939'; ctx.fillRect(x + 2*w/3, y, w/3, h);
      }}
      ctx.restore();
      ctx.strokeStyle = 'rgba(0,0,0,0.35)';
      ctx.lineWidth = 0.7;
      ctx.strokeRect(x, y, w, h);
    }}

    // =========================================================================
    // ESCUDOS HERÁLDICOS EM SVG FIEL AOS ARMORIAIS (7 CASAS)
    // =========================================================================
    function coatSVG(laneId, size = 64) {{
      const uid = 'sh_' + laneId + '_' + size + '_' + Math.floor(Math.random()*9999);
      const shieldPath = 'M8,6 H56 V34 C56,50 42,60 32,66 C22,60 8,50 8,34 Z';
      let charge = '';
      if (laneId === 'corradi') {{
        // Azul, leão rampante de ouro segurando coração vermelho + chefe de Anjou (3 flores-de-lis + lambel vermelho)
        charge = `
          <rect x="6" y="4" width="52" height="64" fill="#1e3a8a"/>
          <!-- Chefe de Anjou -->
          <rect x="8" y="6" width="48" height="16" fill="#1e3a8a"/>
          <path d="M12,10 H52 V14 H48 V20 H44 V14 H34 V20 H30 V14 H20 V20 H16 V14 H12 Z" fill="#dc2626"/>
          <g fill="#facc15">
            <circle cx="25" cy="17" r="2.2"/><path d="M25,13 L27,18 L23,18 Z"/>
            <circle cx="39" cy="17" r="2.2"/><path d="M39,13 L41,18 L37,18 Z"/>
          </g>
          <line x1="8" y1="22" x2="56" y2="22" stroke="#facc15" stroke-width="1"/>
          <!-- Coração vermelho (armas falantes de cuore/Corradi) -->
          <path d="M22,34 C22,30 17,30 17,34 C17,38 22,41 22,42 C22,41 27,38 27,34 C27,30 22,30 22,34 Z" fill="#dc2626" stroke="#fde047" stroke-width="0.7"/>
          <!-- Leão rampante estilizado de ouro -->
          <path d="M35,56 L33,47 L28,44 L29,39 L26,36 L30,34 L33,29 C35,27 40,28 40,32 C40,34 38,36 39,39 L44,44 L47,36 C49,33 52,35 50,39 L46,48 L43,56 L39,55 L40,49 L37,49 L38,56 Z" fill="#facc15" stroke="#92400e" stroke-width="0.7"/>
        `;
      }} else if (laneId === 'oliveira_nog') {{
        // Vermelho, oliveira arrancada de verde frutada de ouro
        charge = `
          <rect x="6" y="4" width="52" height="64" fill="#991b1b"/>
          <path d="M32,46 C27,48 22,52 19,56 M32,46 C32,51 32,55 32,59 M32,46 C37,48 42,52 45,56" stroke="#d97706" stroke-width="2.5" stroke-linecap="round" fill="none"/>
          <rect x="29.5" y="34" width="5" height="14" fill="#92400e"/>
          <circle cx="32" cy="24" r="11" fill="#15803d" stroke="#bbf7d0" stroke-width="0.7"/>
          <circle cx="22" cy="29" r="7.5" fill="#166534"/>
          <circle cx="42" cy="29" r="7.5" fill="#166534"/>
          <g fill="#facc15">
            <circle cx="26" cy="22" r="1.8"/><circle cx="35" cy="19" r="1.8"/><circle cx="39" cy="28" r="1.8"/>
            <circle cx="23" cy="30" r="1.8"/><circle cx="32" cy="28" r="1.8"/>
          </g>
        `;
      }} else if (laneId === 'faria') {{
        // Vermelho, torre/castelo de prata e 5 flores-de-lis de prata (3 em chefe, 2 nos flancos)
        charge = `
          <rect x="6" y="4" width="52" height="64" fill="#b91c1c"/>
          <!-- 5 Flores-de-lis de prata -->
          <g fill="#f8fafc" stroke="#475569" stroke-width="0.4">
            <path d="M18,12 L20,17 L16,17 Z M15,16 H21 M18,17 L18,21"/>
            <path d="M32,10 L34,15 L30,15 Z M29,14 H35 M32,15 L32,19"/>
            <path d="M46,12 L48,17 L44,17 Z M43,16 H49 M46,17 L46,21"/>
            <path d="M15,34 L17,39 L13,39 Z M12,38 H18 M15,39 L15,43"/>
            <path d="M49,34 L51,39 L47,39 Z M46,38 H52 M49,39 L49,43"/>
          </g>
          <!-- Torre/Castelo de prata -->
          <path d="M23,28 H27 V24 H30 V28 H34 V24 H37 V28 H41 V54 H23 Z" fill="#f1f5f9" stroke="#1e293b" stroke-width="1"/>
          <path d="M29,54 V44 C29,41 35,41 35,44 V54 Z" fill="#1e293b"/>
          <rect x="26.5" y="33" width="3" height="4.5" fill="#1e293b"/>
          <rect x="34.5" y="33" width="3" height="4.5" fill="#1e293b"/>
        `;
      }} else if (laneId === 'cabral') {{
        // Prata, duas cabras passantes de púrpura sotopostas
        charge = `
          <rect x="6" y="4" width="52" height="64" fill="#f1f5f9"/>
          <g fill="#7e22ce" stroke="#4c1d95" stroke-width="0.6">
            <!-- Cabra superior -->
            <path d="M18,26 C21,22 25,22 28,24 H42 C45,24 46,27 44,29 L45,35 H42 L41,30 H27 L25,35 H22 L23,29 L18,27 Z"/>
            <path d="M20,23 C18,18 22,16 24,20" fill="none" stroke="#4c1d95" stroke-width="1.6"/>
            <!-- Cabra inferior -->
            <path d="M19,44 C22,40 26,40 29,42 H41 C44,42 45,45 43,47 L44,53 H41 L40,48 H28 L26,53 H23 L24,47 L19,45 Z"/>
            <path d="M21,41 C19,36 23,34 25,38" fill="none" stroke="#4c1d95" stroke-width="1.6"/>
          </g>
        `;
      }} else if (laneId === 'bustamante') {{
        // Ouro, 13 arruelas (roeles) de azul em 3 palas (4-5-4) + chefe de azul com flor-de-lis de ouro
        const pts = [
          [20,24],[20,33],[20,42],[20,51],
          [32,22],[32,31],[32,40],[32,49],[32,58],
          [44,24],[44,33],[44,42],[44,51]
        ];
        charge = `
          <rect x="6" y="4" width="52" height="64" fill="#facc15"/>
          <rect x="8" y="6" width="48" height="12" fill="#1d4ed8"/>
          <path d="M32,8 L34.5,13 L29.5,13 Z M28,12.5 H36 M32,13 L32,16.5" fill="#facc15" stroke="#facc15" stroke-width="1"/>
          ${{pts.map(([cx,cy]) => `<circle cx="${{cx}}" cy="${{cy}}" r="3.4" fill="#1d4ed8" stroke="#1e3a8a" stroke-width="0.6"/>`).join('')}}
        `;
      }} else if (laneId === 'mendes_nog') {{
        // Ouro, banda xadrezada de verde e prata com cotica de vermelho
        let sq = '';
        for (let i = -2; i <= 7; i++) {{
          const bx = 6 + i * 7.5, by = 6 + i * 7.5;
          sq += `<rect x="${{bx}}" y="${{by-7}}" width="7.5" height="7.5" fill="${{i%2===0?'#15803d':'#f8fafc'}}"/>`;
          sq += `<rect x="${{bx-7.5}}" y="${{by}}" width="7.5" height="7.5" fill="${{i%2===0?'#f8fafc':'#15803d'}}"/>`;
        }}
        charge = `
          <rect x="6" y="4" width="52" height="64" fill="#facc15"/>
          <g transform="rotate(4 32 32)">${{sq}}</g>
          <line x1="8" y1="8" x2="56" y2="56" stroke="#dc2626" stroke-width="3.6"/>
        `;
      }} else if (laneId === 'vilela') {{
        // Ouro, 3 caldeiras de negro (2 e 1) + estrela flamenga de vermelho em chefe
        const cald = (cx, cy) => `
          <path d="M${{cx-6}},${{cy-4}} C${{cx-6}},${{cy-9}} ${{cx+6}},${{cy-9}} ${{cx+6}},${{cy-4}}" fill="none" stroke="#111827" stroke-width="1.6"/>
          <path d="M${{cx-7}},${{cy-3}} H${{cx+7}} C${{cx+7}},${{cy+6}} ${{cx+4}},${{cy+9}} ${{cx}},${{cy+9}} C${{cx-4}},${{cy+9}} ${{cx-7}},${{cy+6}} ${{cx-7}},${{cy-3}} Z" fill="#111827"/>
          <line x1="${{cx-5}}" y1="${{cy+1}}" x2="${{cx+5}}" y2="${{cy+1}}" stroke="#facc15" stroke-width="1.2"/>
        `;
        charge = `
          <rect x="6" y="4" width="52" height="64" fill="#facc15"/>
          <polygon points="32,10 33.8,14 38,14 34.6,16.5 35.8,20.5 32,18 28.2,20.5 29.4,16.5 26,14 30.2,14" fill="#b91c1c"/>
          ${{cald(21, 31)}}
          ${{cald(43, 31)}}
          ${{cald(32, 50)}}
        `;
      }}
      return `<svg width="${{size}}" height="${{Math.round(size*1.12)}}" viewBox="0 0 64 72" style="flex-shrink:0;filter:drop-shadow(0 2px 4px rgba(0,0,0,0.22));">
        <defs><clipPath id="${{uid}}"><path d="${{shieldPath}}"/></clipPath></defs>
        <g clip-path="url(#${{uid}})">${{charge}}</g>
        <path d="${{shieldPath}}" fill="none" stroke="#b45309" stroke-width="2.4"/>
      </svg>`;
    }}

    // Cache de escudos SVG como HTMLImageElement para desenhar nítido no topo de cada faixa no <canvas>
    const shieldImgs = {{}};
    DATA.lanes.forEach(l => {{
      const svg = coatSVG(l.id, 64).replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ');
      const img = new Image();
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
      shieldImgs[l.id] = img;
    }});

    // Adjacência para biografia e realce
    const rels = {{}};
    DATA.nodes.forEach(n => rels[n.id] = {{ parents:[], children:[], siblings:[], spouses:[] }});
    DATA.families.forEach(f => {{
      if (f.h && f.w) {{ rels[f.h].spouses.push(f.w); rels[f.w].spouses.push(f.h); }}
      (f.kids || []).forEach(c => {{
        if (f.h) {{ rels[c].parents.push(f.h); rels[f.h].children.push(c); }}
        if (f.w) {{ rels[c].parents.push(f.w); rels[f.w].children.push(c); }}
      }});
      for (let i = 0; i < f.kids.length; i++) {{
        for (let j = i + 1; j < f.kids.length; j++) {{
          rels[f.kids[i]].siblings.push(f.kids[j]);
          rels[f.kids[j]].siblings.push(f.kids[i]);
        }}
      }}
    }});

    document.getElementById('peopleList').innerHTML = DATA.nodes
      .slice().sort((a,b) => (b.gen - a.gen) || a.name.localeCompare(b.name))
      .map(n => `<option value="${{n.id}} — ${{n.name.replace(/"/g,'&quot;')}}"></option>`).join('');

    // =========================================================================
    // NAVEGAÇÃO ENTRE OS 3 MODOS (Grafo | Mapa & Gerações | Heráldica & Mitos)
    // =========================================================================
    let currentView = 'graph';
    const geoView = document.getElementById('geoView');
    const heraldryView = document.getElementById('heraldryView');
    const graphControls = document.getElementById('graphControls');
    const laneBar = document.getElementById('laneBar');
    const graphLegend = document.getElementById('graphLegend');
    const graphZoom = document.getElementById('graphZoom');
    const controlsToggle = document.getElementById('controlsToggle');

    function switchView(v) {{
      currentView = v;
      document.querySelectorAll('#modeTabs [data-view]').forEach(b => b.classList.toggle('active', b.getAttribute('data-view') === v));
      geoView.classList.toggle('active', v === 'geo');
      heraldryView.classList.toggle('active', v === 'heraldry');
      const isG = v === 'graph';
      laneBar.style.display = isG ? 'flex' : 'none';
      graphControls.classList.toggle('hidden-view', !isG);
      if (controlsToggle) controlsToggle.classList.toggle('hidden-view', !isG);
      graphLegend.style.display = isG ? 'block' : 'none';
      graphZoom.style.display = isG ? 'flex' : 'none';
      if (isG) {{ resize(); fitView(false); }}
    }}
    if (controlsToggle) controlsToggle.addEventListener('click', () => {{
      const open = graphControls.classList.toggle('open');
      controlsToggle.classList.toggle('active', open);
      setTimeout(() => {{ resize(); }}, 0);
    }});
    document.getElementById('modeTabs').addEventListener('click', e => {{
      const b = e.target.closest('[data-view]');
      if (b) switchView(b.getAttribute('data-view'));
    }});

    // =========================================================================
    // RENDERIZAÇÃO DO PAINEL 2: MAPA & LINHA DO TEMPO GEOGRÁFICA (1364–2026)
    // =========================================================================
    function renderGeoView() {{
      const countryTotals = {{}};
      DATA.nodes.forEach(n => (n.countries || []).forEach(c => countryTotals[c] = (countryTotals[c] || 0) + 1));
      const order = ['ES','PT','BE','AT','IT','BR'];

      const mapSvg = `
        <svg viewBox="0 0 920 340" style="width:100%;height:auto;max-height:330px;display:block;border-radius:10px;background:color-mix(in srgb, var(--primary) 6%, var(--background));border:1px solid var(--border);">
          <defs>
            <marker id="arr" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M0,1 L9,5 L0,9 Z" fill="var(--primary)"/>
            </marker>
          </defs>
          <!-- Silhueta estilizada América do Sul (esq) & Europa Ocidental (dir) -->
          <path d="M120,165 C155,155 215,175 245,215 C265,245 250,295 210,320 C175,330 140,305 125,265 C105,225 100,185 120,165 Z" fill="color-mix(in srgb, var(--success) 16%, var(--card))" stroke="var(--border)" stroke-width="1.5"/>
          <path d="M510,145 C530,115 585,80 655,70 C725,65 795,78 835,105 C855,135 835,180 790,190 C755,198 730,175 710,195 C695,210 665,200 650,185 C615,190 585,205 555,205 C520,205 495,175 510,145 Z" fill="color-mix(in srgb, var(--primary) 12%, var(--card))" stroke="var(--border)" stroke-width="1.5"/>

          <text x="360" y="295" fill="var(--muted-foreground)" font-size="11" font-style="italic" text-anchor="middle">OCEANO ATLÂNTICO · 662 ANOS DE TRAVESSIAS (1364–2026)</text>

          <!-- Arcos migratórios históricos -->
          <!-- Espanha -> Portugal -> Brasil (Bustamante 1364-1700) -->
          <path d="M590,160 Q400,65 225,225" fill="none" stroke="#9f1239" stroke-width="2.6" stroke-dasharray="6,4" marker-end="url(#arr)"/>
          <text x="415" y="106" fill="#9f1239" font-size="10.5" font-weight="700" text-anchor="middle">Fortes Bustamante (1364 → séc. XVII)</text>

          <!-- Portugal -> SP / MG (Faria, Cabral, Vilela, Nogueira c.1470-1750) -->
          <path d="M540,175 Q380,145 215,245" fill="none" stroke="#15803d" stroke-width="2.6" marker-end="url(#arr)"/>
          <text x="385" y="170" fill="#15803d" font-size="10.5" font-weight="700" text-anchor="middle">Faria / Cabral / Vilela (c.1470 → 1750)</text>

          <!-- Antuérpia (BE) -> Lisboa -> MG (Caldeira Brant 1643) -->
          <path d="M648,96 Q590,125 545,170" fill="none" stroke="#ca8a04" stroke-width="2.4" stroke-dasharray="4,3"/>
          <text x="602" y="114" fill="#ca8a04" font-size="10" font-weight="700" text-anchor="middle">Brant (1643)</text>

          <!-- Império Austríaco / Verona (AT/IT) -> Gênova -> Rio -> MG (Corradi 1888 Vapor Tibet) -->
          <path d="M745,128 Q510,265 232,238" fill="none" stroke="#1d4ed8" stroke-width="2.8" marker-end="url(#arr)"/>
          <text x="510" y="236" fill="#1d4ed8" font-size="10.5" font-weight="700" text-anchor="middle">Corradi &amp; Corlaiti · Vapor Tibet (02/05/1888)</text>

          <!-- Polos Geográficos -->
          <g font-family="sans-serif" font-size="11" font-weight="700">
            <circle cx="590" cy="160" r="6" fill="#9f1239"/><text x="600" y="164" fill="var(--foreground)">🇪🇸 Astúrias / Cantábria (1364)</text>
            <circle cx="540" cy="175" r="6" fill="#15803d"/><text x="530" y="196" fill="var(--foreground)" text-anchor="middle">🇵🇹 Braga · Porto · Lisboa · Madeira</text>
            <circle cx="648" cy="96" r="6" fill="#ca8a04"/><text x="658" y="92" fill="var(--foreground)">🇧🇪 Antuérpia / Flandres (1605–1643)</text>
            <circle cx="745" cy="128" r="6" fill="#1d4ed8"/><text x="745" y="114" fill="var(--foreground)" text-anchor="middle">🇦🇹→🇮🇹 Imp. Austríaco / Roverè Veronese</text>
            <circle cx="222" cy="235" r="8" fill="#0284c7" stroke="#fff" stroke-width="2"/><text x="218" y="266" fill="var(--foreground)" text-anchor="middle">🇧🇷 Itaúna · MG (SP / RJ / Barbacena / Pitangui / Itabirito)</text>
          </g>
        </svg>
      `;

      const pills = order.map(c => `
        <span class="flag-pill">
          ${{flagSVG(c, 18, 12)}}
          <span>${{esc(DATA.countries[c].short)}}</span>
          <span class="mono muted">(${{countryTotals[c] || 0}})</span>
        </span>
      `).join('');

      const rows = DATA.gen_timeline.map(g => {{
        const tot = Math.max(1, Object.values(g.counts).reduce((a,b) => a+b, 0));
        const segs = order.filter(c => g.counts[c]).map(c => {{
          const pct = (g.counts[c] / tot) * 100;
          return `<div title="${{esc(DATA.countries[c].name)}}: ${{g.counts[c]}}" style="width:${{pct.toFixed(1)}}%;background:${{DATA.countries[c].color}};height:100%;"></div>`;
        }}).join('');
        const flags = order.filter(c => g.counts[c]).map(c =>
          `<span class="flag-pill" style="padding:1px 6px;">${{flagSVG(c, 15, 10)}} <span>${{g.counts[c]}}</span></span>`
        ).join('');
        return `
          <div class="gen-row" data-jump-gen="${{g.gen}}" title="Clique para abrir o grafo até a Geração ${{g.gen}}">
            <div>
              <div style="font-weight:700;">Gen ${{g.gen}} <span class="xs mono muted">(${{g.total}} pess.)</span></div>
              <div class="xs mono muted">${{esc(g.era)}}</div>
            </div>
            <div>
              <div class="bar-track">${{segs}}</div>
              <div class="xs muted" style="margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${{esc(g.places.join(' · ') || 'Brasil')}}</div>
            </div>
            <div class="row" style="justify-content:flex-end;">${{flags}}</div>
          </div>
        `;
      }}).join('');

      geoView.innerHTML = `
        <div class="geo-wrap">
          <div class="map-card">
            <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px;">
              <div>
                <div style="font-size:16px;font-weight:700;">Onde Cada Geração Estava ao Longo do Tempo (1364–2026)</div>
                <div class="xs muted">Rotas transatlânticas e soberanias históricas — incluindo Roverè Veronese sob o Império Austríaco (1815–1866) antes da unificação italiana.</div>
              </div>
              <div class="row">${{pills}}</div>
            </div>
            ${{mapSvg}}
          </div>

          <div class="map-card">
            <div style="font-size:14px;font-weight:700;margin-bottom:8px;">Linha do Tempo Geográfica por Geração (Gen 0 → Gen −22) — clique em qualquer geração para abrir no grafo</div>
            ${{rows}}
          </div>
        </div>
      `;

      geoView.addEventListener('click', e => {{
        const row = e.target.closest('[data-jump-gen]');
        if (!row) return;
        const g = Number(row.getAttribute('data-jump-gen'));
        activeLane = 'ALL';
        minGenCutoff = g >= -5 ? -5 : (g >= -8 ? -8 : -22);
        document.getElementById('depthSelect').value = String(minGenCutoff);
        renderLaneButtons();
        switchView('graph');
        buildCleanLayout();
        const sample = simNodes.find(n => n.gen === g);
        if (sample) {{
          const k = 0.72;
          camTarget = {{ x: W/2 - sample.homeX * k, y: H/2 - sample.homeY * k, k }};
        }}
      }});
    }}

    // =========================================================================
    // RENDERIZAÇÃO DO PAINEL 3: HERÁLDICA & MITOS FUNDACIONAIS DAS 7 CASAS
    // =========================================================================
    function renderHeraldryView() {{
      const cards = DATA.lanes.map(l => {{
        const count = DATA.nodes.filter(n => n.lane === l.id).length;
        const flags = l.flags.map(c => `<span class="flag-pill">${{flagSVG(c, 16, 11)}} ${{esc(DATA.countries[c].short)}}</span>`).join('');
        return `
          <article class="house-card" style="border-top:4px solid ${{l.light}};">
            <div style="display:flex;gap:12px;align-items:flex-start;">
              ${{coatSVG(l.id, 66)}}
              <div style="flex:1;min-width:0;">
                <div style="font-size:15px;font-weight:700;">${{esc(l.label)}}</div>
                <div class="xs muted" style="margin-top:2px;">${{esc(l.subtitle)}}</div>
                <div class="row" style="margin-top:6px;">
                  ${{flags}}
                  <span class="xs mono muted">${{count}} pessoas</span>
                </div>
              </div>
            </div>
            <div class="subcard">
              <div class="xs muted" style="font-weight:700;text-transform:uppercase;margin-bottom:3px;">Brasonamento Heráldico</div>
              <div>${{esc(l.blazon)}}</div>
              <div class="xs muted" style="margin-top:4px;font-style:italic;">Status heráldico: ${{esc(l.heraldry_status)}}</div>
            </div>
            ${{l.austria_note ? `<div class="subcard" style="border-left:3px solid #dc2626;"><strong>🇦🇹 Origem Austríaca &amp; XIII Comuni Cimbri:</strong> ${{esc(l.austria_note)}}</div>` : ''}}
            <div class="subcard">
              <div class="xs muted" style="font-weight:700;text-transform:uppercase;margin-bottom:3px;">Mito Fundacional &amp; Tradição: ${{esc(l.myth_title)}}</div>
              <div>${{esc(l.myth_text)}}</div>
            </div>
            <div class="xs"><strong>Rota Histórica:</strong> ${{esc(l.route)}}</div>
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:auto;padding-top:6px;border-top:1px solid var(--border);">
              <span class="xs mono muted" style="flex:1;">GPS: ${{esc(l.gps_verdict)}}</span>
              <button data-open-lane="${{l.id}}" class="ctrl active">Ver no Grafo →</button>
            </div>
          </article>
        `;
      }}).join('');

      heraldryView.innerHTML = `
        <div style="max-width:1320px;margin:0 auto 14px auto;">
          <div style="font-size:17px;font-weight:700;">Heráldica, Origens Geopolíticas e Mitos Fundacionais das 7 Casas</div>
          <div class="xs muted" style="margin-top:3px;">Em rigor ao Genealogical Proof Standard (GPS), separamos claramente o <strong>armorial tradicional dos sobrenomes</strong> e os <strong>mitos fundacionais</strong> dos <strong>fatos primários documentados</strong>.</div>
        </div>
        <div class="grid-cards">${{cards}}</div>
      `;

      heraldryView.addEventListener('click', e => {{
        const b = e.target.closest('[data-open-lane]');
        if (!b) return;
        activeLane = b.getAttribute('data-open-lane');
        minGenCutoff = -22;
        document.getElementById('depthSelect').value = '-22';
        renderLaneButtons();
        switchView('graph');
        buildCleanLayout();
      }});
    }}

    // Barra de faixas ascendentes
    let activeLane = 'ALL';
    let minGenCutoff = -5;
    function renderLaneButtons() {{
      const btns = [
        {{ id:'ALL', html:'Todas as 7 Casas' }},
        {{ id:'SIDE_I001', html:'Lado I001 (Corradi / Faria / Cabral)' }},
        {{ id:'SIDE_I002', html:'Lado I002 (Bustamante / Nogueira / Vilela)' }},
        ...DATA.lanes.map(l => ({{
          id: l.id,
          html: l.flags.map(c => flagSVG(c, 13, 9)).join('') + ' ' + esc(l.label.replace(/^Casa\\s+/, ''))
        }}))
      ];
      laneBar.innerHTML = btns.map(b =>
        `<button data-lane="${{b.id}}" class="ctrl ${{activeLane === b.id ? 'active' : ''}}">${{b.html}}</button>`
      ).join('');
    }}
    renderLaneButtons();
    laneBar.addEventListener('click', e => {{
      const b = e.target.closest('[data-lane]');
      if (!b) return;
      activeLane = b.getAttribute('data-lane');
      renderLaneButtons();
      if (DATA.lanes.some(l => l.id === activeLane)) {{
        minGenCutoff = -22;
        document.getElementById('depthSelect').value = '-22';
      }}
      buildCleanLayout();
    }});

    const stage = document.getElementById('stage');
    const canvas = document.getElementById('graphCanvas');
    const ctx = canvas.getContext('2d');
    let W = 900, H = 620, DPR = Math.min(window.devicePixelRatio || 1, 2);

    function getTheme() {{
      const cs = getComputedStyle(document.documentElement);
      const bg = cs.getPropertyValue('--background').trim() || '#f6f5f0';
      const isDark = document.documentElement.classList.contains('dark');
      return {{
        bg,
        fg: cs.getPropertyValue('--foreground').trim() || '#181c20',
        muted: cs.getPropertyValue('--muted-foreground').trim() || '#5b6470',
        card: cs.getPropertyValue('--card').trim() || '#ffffff',
        border: cs.getPropertyValue('--border').trim() || '#dcd8ce',
        primary: cs.getPropertyValue('--primary').trim() || '#1f5c87',
        success: cs.getPropertyValue('--success').trim() || '#1a7f37',
        warning: cs.getPropertyValue('--warning').trim() || '#9a6700',
        error: cs.getPropertyValue('--error').trim() || '#cf222e',
        isDark
      }};
    }}
    let THEME = getTheme();

    let simNodes = [], simById = {{}}, visFams = [], laneBoxes = [], headerHitZones = [];
    let floatingOn = true, selectedId = null, hoveredId = null, draggedNode = null;
    let isPanning = false, panStart = {{x:0,y:0}}, downPos = {{x:0,y:0}}, moved = false;
    let cam = {{ x:0, y:0, k:0.85 }}, camTarget = null;
    let photoIdx = 0;

    const ROW_H = 166;
    const NODE_GAP = 160;
    const COUPLE_GAP = 128;
    const LANE_PAD = 76;
    const LANE_GAP = 86;

    function buildCleanLayout() {{
      const keep = new Set(DATA.nodes.filter(n => {{
        if (n.gen < minGenCutoff) return false;
        if (activeLane === 'SIDE_I001') return n.side === 'I001';
        if (activeLane === 'SIDE_I002') return n.side === 'I002';
        if (activeLane !== 'ALL') return n.lane === activeLane;
        return true;
      }}).map(n => n.id));

      const activeNodes = DATA.nodes.filter(n => keep.has(n.id));
      visFams = DATA.families.filter(f => {{
        const hasP = (f.h && keep.has(f.h)) || (f.w && keep.has(f.w));
        const hasK = (f.kids || []).some(k => keep.has(k));
        return (hasP && hasK) || (f.h && f.w && keep.has(f.h) && keep.has(f.w)) || ((f.kids || []).filter(k => keep.has(k)).length > 1);
      }});

      const gensPresent = [...new Set(activeNodes.map(n => n.gen))].sort((a,b) => b - a);
      const genToRow = Object.fromEntries(gensPresent.map((g, i) => [g, -i]));

      const activeLanes = DATA.lanes.filter(l => activeNodes.some(n => n.lane === l.id));
      simNodes = [];
      simById = {{}};
      laneBoxes = [];

      let cursorX = 0;
      activeLanes.forEach(lane => {{
        const lNodes = activeNodes.filter(n => n.lane === lane.id);
        const byGen = {{}};
        lNodes.forEach(n => (byGen[n.gen] ||= []).push(n));

        const localX = {{}};
        const lGens = Object.keys(byGen).map(Number).sort((a,b) => b - a);
        let maxLaneW = 260;

        lGens.forEach(g => {{
          const list = byGen[g].slice().sort((a,b) => a.id.localeCompare(b.id));
          list.sort((a,b) => {{
            const ca = rels[a.id].children.filter(cid => localX[cid] !== undefined);
            const cb = rels[b.id].children.filter(cid => localX[cid] !== undefined);
            const ma = ca.length ? ca.reduce((s,c) => s + localX[c], 0) / ca.length : 0;
            const mb = cb.length ? cb.reduce((s,c) => s + localX[c], 0) / cb.length : 0;
            if (ma !== mb) return ma - mb;
            return a.id.localeCompare(b.id);
          }});

          const units = [];
          const used = new Set();
          list.forEach(n => {{
            if (used.has(n.id)) return;
            const sp = rels[n.id].spouses.find(sid => list.some(x => x.id === sid && !used.has(sid)));
            if (sp) {{
              units.push([n.id, sp]); used.add(n.id); used.add(sp);
            }} else {{
              const sibs = rels[n.id].siblings.filter(sid => list.some(x => x.id === sid && !used.has(sid)));
              const grp = [n.id, ...sibs]; grp.forEach(id => used.add(id)); units.push(grp);
            }}
          }});

          const rowPositions = [];
          let rx = 0;
          units.forEach((u, uIdx) => {{
            if (uIdx > 0) rx += NODE_GAP;
            u.forEach((pid, i) => {{
              if (i > 0) rx += (u.length === 2 && rels[u[0]].spouses.includes(u[1])) ? COUPLE_GAP : NODE_GAP;
              rowPositions.push({{ id: pid, x: rx }});
            }});
          }});
          const rowW = rx;
          maxLaneW = Math.max(maxLaneW, rowW);
          const shift = -rowW / 2;
          rowPositions.forEach(rp => {{ localX[rp.id] = rp.x + shift; }});
        }});

        lGens.forEach(g => {{
          const row = byGen[g].slice().sort((a,b) => localX[a.id] - localX[b.id]);
          row.forEach(n => {{
            const kids = rels[n.id].children.filter(c => localX[c] !== undefined);
            if (kids.length) {{
              const avg = kids.reduce((s,c) => s + localX[c], 0) / kids.length;
              localX[n.id] = localX[n.id] * 0.45 + avg * 0.55;
            }}
          }});
          row.sort((a,b) => localX[a.id] - localX[b.id]);
          for (let i = 1; i < row.length; i++) {{
            const prev = row[i-1], cur = row[i];
            const minSep = rels[prev.id].spouses.includes(cur.id) ? COUPLE_GAP : NODE_GAP;
            if (localX[cur.id] - localX[prev.id] < minSep) localX[cur.id] = localX[prev.id] + minSep;
          }}
          const minRx = localX[row[0].id], maxRx = localX[row[row.length - 1].id];
          const mid = (minRx + maxRx) / 2;
          row.forEach(n => localX[n.id] -= mid);
          maxLaneW = Math.max(maxLaneW, maxRx - minRx);
        }});

        const laneW = maxLaneW + LANE_PAD * 2;
        const laneCenterX = cursorX + laneW / 2;
        const minRowY = Math.min(...lNodes.map(n => genToRow[n.gen] * ROW_H));
        const maxRowY = Math.max(...lNodes.map(n => genToRow[n.gen] * ROW_H));

        laneBoxes.push({{
          lane,
          x: cursorX,
          w: laneW,
          topY: minRowY - 125,
          botY: maxRowY + 85,
          count: lNodes.length
        }});

        lNodes.forEach((n, idx) => {{
          const hx = laneCenterX + localX[n.id];
          const hy = genToRow[n.gen] * ROW_H;
          const r = n.has_photo ? 31 : (n.gen === 0 ? 25 : 21);
          const sn = {{
            ...n,
            homeX: hx, homeY: hy,
            x: hx, y: hy, vx: 0, vy: 0,
            r,
            phase: (idx * 1.31 + Math.abs(n.gen) * 0.83) % (Math.PI * 2),
            speed: 0.72 + (idx % 5) * 0.12
          }};
          simNodes.push(sn);
          simById[n.id] = sn;
        }});

        cursorX += laneW + LANE_GAP;
      }});

      const sibPairs = visFams.reduce((acc, f) => {{
        const k = (f.kids || []).filter(cid => simById[cid]).length;
        return acc + (k > 1 ? k - 1 : 0);
      }}, 0);
      document.getElementById('counterPill').textContent = `${{simNodes.length}} nós · ${{activeLanes.length}} casas · ${{sibPairs}} laços de irmãos`;
      fitView(false);
    }}

    function stepElasticReturn() {{
      for (let i = 0; i < simNodes.length; i++) {{
        const n = simNodes[i];
        if (n === draggedNode) {{ n.vx = 0; n.vy = 0; continue; }}
        n.vx += (n.homeX - n.x) * 0.045;
        n.vy += (n.homeY - n.y) * 0.06;
        n.vx *= 0.80; n.vy *= 0.80;
        n.x += n.vx; n.y += n.vy;
      }}
    }}

    const w2s = (wx, wy) => ({{ x: wx * cam.k + cam.x, y: wy * cam.k + cam.y }});
    const s2w = (sx, sy) => ({{ x: (sx - cam.x) / cam.k, y: (sy - cam.y) / cam.k }});

    function fitView(smooth = true) {{
      if (!simNodes.length) return;
      let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
      laneBoxes.forEach(b => {{
        minX = Math.min(minX, b.x); maxX = Math.max(maxX, b.x + b.w);
        minY = Math.min(minY, b.topY); maxY = Math.max(maxY, b.botY);
      }});
      const pad = 34;
      const kW = (W - pad*2) / Math.max(300, maxX - minX), kH = (H - pad*2) / Math.max(260, maxY - minY);
      let k = Math.min(1.0, Math.max(0.14, Math.min(kW, kH)));
      // Celular em retrato: prioriza legibilidade (ajusta pela altura, arrasta-se para os lados)
      if (W < 600) k = Math.min(1.0, Math.max(k, Math.min(kH, 0.5)));
      const target = {{ x: W/2 - ((minX+maxX)/2)*k, y: H/2 - ((minY+maxY)/2)*k, k }};
      if (smooth) camTarget = target; else {{ cam = target; camTarget = null; }}
    }}

    function flyTo(id) {{
      if (currentView !== 'graph') switchView('graph');
      let n = simById[id];
      if (!n) {{
        activeLane = 'ALL'; minGenCutoff = -22;
        document.getElementById('depthSelect').value = '-22';
        renderLaneButtons();
        buildCleanLayout();
        n = simById[id];
      }}
      if (!n) return;
      const k = Math.max(cam.k, 0.95);
      const ox = window.innerWidth >= 768 ? -140 : 0;
      camTarget = {{ x: W/2 + ox - n.homeX * k, y: H/2 - n.homeY * k, k }};
      openBioDrawer(id);
    }}

    function resize() {{
      const r = stage.getBoundingClientRect();
      W = Math.max(300, r.width); H = Math.max(300, r.height);
      DPR = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(W * DPR); canvas.height = Math.floor(H * DPR);
      ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    }}

    function draw(nowMs) {{
      if (currentView !== 'graph') {{ requestAnimationFrame(draw); return; }}
      const t = nowMs * 0.001;
      stepElasticReturn();
      if (camTarget) {{
        cam.x += (camTarget.x - cam.x) * 0.14;
        cam.y += (camTarget.y - cam.y) * 0.14;
        cam.k += (camTarget.k - cam.k) * 0.14;
        if (Math.abs(camTarget.x - cam.x) < 0.6 && Math.abs(camTarget.y - cam.y) < 0.6 && Math.abs(camTarget.k - cam.k) < 0.003) {{
          cam = {{ ...camTarget }}; camTarget = null;
        }}
      }}

      ctx.clearRect(0, 0, W, H);
      ctx.fillStyle = THEME.bg;
      ctx.fillRect(0, 0, W, H);

      // 1) Faixas verticais das 7 Casas com Escudo Heráldico + Bandeirinhas clicáveis
      headerHitZones = [];
      laneBoxes.forEach(box => {{
        const tl = w2s(box.x, box.topY);
        const br = w2s(box.x + box.w, box.botY);
        const bw = br.x - tl.x, bh = br.y - tl.y;
        const col = THEME.isDark ? box.lane.dark : box.lane.light;
        ctx.save();
        ctx.fillStyle = THEME.isDark ? box.lane.tintDark : box.lane.tintLight;
        ctx.strokeStyle = THEME.isDark ? 'rgba(255,255,255,0.07)' : 'rgba(0,0,0,0.08)';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.roundRect ? ctx.roundRect(tl.x, tl.y, bw, bh, 14) : ctx.rect(tl.x, tl.y, bw, bh);
        ctx.fill(); ctx.stroke();

        // Cabeçalho heráldico fixo no topo visível da faixa
        const headY = Math.max(8, tl.y + 8);
        if (headY < br.y - 36 && bw > 64) {{
          const cx = tl.x + bw / 2;
          const shW = 24, shH = 27;
          const shImg = shieldImgs[box.lane.id];
          const pillW = Math.min(bw - 12, 238);
          const pillX = cx - pillW / 2;
          const pillH = 38;
          ctx.fillStyle = THEME.isDark ? 'rgba(20,28,36,0.92)' : 'rgba(255,255,255,0.94)';
          ctx.strokeStyle = col;
          ctx.lineWidth = 1.2;
          ctx.beginPath();
          ctx.roundRect ? ctx.roundRect(pillX, headY, pillW, pillH, 10) : ctx.rect(pillX, headY, pillW, pillH);
          ctx.fill(); ctx.stroke();

          if (shImg && shImg.complete) {{
            ctx.drawImage(shImg, pillX + 7, headY + 5, shW, shH);
          }}
          ctx.font = '700 11.5px -apple-system, BlinkMacSystemFont, sans-serif';
          ctx.fillStyle = col;
          ctx.textAlign = 'left';
          ctx.textBaseline = 'top';
          const shortTitle = box.lane.label.replace(/^Casa\\s+/, '');
          ctx.fillText(shortTitle, pillX + 36, headY + 6, pillW - 44);

          // Bandeirinhas da rota da Casa
          let fx = pillX + 36;
          box.lane.flags.forEach(fc => {{
            drawCanvasFlag(ctx, fc, fx, headY + 22, 14, 9.5);
            fx += 18;
          }});
          ctx.font = '500 9.5px sans-serif';
          ctx.fillStyle = THEME.muted;
          ctx.fillText('heráldica/mito ⓘ', fx + 2, headY + 22);

          headerHitZones.push({{ laneId: box.lane.id, x: pillX, y: headY, w: pillW, h: pillH }});
        }}
        ctx.restore();
      }});

      // 2) Régua horizontal de Gerações com época + bandeirinhas de onde a geração estava!
      const genMap = new Map();
      simNodes.forEach(n => genMap.set(n.gen, n.homeY));
      ctx.save();
      genMap.forEach((hy, g) => {{
        const sy = hy * cam.k + cam.y;
        if (sy < -24 || sy > H + 24) return;
        ctx.strokeStyle = THEME.isDark ? 'rgba(255,255,255,0.045)' : 'rgba(0,0,0,0.05)';
        ctx.beginPath(); ctx.moveTo(0, sy); ctx.lineTo(W, sy); ctx.stroke();

        const gt = genTimelineById[g];
        const era = gt ? gt.era : '';
        const codes = gt ? ['ES','PT','BE','AT','IT','BR'].filter(c => gt.counts[c]) : [];
        const boxW = 92 + codes.length * 16;
        ctx.fillStyle = THEME.isDark ? 'rgba(13,18,24,0.82)' : 'rgba(246,245,240,0.88)';
        ctx.fillRect(4, sy - 19, boxW, 18);
        ctx.font = '700 10.5px ui-monospace, SFMono-Regular, Menlo, monospace';
        ctx.fillStyle = THEME.muted;
        ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
        ctx.fillText(`G${{g}} ${{era.split('–')[0]}}`, 8, sy - 10);
        let fx = 90;
        codes.forEach(c => {{
          drawCanvasFlag(ctx, c, fx, sy - 14.5, 13, 8.8);
          fx += 16;
        }});
      }});
      ctx.restore();

      // Foco ao passar o mouse ou selecionar
      const activeId = hoveredId || selectedId;
      let focus = null;
      if (activeId && simById[activeId]) {{
        const r = rels[activeId];
        focus = new Set([activeId, ...r.parents, ...r.children, ...r.siblings, ...r.spouses]);
      }}

      const pos = {{}};
      simNodes.forEach(n => {{
        const ox = (floatingOn && n !== draggedNode) ? Math.cos(t * n.speed * 0.85 + n.phase) * 2.6 : 0;
        const oy = (floatingOn && n !== draggedNode) ? Math.sin(t * n.speed + n.phase) * 3.8 : 0;
        pos[n.id] = w2s(n.x + ox, n.y + oy);
      }});

      // 3) Conexões limpas (Cônjuges + Tronco vertical do ponto médio + Irmãos laterais)
      visFams.forEach(f => {{
        const ph = f.h && pos[f.h] ? pos[f.h] : null;
        const pw = f.w && pos[f.w] ? pos[f.w] : null;
        const visKids = (f.kids || []).filter(cid => pos[cid]);
        const involved = [f.h, f.w, ...visKids].filter(Boolean);
        const famHi = !focus || involved.some(id => id === activeId);

        ctx.save();
        ctx.globalAlpha = famHi ? 0.92 : (focus ? 0.12 : 0.58);

        let originPt = null;
        if (ph && pw) {{
          ctx.strokeStyle = '#d97706';
          ctx.lineWidth = famHi && focus ? 2.2 : 1.5;
          ctx.beginPath();
          ctx.moveTo(ph.x, ph.y - 2); ctx.lineTo(pw.x, pw.y - 2);
          ctx.moveTo(ph.x, ph.y + 2); ctx.lineTo(pw.x, pw.y + 2);
          ctx.stroke();
          originPt = {{ x: (ph.x + pw.x) / 2, y: (ph.y + pw.y) / 2 }};
          ctx.fillStyle = '#d97706';
          ctx.beginPath(); ctx.arc(originPt.x, originPt.y, Math.max(2.5, 3.5 * cam.k), 0, Math.PI * 2); ctx.fill();
        }} else if (ph) {{ originPt = ph; }} else if (pw) {{ originPt = pw; }}

        if (originPt && visKids.length) {{
          visKids.forEach(cid => {{
            const pk = pos[cid];
            const midY = (originPt.y + pk.y) / 2;
            const childHi = !focus || (focus.has(cid) && (cid === activeId || f.h === activeId || f.w === activeId));
            ctx.save();
            ctx.globalAlpha = childHi ? 0.92 : (focus ? 0.12 : 0.55);
            const laneObj = laneById[simById[cid].lane];
            ctx.strokeStyle = childHi && focus ? THEME.primary : (THEME.isDark ? laneObj.dark : laneObj.light);
            ctx.lineWidth = childHi && focus ? 2.4 : 1.5;
            ctx.beginPath();
            ctx.moveTo(originPt.x, originPt.y);
            ctx.bezierCurveTo(originPt.x, midY, pk.x, midY, pk.x, pk.y);
            ctx.stroke();
            ctx.restore();
          }});
        }}

        if (visKids.length > 1) {{
          const sortedKids = visKids.slice().sort((a,b) => pos[a].x - pos[b].x);
          for (let i = 0; i < sortedKids.length - 1; i++) {{
            const p1 = pos[sortedKids[i]], p2 = pos[sortedKids[i+1]];
            const midX = (p1.x + p2.x) / 2;
            const archY = Math.min(p1.y, p2.y) - 24 * cam.k;
            ctx.strokeStyle = '#0ea5a4';
            ctx.lineWidth = famHi && focus ? 2.5 : 1.9;
            ctx.setLineDash([6, 4]);
            ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.quadraticCurveTo(midX, archY, p2.x, p2.y); ctx.stroke();
            ctx.setLineDash([]);
            if (cam.k > 0.52 && famHi) {{
              ctx.fillStyle = '#0ea5a4'; ctx.font = '600 10.5px sans-serif'; ctx.textAlign = 'center';
              ctx.fillText('irmãos', midX, archY + 7);
            }}
          }}
        }}
        ctx.restore();
      }});

      // 4) Nós flutuantes + Bandeirinhas de país por ancestral
      simNodes.forEach(n => {{
        const pt = pos[n.id], r = Math.max(8, n.r * cam.k);
        if (pt.x + r + 100 < 0 || pt.x - r - 100 > W || pt.y + r + 55 < 0 || pt.y - r - 55 > H) return;
        const isSel = n.id === selectedId, isHov = n.id === hoveredId, dim = focus && !focus.has(n.id);
        const laneObj = laneById[n.lane] || DATA.lanes[0];
        const col = THEME.isDark ? laneObj.dark : laneObj.light;
        const stCol = n.status === 'CONFIRMADO' ? THEME.success : (n.status === 'PROVAVEL' ? THEME.warning : THEME.error);

        ctx.save();
        ctx.globalAlpha = dim ? 0.2 : 1;

        if (isSel || isHov || n.has_photo) {{
          ctx.beginPath(); ctx.arc(pt.x, pt.y, r + (isSel ? 7 : 5), 0, Math.PI * 2);
          ctx.fillStyle = isSel ? 'rgba(59,130,246,0.25)' : (n.has_photo ? 'rgba(217,119,6,0.22)' : 'rgba(148,163,184,0.2)');
          ctx.fill();
        }}

        ctx.beginPath(); ctx.arc(pt.x, pt.y, r, 0, Math.PI * 2);
        ctx.fillStyle = THEME.card; ctx.fill();

        const img = portraitImgs[n.id];
        if (img && img.complete && img.naturalWidth > 0) {{
          ctx.save(); ctx.beginPath(); ctx.arc(pt.x, pt.y, r - 1.5, 0, Math.PI * 2); ctx.clip();
          ctx.drawImage(img, pt.x - r, pt.y - r, r * 2, r * 2);
          ctx.restore();
        }} else {{
          ctx.beginPath(); ctx.arc(pt.x, pt.y, r - 1.5, 0, Math.PI * 2);
          ctx.fillStyle = col; ctx.globalAlpha = dim ? 0.16 : (THEME.isDark ? 0.25 : 0.14); ctx.fill();
          ctx.globalAlpha = dim ? 0.2 : 1;
          if (r >= 11) {{
            const parts = n.name.replace(/["()]/g,'').split(/\\s+/).filter(Boolean);
            const init = ((parts[0]?.[0]||'') + (parts[parts.length-1]?.[0]||'')).toUpperCase();
            ctx.fillStyle = col;
            ctx.font = `700 ${{Math.max(10, Math.round(r*0.6))}}px sans-serif`;
            ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
            ctx.fillText(init, pt.x, pt.y + 0.5);
          }}
        }}

        ctx.beginPath(); ctx.arc(pt.x, pt.y, r, 0, Math.PI * 2);
        ctx.strokeStyle = isSel ? THEME.primary : (n.has_photo ? '#d97706' : col);
        ctx.lineWidth = isSel ? 3.2 : (n.has_photo ? 2.6 : 2); ctx.stroke();

        // Bolinha de status GPS (topo direito)
        if (r >= 12) {{
          ctx.beginPath(); ctx.arc(pt.x + r*0.72, pt.y - r*0.72, Math.max(3, r*0.18), 0, Math.PI * 2);
          ctx.fillStyle = stCol; ctx.fill(); ctx.strokeStyle = THEME.card; ctx.lineWidth = 1.5; ctx.stroke();
        }}

        // Bandeirinha(s) do país histórico no canto superior esquerdo do nó!
        if (r >= 12 && n.countries && n.countries.length) {{
          const flist = n.countries.slice(0, 2);
          let fx = pt.x - r - 4;
          const fy = pt.y - r - 2;
          flist.forEach(fc => {{
            drawCanvasFlag(ctx, fc, fx, fy, 13, 8.8);
            fx += 14.5;
          }});
        }}

        // Rótulo legível sem sobreposição
        if (cam.k >= 0.42 || isSel || isHov || n.has_photo || n.gen >= -1 || (focus && focus.has(n.id))) {{
          const fs = Math.max(11, Math.min(12.5, Math.round(12 * Math.pow(cam.k, 0.22))));
          ctx.font = `${{(isSel || n.has_photo) ? '700' : '600'}} ${{fs}}px -apple-system, BlinkMacSystemFont, sans-serif`;
          ctx.textAlign = 'center'; ctx.textBaseline = 'top';
          const lbl = (cam.k >= 0.85 || isSel || isHov) ? n.name : n.short;
          const tw = ctx.measureText(lbl).width, ly = pt.y + r + 4;
          ctx.fillStyle = THEME.isDark ? 'rgba(13,18,24,0.84)' : 'rgba(255,255,255,0.9)';
          ctx.fillRect(pt.x - tw/2 - 4, ly - 1, tw + 8, fs + 4);
          ctx.fillStyle = THEME.fg; ctx.fillText(lbl, pt.x, ly + 1);
          if ((cam.k >= 0.72 || isSel || isHov) && (n.birth || n.death)) {{
            const sp = [n.birth ? '*'+n.birth : '', n.death ? '†'+n.death : ''].filter(Boolean).join(' · ');
            ctx.font = '500 10.5px ui-monospace, monospace'; ctx.fillStyle = THEME.muted;
            ctx.fillText(sp, pt.x, ly + fs + 4);
          }}
        }}
        ctx.restore();
      }});

      requestAnimationFrame(draw);
    }}

    function hitHeader(sx, sy) {{
      return headerHitZones.find(h => sx >= h.x && sx <= h.x + h.w && sy >= h.y && sy <= h.y + h.h) || null;
    }}
    function hitAt(sx, sy) {{
      const w = s2w(sx, sy);
      for (let i = simNodes.length - 1; i >= 0; i--) {{
        const n = simNodes[i], hr = n.r + 8 / cam.k;
        if ((w.x - n.x)**2 + (w.y - n.y)**2 <= hr*hr) return n;
      }}
      return null;
    }}

    // Pinça (2 dedos) para zoom em telas de toque
    const activePointers = new Map();
    let pinch = null;
    function pinchMetrics() {{
      const rc = canvas.getBoundingClientRect();
      const [a, b] = [...activePointers.values()];
      return {{ d: Math.hypot(a.x - b.x, a.y - b.y), mx: (a.x + b.x) / 2 - rc.left, my: (a.y + b.y) / 2 - rc.top }};
    }}
    canvas.addEventListener('pointerdown', e => {{
      activePointers.set(e.pointerId, {{ x: e.clientX, y: e.clientY }});
      if (activePointers.size === 2) {{
        draggedNode = null; isPanning = false; moved = true; camTarget = null;
        const m = pinchMetrics();
        pinch = {{ d0: Math.max(10, m.d), k0: cam.k, w: s2w(m.mx, m.my) }};
        canvas.setPointerCapture(e.pointerId);
        return;
      }}
      const rc = canvas.getBoundingClientRect(), sx = e.clientX - rc.left, sy = e.clientY - rc.top;
      downPos = {{x:sx, y:sy}}; moved = false; camTarget = null;
      if (hitHeader(sx, sy)) return;
      const h = hitAt(sx, sy);
      if (h) {{ draggedNode = h; canvas.setPointerCapture(e.pointerId); canvas.style.cursor = 'grabbing'; }}
      else {{ isPanning = true; panStart = {{ x: sx - cam.x, y: sy - cam.y }}; canvas.setPointerCapture(e.pointerId); canvas.style.cursor = 'grabbing'; }}
    }});
    canvas.addEventListener('pointermove', e => {{
      if (activePointers.has(e.pointerId)) activePointers.set(e.pointerId, {{ x: e.clientX, y: e.clientY }});
      if (pinch && activePointers.size >= 2) {{
        const m = pinchMetrics();
        cam.k = Math.min(2.5, Math.max(0.12, pinch.k0 * (m.d / pinch.d0)));
        cam.x = m.mx - pinch.w.x * cam.k; cam.y = m.my - pinch.w.y * cam.k;
        return;
      }}
      const rc = canvas.getBoundingClientRect(), sx = e.clientX - rc.left, sy = e.clientY - rc.top;
      if (Math.hypot(sx - downPos.x, sy - downPos.y) > 4) moved = true;
      if (draggedNode) {{ const w = s2w(sx, sy); draggedNode.x = w.x; draggedNode.y = w.y; }}
      else if (isPanning) {{ cam.x = sx - panStart.x; cam.y = sy - panStart.y; }}
      else {{
        const hh = hitHeader(sx, sy);
        const h = hh ? null : hitAt(sx, sy);
        hoveredId = h ? h.id : null;
        canvas.style.cursor = (hh || h) ? 'pointer' : 'grab';
      }}
    }});
    const endPointer = e => {{
      activePointers.delete(e.pointerId);
      if (activePointers.size < 2) pinch = null;
    }};
    canvas.addEventListener('pointercancel', e => {{ endPointer(e); draggedNode = null; isPanning = false; }});
    canvas.addEventListener('pointerup', e => {{
      const wasPinch = !!pinch || activePointers.size > 1;
      endPointer(e);
      if (wasPinch) {{ draggedNode = null; isPanning = false; return; }}
      const rc = canvas.getBoundingClientRect(), sx = e.clientX - rc.left, sy = e.clientY - rc.top;
      if (!moved) {{
        const hh = hitHeader(sx, sy);
        if (hh) {{ openHouseDrawer(hh.laneId); draggedNode = null; isPanning = false; return; }}
        const h = hitAt(sx, sy);
        if (h) openBioDrawer(h.id);
      }}
      draggedNode = null; isPanning = false;
      canvas.style.cursor = hoveredId ? 'pointer' : 'grab';
    }});
    canvas.addEventListener('wheel', e => {{
      e.preventDefault(); camTarget = null;
      const rc = canvas.getBoundingClientRect(), sx = e.clientX - rc.left, sy = e.clientY - rc.top;
      const b = s2w(sx, sy);
      cam.k = Math.min(2.5, Math.max(0.12, cam.k * (e.deltaY < 0 ? 1.14 : 0.88)));
      cam.x = sx - b.x * cam.k; cam.y = sy - b.y * cam.k;
    }}, {{ passive: false }});

    // =========================================================================
    // GAVETA LATERAL (BIOGRAFIA INDIVIDUAL OU HERÁLDICA/MITO DA CASA)
    // =========================================================================
    const drawer = document.getElementById('bioDrawer');
    const drawerTitle = document.getElementById('drawerTitle');
    const body = document.getElementById('drawerBody');

    function openHouseDrawer(laneId) {{
      const l = laneById[laneId]; if (!l) return;
      drawerTitle.textContent = 'Heráldica & Mito Fundacional da Casa';
      drawer.classList.remove('closed');
      const flags = l.flags.map(c => `<span class="flag-pill">${{flagSVG(c, 16, 11)}} ${{esc(DATA.countries[c].short)}}</span>`).join('');
      body.innerHTML = `
        <div style="display:flex;gap:12px;align-items:center;padding-bottom:10px;border-bottom:1px solid var(--border);">
          ${{coatSVG(l.id, 72)}}
          <div>
            <div style="font-size:16px;font-weight:700;">${{esc(l.label)}}</div>
            <div class="xs muted" style="margin-top:2px;">${{esc(l.subtitle)}}</div>
            <div class="row" style="margin-top:6px;">${{flags}}</div>
          </div>
        </div>
        <div class="subcard">
          <div class="xs muted" style="font-weight:700;text-transform:uppercase;margin-bottom:3px;">Brasonamento</div>
          <div>${{esc(l.blazon)}}</div>
          <div class="xs muted" style="margin-top:4px;font-style:italic;">${{esc(l.heraldry_status)}}</div>
        </div>
        ${{l.austria_note ? `<div class="subcard" style="border-left:3px solid #dc2626;"><strong>🇦🇹 Origem Austríaca &amp; Cimbri:</strong> ${{esc(l.austria_note)}}</div>` : ''}}
        <div class="subcard">
          <div class="xs muted" style="font-weight:700;text-transform:uppercase;margin-bottom:3px;">Mito Fundacional: ${{esc(l.myth_title)}}</div>
          <div>${{esc(l.myth_text)}}</div>
        </div>
        <div class="subcard"><strong>Rota Migratória:</strong> ${{esc(l.route)}}</div>
        <div class="subcard mono xs"><strong>Veredito GPS:</strong> ${{esc(l.gps_verdict)}}</div>
        <div class="row">
          <button data-isolate-lane="${{l.id}}" class="ctrl active">Isolar esta Casa no Grafo</button>
          <button data-goto-heraldry="1" class="ctrl">Ver todas as 7 Casas</button>
        </div>
      `;
    }}

    function openBioDrawer(id) {{
      const n = nodeById[id]; if (!n) return;
      selectedId = id;
      drawerTitle.textContent = 'Detalhes Biográficos & GPS';
      drawer.classList.remove('closed');
      const pt = DATA.portraits && DATA.portraits[id];
      const r = rels[id];
      const l = laneById[n.lane];
      const confs = DATA.conflicts.filter(c => c.pid === id);
      const hyps = DATA.hypotheses.filter(h => (h.pids || []).includes(id));
      const flags = (n.countries || []).map(c => `<span class="flag-pill">${{flagSVG(c, 15, 10)}} ${{esc(DATA.countries[c].short)}}</span>`).join('');
      const grp = (lbl, sym, ids) => ids.length ? `
        <div>
          <div class="xs muted" style="font-weight:600;margin-bottom:4px;">${{lbl}}</div>
          <div class="row">${{ids.map(x => nodeById[x] ? `<button data-fly="${{x}}" class="ctrl">${{sym}} ${{esc(nodeById[x].name)}}</button>` : '').join('')}}</div>
        </div>` : '';

      body.innerHTML = `
        <div class="row" style="align-items:flex-start;gap:12px;padding-bottom:10px;border-bottom:1px solid var(--border);">
          ${{pt ? `<img src="${{pt.data_uri}}" alt="${{esc(n.name)}}" style="width:74px;height:74px;border-radius:50%;object-fit:cover;border:2px solid #d97706;flex-shrink:0;" />` : (l ? coatSVG(l.id, 46) : '')}}
          <div style="min-width:0;flex:1;">
            <div class="xs mono muted">${{n.id}} · Geração ${{n.gen}}${{n.fs ? ' · FS ' + esc(n.fs) : ''}}</div>
            <div style="font-size:16px;font-weight:700;margin-top:2px;">${{esc(n.name)}}</div>
            <div class="row" style="margin-top:5px;">
              <span class="badge badge-${{n.status}}">${{n.status}}</span>
              ${{flags}}
            </div>
          </div>
        </div>
        ${{pt ? `<div class="subcard muted"><strong>Retrato:</strong> ${{esc(pt.caption)}}</div>` : ''}}
        ${{l ? `<div class="subcard" style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
          <div><strong>${{esc(l.label)}}</strong><div class="xs muted">${{esc(n.place || l.subtitle)}}</div></div>
          <button data-house-drawer="${{l.id}}" class="ctrl">Heráldica &amp; Mito</button>
        </div>` : ''}}
        ${{grp('Pais (↑ vertical)', '↑', r.parents)}}
        ${{grp('Irmãos (↔ lateral)', '↔', r.siblings)}}
        ${{grp('Cônjuge (♥ lateral)', '♥', r.spouses)}}
        ${{grp('Filhos (↓ vertical)', '↓', r.children)}}
        <div class="xs muted" style="font-weight:700;text-transform:uppercase;margin-top:4px;">Biografia &amp; Eventos (${{n.events.length}})</div>
        ${{n.events.length ? n.events.map(ev => `
          <div class="subcard">
            <div style="display:flex;justify-content:space-between;gap:6px;font-weight:600;">
              <span>${{esc(EV_LABELS[ev.t] || ev.t)}}${{ev.d ? ' · ' + esc(ev.d) : ''}}</span>
              <span class="badge badge-${{ev.s}}">${{ev.s}}</span>
            </div>
            ${{ev.p ? `<div class="muted" style="margin-top:2px;">${{esc(ev.p)}}</div>` : ''}}
            ${{ev.desc ? `<div style="margin-top:3px;">${{esc(ev.desc)}}</div>` : ''}}
            ${{ev.sids.length ? `<div class="mono muted" style="margin-top:3px;">Fontes: ${{ev.sids.join(', ')}}</div>` : ''}}
          </div>`).join('') : '<div class="subcard muted">Sem eventos adicionais além da filiação estrutural.</div>'}}
        ${{n.notes.length ? `<div class="xs muted" style="font-weight:700;text-transform:uppercase;">Notas GPS</div>` + n.notes.map(nt => `<div class="subcard">${{esc(nt.txt)}}</div>`).join('') : ''}}
        ${{confs.length ? `<div class="xs muted" style="font-weight:700;text-transform:uppercase;">Conflitos</div>` + confs.map(c => `<div class="subcard"><strong>${{c.id}} [${{c.status}}]:</strong> ${{esc(c.res)}}</div>`).join('') : ''}}
        ${{hyps.length ? `<div class="xs muted" style="font-weight:700;text-transform:uppercase;">Hipóteses</div>` + hyps.map(h => `<div class="subcard"><strong>${{h.id}} [${{h.status}}]:</strong> ${{esc(h.basis)}}</div>`).join('') : ''}}
        ${{n.sids.length ? `<div class="xs muted" style="font-weight:700;text-transform:uppercase;">Fontes (${{n.sids.length}})</div>` + n.sids.map(sid => srcById[sid] ? `<div class="subcard"><strong class="mono">${{sid}}</strong> — ${{esc(srcById[sid].title)}}</div>` : '').join('') : ''}}
      `;
    }}

    document.getElementById('closeDrawerBtn').addEventListener('click', () => drawer.classList.add('closed'));
    body.addEventListener('click', e => {{
      const fly = e.target.closest('[data-fly]'); if (fly) {{ flyTo(fly.getAttribute('data-fly')); return; }}
      const hd = e.target.closest('[data-house-drawer]'); if (hd) {{ openHouseDrawer(hd.getAttribute('data-house-drawer')); return; }}
      const iso = e.target.closest('[data-isolate-lane]');
      if (iso) {{
        activeLane = iso.getAttribute('data-isolate-lane');
        minGenCutoff = -22;
        document.getElementById('depthSelect').value = '-22';
        renderLaneButtons();
        switchView('graph');
        buildCleanLayout();
        drawer.classList.add('closed');
        return;
      }}
      if (e.target.closest('[data-goto-heraldry]')) {{
        drawer.classList.add('closed');
        switchView('heraldry');
      }}
    }});

    document.getElementById('depthSelect').addEventListener('change', e => {{ minGenCutoff = Number(e.target.value); buildCleanLayout(); }});
    document.getElementById('floatBtn').addEventListener('click', e => {{
      floatingOn = !floatingOn;
      e.target.textContent = floatingOn ? 'Flutuação: ON' : 'Flutuação: OFF';
      e.target.classList.toggle('active', floatingOn);
    }});
    document.getElementById('resetBtn').addEventListener('click', () => {{ simNodes.forEach(n => {{ n.x = n.homeX; n.y = n.homeY; n.vx = 0; n.vy = 0; }}); fitView(true); }});
    document.getElementById('fitBtn').addEventListener('click', () => fitView(true));
    document.getElementById('photosBtn').addEventListener('click', () => {{ if (PHOTO_IDS.length) {{ flyTo(PHOTO_IDS[photoIdx % PHOTO_IDS.length]); photoIdx++; }} }});
    document.getElementById('zoomInBtn').addEventListener('click', () => {{ const b = s2w(W/2,H/2), nk = Math.min(2.5, cam.k*1.25); camTarget = {{ x:W/2-b.x*nk, y:H/2-b.y*nk, k:nk }}; }});
    document.getElementById('zoomOutBtn').addEventListener('click', () => {{ const b = s2w(W/2,H/2), nk = Math.max(0.12, cam.k*0.8); camTarget = {{ x:W/2-b.x*nk, y:H/2-b.y*nk, k:nk }}; }});
    document.getElementById('searchBox').addEventListener('change', e => {{
      const v = e.target.value.trim(); if (!v) return;
      const m = v.match(/^(I\\d{{3}})/i);
      if (m && nodeById[m[1].toUpperCase()]) {{ flyTo(m[1].toUpperCase()); return; }}
      const f = DATA.nodes.find(n => n.name.toLowerCase().includes(v.toLowerCase()));
      if (f) flyTo(f.id);
    }});
    document.getElementById('themeBtn').addEventListener('click', () => {{ document.documentElement.classList.toggle('dark'); THEME = getTheme(); }});
    window.addEventListener('resize', resize);

    renderGeoView();
    renderHeraldryView();
    resize();
    buildCleanLayout();
    requestAnimationFrame(draw);
  }})();
  </script>
</body>
</html>
"""


def render_artifact_html(payload: dict) -> str:
    """Versão do artefato Antigravity compatível com generative_ui (Tailwind allowlist, sem :root override, themechange)."""
    html = render_clean_graph_html(payload)
    # 1) Injeta Tailwind allowlist do Antigravity no <head>
    html = html.replace(
        "<style>",
        '<script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>\n  <style>',
        1,
    )
    # 2) Remove overrides de :root / html.dark para herdar 100% os tokens semânticos do host
    html = re.sub(r"\s*:root\s*\{[\s\S]*?\}\s*html\.dark\s*\{[\s\S]*?\}", "\n", html, count=1)
    # 3) Remove botão manual 'Tema' e link relativo do portal (o host controla Light/Dark via evento themechange)
    html = html.replace('<button id="themeBtn" class="ctrl">Tema</button>', "")
    html = html.replace('<a id="portalBackLink" href="index.html" class="ctrl" style="text-decoration:none;">← Portal</a>', "")
    # 4) Atualiza getTheme() para detectar dark/light via luminância de --background e reagir a themechange
    old_get_theme = """    function getTheme() {
      const cs = getComputedStyle(document.documentElement);
      const bg = cs.getPropertyValue('--background').trim() || '#f6f5f0';
      const isDark = document.documentElement.classList.contains('dark');"""
    new_get_theme = """    function isColorDark(col) {
      const d = document.createElement('div');
      d.style.color = col;
      document.body.appendChild(d);
      const rgb = getComputedStyle(d).color.match(/\\d+/g);
      d.remove();
      if (!rgb || rgb.length < 3) return false;
      const lum = (0.299 * +rgb[0] + 0.587 * +rgb[1] + 0.114 * +rgb[2]) / 255;
      return lum < 0.5;
    }
    function getTheme() {
      const cs = getComputedStyle(document.documentElement);
      const bg = cs.getPropertyValue('--background').trim() || '#f6f5f0';
      const isDark = document.documentElement.classList.contains('dark') || isColorDark(bg);"""
    assert old_get_theme in html, "old_get_theme marker not found"
    html = html.replace(old_get_theme, new_get_theme, 1)

    old_theme_btn = "document.getElementById('themeBtn').addEventListener('click', () => { document.documentElement.classList.toggle('dark'); THEME = getTheme(); });"
    new_theme_sync = """window.addEventListener('themechange', () => { THEME = getTheme(); });
    new MutationObserver(() => { THEME = getTheme(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['class', 'style', 'data-theme'] });"""
    assert old_theme_btn in html, "old_theme_btn marker not found"
    html = html.replace(old_theme_btn, new_theme_sync, 1)
    return html


def main() -> None:
    import sys

    db = json.loads(DB_PATH.read_text(encoding="utf-8"))
    portraits = load_portraits_b64()
    payload = build_graph_payload(db, portraits)
    html = render_clean_graph_html(payload)
    OUT_PATH.write_text(html, encoding="utf-8")
    print(
        f"Atlas & Grafo offline gerado em {OUT_PATH} ({len(html):,} bytes, "
        f"{len(payload['nodes'])} nós, {len(payload['families'])} famílias, "
        f"{len(payload['lanes'])} casas heráldicas, {len(portraits)} retratos)."
    )
    if "--artifact" in sys.argv:
        idx = sys.argv.index("--artifact")
        if idx + 1 < len(sys.argv):
            art_path = Path(sys.argv[idx + 1])
            art_html = render_artifact_html(payload)
            art_path.write_text(art_html, encoding="utf-8")
            print(f"Artefato interativo Antigravity gerado em {art_path} ({len(art_html):,} bytes).")


if __name__ == "__main__":
    main()
