#!/usr/bin/env python3
"""
Gera `assets/family_data.js` a partir de `00_master/database.json` e dos acervos primários
para o aplicativo editorial da Família Corradi & Bustamante (1364–2026).

Uso:
    python3 scripts/build_editorial_app.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from build_graph_visualization import COUNTRIES, LANES, infer_countries  # noqa: E402

DB_PATH = REPO_ROOT / "00_master" / "database.json"
OUT_DATA_JS = REPO_ROOT / "assets" / "family_data.js"


# -----------------------------------------------------------------------------
# Geocodificação canônica das cidades / regiões históricas do acervo (lat, lng)
# -----------------------------------------------------------------------------
CANONICAL_PLACES: list[tuple[list[str], dict]] = [
    (["itaúna", "itauna", "sant'ana de são joão acima", "cemitério central", "hospital de itaúna", "matriz de sant'ana"],
     {"id": "itauna", "name": "Itaúna", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -20.0753, "lng": -44.5764}),
    (["itaguara"],
     {"id": "itaguara", "name": "Itaguara", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -20.3917, "lng": -44.4894}),
    (["piracema"],
     {"id": "piracema", "name": "Piracema", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -20.5067, "lng": -44.4856}),
    (["pitangui", "onça de pitangui"],
     {"id": "pitangui", "name": "Pitangui", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -19.6833, "lng": -44.8903}),
    (["igaratinga"],
     {"id": "igaratinga", "name": "Igaratinga", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -19.9514, "lng": -44.7031}),
    (["pará de minas", "santo antônio do rio são joão acima"],
     {"id": "para_de_minas", "name": "Pará de Minas", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -19.8603, "lng": -44.6083}),
    (["martinho campos", "abadia (martinho"],
     {"id": "martinho_campos", "name": "Martinho Campos", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -19.3317, "lng": -45.2367}),
    (["carmópolis"],
     {"id": "carmopolis", "name": "Carmópolis de Minas", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -20.5403, "lng": -44.6353}),
    (["piedade dos gerais"],
     {"id": "piedade_gerais", "name": "Piedade dos Gerais", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -20.4714, "lng": -44.2286}),
    (["passa tempo"],
     {"id": "passa_tempo", "name": "Passa Tempo", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -20.6542, "lng": -44.4922}),
    (["itabirito", "itabira do campo"],
     {"id": "itabirito", "name": "Itabirito (Itabira do Campo)", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -20.2533, "lng": -43.8014}),
    (["congonhas"],
     {"id": "congonhas", "name": "Congonhas", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -20.5000, "lng": -43.8583}),
    (["ouro preto", "vila rica", "glaura"],
     {"id": "ouro_preto", "name": "Ouro Preto (Vila Rica)", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -20.3856, "lng": -43.5036}),
    (["antônio dias"],
     {"id": "antonio_dias", "name": "Antônio Dias", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -19.6531, "lng": -42.8706}),
    (["barbacena", "borda do campo", "ibitipoca", "curral velho", "piedade, barbacena"],
     {"id": "barbacena", "name": "Barbacena / Borda do Campo", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -21.2258, "lng": -43.7736}),
    (["barroso"],
     {"id": "barroso", "name": "Barroso", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -21.1869, "lng": -43.9758}),
    (["prados"],
     {"id": "prados", "name": "Prados", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -21.0575, "lng": -44.0803}),
    (["são joão del-rei", "rio das mortes"],
     {"id": "sjdr", "name": "São João del-Rei", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -21.1356, "lng": -44.2619}),
    (["tamanduá", "itapecerica", "bom jardim da mata do jacaré"],
     {"id": "tamandua", "name": "Vila de São Bento do Tamanduá", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -20.4728, "lng": -45.1258}),
    (["santana do jacaré"],
     {"id": "santana_jacare", "name": "Santana do Jacaré", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -20.9036, "lng": -45.1342}),
    (["pouso alto", "capivari"],
     {"id": "pouso_alto", "name": "Pouso Alto (Capivari)", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -22.1958, "lng": -44.9742}),
    (["itanhandu"],
     {"id": "itanhandu", "name": "Itanhandu", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -22.2953, "lng": -44.9353}),
    (["passa quatro"],
     {"id": "passa_quatro", "name": "Passa Quatro", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -22.3886, "lng": -44.9672}),
    (["conquista, minas"],
     {"id": "conquista", "name": "Conquista", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -19.9369, "lng": -47.5419}),
    (["carandaí"],
     {"id": "carandai", "name": "Carandaí", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -20.9531, "lng": -43.8064}),
    (["campos dos goytacazes", "guarus"],
     {"id": "campos", "name": "Campos dos Goytacazes", "region": "Rio de Janeiro, Brasil", "country": "BR", "lat": -21.7545, "lng": -41.3244}),
    (["niterói"],
     {"id": "niteroi", "name": "Niterói", "region": "Rio de Janeiro, Brasil", "country": "BR", "lat": -22.8833, "lng": -43.1036}),
    (["porto do rio de janeiro", "rio de janeiro"],
     {"id": "rio_de_janeiro", "name": "Rio de Janeiro", "region": "Rio de Janeiro, Brasil", "country": "BR", "lat": -22.9068, "lng": -43.1729}),
    (["são vicente", "santos"],
     {"id": "sao_vicente", "name": "São Vicente / Santos", "region": "São Paulo, Brasil", "country": "BR", "lat": -23.9631, "lng": -46.3919}),
    (["santana de parnaíba"],
     {"id": "parnaiba", "name": "Santana de Parnaíba", "region": "São Paulo, Brasil", "country": "BR", "lat": -23.4439, "lng": -46.9178}),
    (["jundiaí"],
     {"id": "jundiai", "name": "Jundiaí", "region": "São Paulo, Brasil", "country": "BR", "lat": -23.1864, "lng": -46.8842}),
    (["mogi das cruzes"],
     {"id": "mogi", "name": "Mogi das Cruzes", "region": "São Paulo, Brasil", "country": "BR", "lat": -23.5228, "lng": -46.1883}),
    (["santo andré"],
     {"id": "santo_andre", "name": "Santo André", "region": "São Paulo, Brasil", "country": "BR", "lat": -23.6639, "lng": -46.5383}),
    (["sorocaba"],
     {"id": "sorocaba", "name": "Sorocaba", "region": "São Paulo, Brasil", "country": "BR", "lat": -23.5015, "lng": -47.4526}),
    (["são sebastião", "ilhabela"],
     {"id": "sao_sebastiao", "name": "São Sebastião / Ilhabela", "region": "São Paulo, Brasil", "country": "BR", "lat": -23.7950, "lng": -45.4017}),
    (["taubaté"],
     {"id": "taubate", "name": "Taubaté", "region": "São Paulo, Brasil", "country": "BR", "lat": -23.0264, "lng": -45.5553}),
    (["pindamonhangaba"],
     {"id": "pinda", "name": "Pindamonhangaba", "region": "São Paulo, Brasil", "country": "BR", "lat": -22.9247, "lng": -45.4617}),
    (["guaratinguetá"],
     {"id": "guaratingueta", "name": "Guaratinguetá", "region": "São Paulo, Brasil", "country": "BR", "lat": -22.8164, "lng": -45.1925}),
    (["vila de são paulo", "são paulo"],
     {"id": "sao_paulo", "name": "São Paulo", "region": "São Paulo, Brasil", "country": "BR", "lat": -23.5505, "lng": -46.6333}),
    (["paraná"],
     {"id": "parana", "name": "Paraná", "region": "Brasil", "country": "BR", "lat": -25.4284, "lng": -49.2733}),
    (["santa catarina"],
     {"id": "santa_catarina", "name": "Santa Catarina", "region": "Brasil", "country": "BR", "lat": -27.5954, "lng": -48.5480}),
    (["surubim", "maranhão", "piauí"],
     {"id": "piaui", "name": "Surubim (Piauí / Maranhão)", "region": "Nordeste, Brasil", "country": "BR", "lat": -5.0892, "lng": -42.8019}),
    (["sertão", "minas gerais"],
     {"id": "minas_gerais", "name": "Minas Gerais (Interior)", "region": "Minas Gerais, Brasil", "country": "BR", "lat": -19.9167, "lng": -43.9345}),
    # Europa — Império Austríaco / Itália
    (["roverè", "rovere", "verona", "veneto", "itália", "italia"],
     {"id": "rovere_veronese", "name": "Roverè Veronese", "region": "XIII Comuni Cimbri · Imp. Austríaco / Vêneto", "country": "AT_IT", "lat": 45.5936, "lng": 11.0694}),
    # Europa — Bélgica / Flandres
    (["antuérpia", "flandres", "bélgica"],
     {"id": "antuerpia", "name": "Antuérpia", "region": "Flandres, Bélgica", "country": "BE", "lat": 51.2194, "lng": 4.4025}),
    # Europa — Espanha / Astúrias
    (["cangas del narcea", "corias", "tineo"],
     {"id": "cangas_narcea", "name": "Cangas del Narcea", "region": "Astúrias, Espanha", "country": "ES", "lat": 43.1764, "lng": -6.5494}),
    (["navia", "andés"],
     {"id": "navia", "name": "Navia & Andés", "region": "Astúrias, Espanha", "country": "ES", "lat": 43.5392, "lng": -6.7236}),
    (["astúrias", "espanha"],
     {"id": "asturias", "name": "Astúrias", "region": "Espanha", "country": "ES", "lat": 43.3614, "lng": -5.8593}),
    # Europa — Portugal
    (["frazão", "paços de ferreira"],
     {"id": "frazao", "name": "Frazão (Paços de Ferreira)", "region": "Distrito do Porto, Portugal", "country": "PT", "lat": 41.2603, "lng": -8.4044}),
    (["baião", "ovil", "santa leocádia"],
     {"id": "baiao", "name": "São João de Ovil (Baião)", "region": "Distrito do Porto, Portugal", "country": "PT", "lat": 41.1608, "lng": -8.0347}),
    (["marco de canaveses", "santo isidoro"],
     {"id": "marco_canaveses", "name": "Marco de Canaveses", "region": "Distrito do Porto, Portugal", "country": "PT", "lat": 41.1844, "lng": -8.1497}),
    (["vairão", "vila do conde"],
     {"id": "vila_do_conde", "name": "Vairão (Vila do Conde)", "region": "Distrito do Porto, Portugal", "country": "PT", "lat": 41.3311, "lng": -8.6725}),
    (["campanhã", "foz do douro", "lordelo do douro", "porto"],
     {"id": "porto", "name": "Porto", "region": "Entre Douro e Minho, Portugal", "country": "PT", "lat": 41.1579, "lng": -8.6291}),
    (["guimarães", "barco"],
     {"id": "guimaraes", "name": "Guimarães", "region": "Braga, Portugal", "country": "PT", "lat": 41.4425, "lng": -8.2918}),
    (["celorico de basto", "basto"],
     {"id": "basto", "name": "Celorico de Basto", "region": "Braga, Portugal", "country": "PT", "lat": 41.3878, "lng": -8.0022}),
    (["vieira do minho", "rossas", "celeiró", "mosteiro, vieira"],
     {"id": "vieira_minho", "name": "Vieira do Minho (Rossas)", "region": "Braga, Portugal", "country": "PT", "lat": 41.6339, "lng": -8.1419}),
    (["barcelos", "courel", "faria, barcelos"],
     {"id": "barcelos", "name": "Barcelos (Faria & Courel)", "region": "Braga, Portugal", "country": "PT", "lat": 41.5317, "lng": -8.6151}),
    (["terras de bouro", "chorense"],
     {"id": "terras_bouro", "name": "Terras de Bouro", "region": "Braga, Portugal", "country": "PT", "lat": 41.7192, "lng": -8.3086}),
    (["braga", "navarra, braga", "campo, braga", "santa maria, braga"],
     {"id": "braga", "name": "Braga", "region": "Minho, Portugal", "country": "PT", "lat": 41.5454, "lng": -8.4265}),
    (["viana do castelo"],
     {"id": "viana_castelo", "name": "Viana do Castelo", "region": "Minho, Portugal", "country": "PT", "lat": 41.6918, "lng": -8.8344}),
    (["mogadouro"],
     {"id": "mogadouro", "name": "Mogadouro", "region": "Bragança, Portugal", "country": "PT", "lat": 41.3408, "lng": -6.7128}),
    (["vimioso"],
     {"id": "vimioso", "name": "Vimioso", "region": "Bragança, Portugal", "country": "PT", "lat": 41.5844, "lng": -6.5269}),
    (["são joão da madeira", "aveiro"],
     {"id": "sjm", "name": "São João da Madeira", "region": "Aveiro, Portugal", "country": "PT", "lat": 40.9006, "lng": -8.4906}),
    (["ourém"],
     {"id": "ourem", "name": "Vila de Ourém", "region": "Santarém, Portugal", "country": "PT", "lat": 39.6589, "lng": -8.5778}),
    (["abrantes"],
     {"id": "abrantes", "name": "Abrantes", "region": "Santarém, Portugal", "country": "PT", "lat": 39.4667, "lng": -8.2000}),
    (["olivença"],
     {"id": "olivenca", "name": "Olivença", "region": "Alentejo Histórico", "country": "PT", "lat": 38.6858, "lng": -7.1003}),
    (["funchal", "ilha da madeira"],
     {"id": "madeira", "name": "Funchal (Ilha da Madeira)", "region": "Madeira, Portugal", "country": "PT", "lat": 32.6669, "lng": -16.9241}),
    (["lisboa", "carnide", "portugal"],
     {"id": "lisboa", "name": "Lisboa", "region": "Portugal", "country": "PT", "lat": 38.7223, "lng": -9.1393}),
]


def match_canonical_place(place_str: str) -> dict | None:
    if not place_str:
        return None
    low = place_str.lower()
    for keys, canon in CANONICAL_PLACES:
        if any(k in low for k in keys):
            return canon
    return None


def extract_year(date_str: str | None) -> int | None:
    if not date_str:
        return None
    m = re.search(r"(\d{4})", str(date_str))
    return int(m.group(1)) if m else None


def build_artifacts() -> list[dict]:
    """Catálogo verificado dos artefatos visuais primários e páginas arquivísticas do repositório."""
    return [
        {
            "id": "ART01",
            "title": "Manifesto de Bordo — Vapor Tibet",
            "subtitle": "Gênova → Porto do Rio de Janeiro · Linhas 42–46",
            "date": "02/05/1888",
            "year": 1888,
            "category": "Imigração",
            "place_id": "rio_de_janeiro",
            "source_id": "S036",
            "image": "01_fontes_brutas/imigracao_e_arquivos/acervo_familiar_imigracao_corradi/manifesto_bordo_marcellino_corradi_1888.png",
            "person_ids": ["I011", "I012", "I007"],
            "summary": (
                "Folha original do manifesto do Vapor francês Tibet, chegado ao Porto do Rio de Janeiro em "
                "2 de maio de 1888 — onze dias antes da Lei Áurea. Registra Marcellino Corradi (31 anos, "
                "contadino), sua esposa 'Benardina' (grafia fonética de Maria Vereconda Corlaiti, 28) e os "
                "três filhos nascidos antes de Antônio Marcelino: Teresa (5), Virgílio (3½) e Orázio (1)."
            ),
            "evidence_links": [
                {"label": "Verificação exata das 5 idades em 02/05/1888", "type": "note", "detail": "Marcellino (*21/02/1857) = 31a 2m; Vereconda (*16/01/1860) = 28a 3m; Teresa (*20/07/1882) = 5a 9m; Virgílio (*18/05/1884) = 3a 11m (3½); Horácio (*14/02/1887) = 1a 2m. Conferência 100% exata."},
                {"label": "Conflito C012: 1881–1882 (S004) vs. 02/05/1888", "type": "conflict", "detail": "O livro S004 (2023) relata vinda em 1881–1882; o manifesto contemporâneo de 1888 tem peso probatório primário superior (ou indica travessia definitiva em 1888)."},
                {"label": "Corroboração cruzada: Família Cumerlato (linhas 53–59)", "type": "note", "detail": "As linhas 53–59 da mesma folha listam Antonio Cumerlato (48), esposa Teresa (44) e 5 filhos — confirmando a data e o Vapor Tibet (Gênova → Rio, 02/05/1888)."},
            ],
            "parsed_text": (
                "TRANSCRIÇÃO PALEOGRÁFICA LITERAL — VAPOR TIBET (02/05/1888)\n"
                "Cabeçalho: Nº d'Ordre | NOMS ET PRÉNOMS | AGE | PROFESSION | PATRIE | DEST[INATION]\n\n"
                "42 | Corradi Marcellino        | 31  | C (Casado) | Contadino | Italie | Rio\n"
                "43 | Moglie Benardina          | 28  | C          | \"         | \"      | \"\n"
                "44 | Figli Teresa              | 5   | —          | \"         | \"      | \"\n"
                "45 | \"     Virgilio            | 3½  | —          | \"         | \"      | \"\n"
                "46 | \"     Orazio              | 1   | —          | \"         | \"      | \"\n\n"
                "Nota GPS: Os filhos seguintes — Hermínio (*03/01/1890) e Antônio Marcelino Corradi (I007, *06/05/1892) — "
                "nasceram no Brasil após este desembarque."
            ),
            "original_text": (
                "Nº 42 Corradi Marcellino, 31, C, Contadino, Italie, Rio\n"
                "Nº 43 Moglie Benardina, 28, C, \", \", \"\n"
                "Nº 44 Figli Teresa, 5, \", \", \"\n"
                "Nº 45 \" Virgilio, 3 1/2, \", \", \"\n"
                "Nº 46 \" Orazio, 1, \", \", \""
            ),
            "regions": [
                {"id": "h0", "kind": "line", "line": "Cab.", "x": 4, "y": 16, "w": 92, "h": 7, "text": "Nº d'Ordre | NOMS ET PRÉNOMS | AGE | PROFESSION | PATRIE | DEST.", "status": "Cabeçalho impresso (francês)", "note": "Formulário de bordo de navio sob bandeira francesa (Vapor Tibet)."},
                {"id": "41", "kind": "line", "line": "41", "x": 4, "y": 25.2, "w": 92, "h": 3.1, "text": "Cumerlato Figli Giacomo · 1 ano · Contadino · Italie · Rio", "status": "Conferido no original", "note": "Linha imediatamente acima dos Corradi; família vizinha de viagem."},
                {"id": "42", "kind": "line", "line": "42", "x": 4, "y": 28.4, "w": 92, "h": 3.1, "text": "Corradi Marcellino · 31 anos · Casado (C) · Contadino · Italie · Rio", "status": "Conferido no original", "person_id": "I011", "note": "Nascido em 21/02/1857 em Roverè Veronese — exatamente 31 anos e 2 meses em 02/05/1888."},
                {"id": "43", "kind": "line", "line": "43", "x": 4, "y": 31.6, "w": 92, "h": 3.1, "text": "Moglie Benardina · 28 anos · Casada (C) [Maria Vereconda Corlaiti]", "status": "Grafia fonética confirmada", "person_id": "I012", "note": "'Benardina' é adaptação fonética do escrivão para Vereconda (*16/01/1860 — 28 anos e 3 meses em 02/05/1888)."},
                {"id": "44", "kind": "line", "line": "44", "x": 4, "y": 34.7, "w": 92, "h": 3.1, "text": "Figli Teresa · 5 anos [Thereza Corradi di Iório, *20/07/1882]", "status": "Conferido no original", "note": "5 anos e 9 meses na data do desembarque no Rio de Janeiro."},
                {"id": "45", "kind": "line", "line": "45", "x": 4, "y": 37.8, "w": 92, "h": 3.1, "text": "\" Virgilio · 3½ anos [Virgílio Corradi, *18/05/1884]", "status": "Conferido no original", "note": "3 anos e 11 meses — faltavam apenas 16 dias para completar 4 anos!"},
                {"id": "46", "kind": "line", "line": "46", "x": 4, "y": 40.9, "w": 92, "h": 3.1, "text": "\" Orazio · 1 ano [Horácio Corradi, *14/02/1887]", "status": "Conferido no original", "note": "1 ano e 2 meses em 02/05/1888. Antônio Marcelino (I007) ainda não havia nascido (*1892)."},
                {"id": "53", "kind": "line", "line": "53–59", "x": 4, "y": 61.8, "w": 92, "h": 19.2, "text": "Cumerlato Antonio (48), Moglie Teresa (44), Giovanni (11), Giuseppe (9), Luigi (7), Ettore (4), Giovanna (2)", "status": "Prova cruzada (Vapor Tibet)", "note": "Família indexada no registro oficial do Vapor Tibet (Gênova → Rio de Janeiro, 02/05/1888), comprovando o navio e a data exata desta folha."},
            ],
        },
        {
            "id": "ART02",
            "title": "Dr. Antônio Bustamante & Orlando Gomide",
            "subtitle": "Fotografia tirada em Itaúna · Reproduzida no ITA VOX (1986)",
            "date": "10/11/1933",
            "year": 1933,
            "category": "Imprensa & Retrato",
            "place_id": "itauna",
            "source_id": "S033",
            "image": "01_fontes_brutas/jornais_e_diarios/acervo_familiar_dr_antonio_bustamante/Bisavô_Antonio_Bustamante-1-1.jpeg",
            "person_ids": ["I181", "I182", "I005"],
            "summary": (
                "Página 06 do jornal ITA VOX (07 a 14/10/1986) relembrando os 43 anos de morte do médico "
                "Dr. Antônio Bustamante da Costa (I181), com sua fotografia de 10/11/1933 ao lado do grande "
                "amigo Orlando Gomide — que muito contribuiu em sua vinda para Itaúna — e anotação manuscrita "
                "à margem: 'FALECIDO 10/10/1943'."
            ),
            "evidence_links": [
                {"label": "Anotação manuscrita: Falecido 10/10/1943", "type": "note", "detail": "Confirma integralmente o registro de sepultamento do Cemitério Central de Itaúna (Lote 01/50/03)."},
                {"label": "Inauguração da Escola de Enfermagem (08/10/1943)", "type": "note", "detail": "Criada no Hospital de Itaúna durante a 2ª Guerra Mundial sob a Cruz Vermelha Brasileira."},
            ],
            "parsed_text": (
                "ITA VOX — Itaúna, 07 a 14 de Outubro de 1986, Página 06\n\n"
                "Legenda da fotografia (10/11/1933):\n"
                "\"ACIMA, À ESQUERDA, DR. BUSTAMANTE. AO SEU LADO, ORLANDO GOMIDE, UM DE SEUS GRANDES AMIGOS, "
                "QUE MUITO CONTRIBUIU EM SUA VINDA PARA ITAÚNA — FOTO TIRADA EM 10/11/1933.\"\n\n"
                "Chamada editorial:\n"
                "\"Dia 10 completam-se 43 anos de morte do médico Bustamante da Costa, antigo clínico e contemporâneo "
                "dos itaunenses Antônio Augusto Lima Coutinho e Dorinato Lima, no Corpo Médico do Hospital local. "
                "Reverenciando a memória do ilustre clínico, ITA VOX reproduz, quatro décadas e meia depois, o discurso "
                "proferido pelo Dr. Coutinho, na ocasião do sepultamento de Bustamante da Costa.\""
            ),
            "original_text": "Recorte original de jornal impresso (ITA VOX, 07–14/10/1986, p. 06), com anotação manuscrita à tinta azul: 'FALECIDO 10/10/1943'.",
            "regions": [
                {"id": "f1", "kind": "face", "line": "Rosto 1", "x": 19.5, "y": 9, "w": 22, "h": 21, "text": "Dr. Antônio Bustamante da Costa (c.1910–1943)", "status": "Identificado na legenda", "person_id": "I181", "note": "Bisavô materno. Médico em Itaúna, poeta e presidente do Esporte Clube de Itaúna."},
                {"id": "f2", "kind": "face", "line": "Rosto 2", "x": 61.5, "y": 8, "w": 22, "h": 21, "text": "Orlando Gomide", "status": "Identificado na legenda", "note": "Grande amigo que contribuiu decisivamente na vinda do Dr. Bustamante para Itaúna."},
                {"id": "cap", "kind": "line", "line": "Legenda", "x": 9, "y": 45.8, "w": 57, "h": 8.2, "text": "ACIMA, À ESQUERDA, DR. BUSTAMANTE. AO SEU LADO, ORLANDO GOMIDE... FOTO TIRADA EM 10/11/1933.", "status": "Conferido no original", "note": "Data exata da fotografia preservada no recorte."},
                {"id": "marg", "kind": "line", "line": "Manuscrito", "x": 75, "y": 74.5, "w": 18, "h": 7, "text": "FALECIDO 10/10/1943", "status": "Anotação manuscrita da família", "person_id": "I181", "note": "Anotação à tinta azul à margem do recorte, conferindo com o Cemitério Central de Itaúna."},
            ],
        },
        {
            "id": "ART03",
            "title": "O Discurso Fúnebre: 'O Milionário do Bem'",
            "subtitle": "Oração do Dr. Antônio Augusto Lima Coutinho (colunas 1–2)",
            "date": "10/10/1943",
            "year": 1943,
            "category": "Imprensa",
            "place_id": "itauna",
            "source_id": "S033",
            "image": "01_fontes_brutas/jornais_e_diarios/acervo_familiar_dr_antonio_bustamante/Bisavô_Antonio_Bustamante-1.jpeg",
            "person_ids": ["I181", "I182"],
            "summary": (
                "Primeira metade do discurso proferido à beira do túmulo pelo Dr. Antônio Augusto Lima Coutinho "
                "em 10/10/1943. Retrata a inteligência luminosa, a oratória vibrante e a força moral de Dr. Bustamante "
                "diante das sequelas físicas da poliomielite, além da fundação da Cruz Vermelha em Itaúna."
            ),
            "evidence_links": [
                {"label": "Corpo Médico do Hospital de Itaúna (1933–1943)", "type": "note", "detail": "Contemporâneo dos Drs. Antônio Augusto Lima Coutinho e Dorinato Lima."},
            ],
            "parsed_text": (
                "Síntese do Discurso do Dr. Antônio Augusto Lima Coutinho (10/10/1943 — parte 1):\n\n"
                "Destaca a inteligência portentosa e a superação inicial de incompreensões até se tornar figura "
                "central do Corpo Médico de Itaúna: \"avultando do teu físico pouco desenvolvido a portentosa "
                "estruturação de uma inteligência vibrante e multiforme\".\n\n"
                "Narra a criação do núcleo da Cruz Vermelha Brasileira em Itaúna em outubro de 1943, sob o patrocínio "
                "de Lincoln Nogueira Machado, preparando voluntárias socorristas durante a 2ª Guerra Mundial."
            ),
            "original_text": "Colunas 1 e 2 da reprodução do discurso no jornal ITA VOX (07–14/10/1986, p. 06).",
        },
        {
            "id": "ART04",
            "title": "O Último Gesto na Escola de Enfermagem",
            "subtitle": "Discurso do Dr. Lima Coutinho (colunas 3–4 e encerramento)",
            "date": "09/10/1943",
            "year": 1943,
            "category": "Imprensa",
            "place_id": "itauna",
            "source_id": "S033",
            "image": "01_fontes_brutas/jornais_e_diarios/acervo_familiar_dr_antonio_bustamante/Bisavô_Antonio_Bustamante-1-3.jpeg",
            "person_ids": ["I181", "I182"],
            "summary": (
                "Na manhã de 09/10/1943 — véspera de sua morte —, ao ouvir boatos preconceituosos contra a recém-criada "
                "escola de enfermeiras voluntárias, Dr. Bustamante inscreveu a própria esposa Raimunda ('Nenzú') como "
                "aluna para dar o exemplo. A instituição foi batizada em sua memória."
            ),
            "evidence_links": [
                {"label": "Escola de Enfermagem Dr. Bustamante da Costa", "type": "note", "detail": "Nome anunciado publicamente durante o sepultamento em 10/10/1943."},
                {"label": "A frase final: 'O Milionário do Bem'", "type": "note", "detail": "\"Um milionário, não o milionário de pecúnia, mas o milionário do Bem.\""},
            ],
            "parsed_text": (
                "Síntese do Discurso do Dr. Antônio Augusto Lima Coutinho (10/10/1943 — encerramento):\n\n"
                "Na manhã de 09/10/1943, coube ao Dr. Bustamante iniciar as preleções sobre anatomia rudimentar. "
                "Diante de comentários maliciosos de que escolas de enfermagem seriam 'escolas de imoralidade', "
                "chegou cedo ao Hospital e anunciou ter inscrito a própria esposa (Raimunda 'Nenzú') como aluna.\n\n"
                "Encerramento: a instituição passou a chamar-se 'Escola de Enfermagem Dr. Bustamante da Costa', "
                "eternizando-o como 'um milionário, não o milionário de pecúnia, mas o milionário do Bem'."
            ),
            "original_text": "Colunas 3 e 4 do discurso fúnebre reproduzido no ITA VOX (07–14/10/1986, p. 06).",
        },
        {
            "id": "ART05",
            "title": "Crônica 'DR BUSTAMANTE' — Parte 1: Nenzú e os Nogueira",
            "subtitle": "Por Rubem de Lima Coutinho · ITA VOX (02 a 09/06/1987)",
            "date": "02/06/1987",
            "year": 1987,
            "category": "Crônica Familiar",
            "place_id": "itauna",
            "source_id": "S033",
            "image": "01_fontes_brutas/jornais_e_diarios/acervo_familiar_dr_antonio_bustamante/Bisavô_Antonio_Bustamante-4.jpeg",
            "person_ids": ["I181", "I182", "I246", "I247"],
            "summary": (
                "Crônica memorialística de Rubem de Lima Coutinho que resolve definitivamente o Conflito C010 "
                "e destrava duas gerações: identifica 'Nenzú' (Raimunda Mendes Nogueira) como filha única do 'velho pai, "
                "João Nogueira' (Praça João Nogueira) e irmã de Zé Nogueira (Grupo J. Mendes) e Dr. Walter Mendes Nogueira."
            ),
            "evidence_links": [
                {"label": "Resolução do Conflito C010 (Identidade de Nenzú)", "type": "conflict", "detail": "Confirma que Raimunda 'Nenzú' Mendes Nogueira (I182) era filha de João Nogueira de Faria (I246) e Maria da Conceição Mendes (I247)."},
                {"label": "Os irmãos Nogueira em Itaúna", "type": "note", "detail": "José Mendes Nogueira ('Zé Nogueira', 1924–2017, fundador do Grupo J. Mendes) e Dr. Walter Mendes Nogueira ('Valtinho', 1926–1989)."},
            ],
            "parsed_text": (
                "ITA VOX — Itaúna, 02 a 09 de Junho de 1987, Página 06\n"
                "\"DR BUSTAMANTE\" — por Rubem de Lima Coutinho (Parte 1)\n\n"
                "Trecho literal:\n"
                "\"Foram eles, os irmãos Nogueira, que me levaram, logo naquela noite de chegada do internato, "
                "ao novo lar da Nenzú, irmã única. E que, por isso, reinara sozinha, que nem princezinha, "
                "na casa do velho pai, João Nogueira. Mas, agora, havia-se casado. (...) Aquele petulante, "
                "chamava-se Dr. Antônio Bustamante.\""
            ),
            "original_text": "Página 1 da crônica 'DR BUSTAMANTE' (ITA VOX, 02 a 09/06/1987, p. 06).",
        },
        {
            "id": "ART06",
            "title": "Crônica 'DR BUSTAMANTE' — Parte 2: Esporte & Saúde",
            "subtitle": "Por Rubem de Lima Coutinho · ITA VOX (1987)",
            "date": "02/06/1987",
            "year": 1987,
            "category": "Crônica Familiar",
            "place_id": "itauna",
            "source_id": "S033",
            "image": "01_fontes_brutas/jornais_e_diarios/acervo_familiar_dr_antonio_bustamante/Bisavô_Antonio_Bustamante-5.jpeg",
            "person_ids": ["I181", "I182"],
            "summary": (
                "Retrato íntimo do temperamento caloroso e dos conselhos médicos à frente de seu tempo: "
                "recomendava abandonar cigarro e álcool, fazer exercícios respiratórios pela manhã e comer frutas. "
                "Sobre as sequelas da pólio: 'Que me importam os meus pés se posso correr e marcar meus gols com os seus?'"
            ),
            "evidence_links": [
                {"label": "Presidência do Esporte Clube de Itaúna", "type": "note", "detail": "Liderou a rivalidade histórica com o Varzeano e trouxe o América Football Club (RJ) a Itaúna."},
            ],
            "parsed_text": (
                "\"DR BUSTAMANTE\" — por Rubem de Lima Coutinho (Parte 2)\n\n"
                "• Descreve seus olhos grandes e escuros ('da pretura do carvão, conseguiam gerar quentura de brasa').\n"
                "• Conselheiro de saúde à frente do seu tempo: 'Tomate é uma maravilha. Banana é melhor do que carne.'\n"
                "• Sobre sua limitação física: \"Que me importam os meus pés se posso correr e marcar meus gols com os seus? "
                "E se ainda tenho os do Luizinho, do Lucas e do Tinô, de reserva?\""
            ),
            "original_text": "Página 2 da crônica 'DR BUSTAMANTE' (ITA VOX, 02 a 09/06/1987, p. 06).",
        },
        {
            "id": "ART07",
            "title": "Crônica 'DR BUSTAMANTE' — Parte 3: América-RJ & Bambuí",
            "subtitle": "Encerramento da crônica · ITA VOX (02 a 09/06/1987)",
            "date": "02/06/1987",
            "year": 1987,
            "category": "Crônica Familiar",
            "place_id": "itauna",
            "source_id": "S033",
            "image": "01_fontes_brutas/jornais_e_diarios/acervo_familiar_dr_antonio_bustamante/Bisavô_Antonio_Bustamante-6.jpeg",
            "person_ids": ["I181"],
            "summary": (
                "Narra a histórica visita do elenco profissional do América-RJ a Itaúna (reportada em cores na revista "
                "'O Sport Ilustrado') e o episódio comovente em Bambuí, quando ouviu um senhor cantar árias italianas "
                "na praça: 'Aquele nosso amigo bambuiense cumpre a sua missão: de passarinho... simplesmente cantar.'"
            ),
            "evidence_links": [
                {"label": "Revista 'O Sport Ilustrado' & Club Itaunense", "type": "note", "detail": "O amistoso contra o América-RJ (goleiro Acosta, Juvenal, Índio) teve baile no Club Itaunense."},
                {"label": "Episódio de Bambuí (MG)", "type": "note", "detail": "Árias 'O Sole Mio', 'Torna a Surriento', 'Santa Lucia' e 'Core 'ngrato' cantadas de ouvido na praça."},
            ],
            "parsed_text": (
                "\"DR BUSTAMANTE\" — por Rubem de Lima Coutinho (Parte 3 — encerramento)\n\n"
                "Relata o grande amistoso promovido em Itaúna contra o América Football Club (RJ), com recepção de banda "
                "e baile no Club Itaunense.\n\n"
                "Em excursão a Bambuí (MG), ao ouvir um senhor negro idoso cantar árias italianas de ouvido na praça:\n"
                "\"Não existe talento desperdiçado, meu caro. Aquele nosso amigo bambuiense, cumpre a sua missão: "
                "de passarinho... Deve ser uma cousa maravilhosa... simplesmente cantar. Assim como ele.\""
            ),
            "original_text": "Página 3 e rodapé 'ITAÚNA, 02 A 09/JUNHO/87 - PÁGINA 06 - ITA VOX'.",
        },
        {
            "id": "ART08",
            "title": "Major Antônio Luiz de Oliveira Vilela (1919)",
            "subtitle": "Acervo Museu Casa Guimarães Rosa · SECULT-MG (MCGR009_0431)",
            "date": "Outubro/1919",
            "year": 1919,
            "category": "Retrato Histórico",
            "place_id": "itaguara",
            "source_id": "S022",
            "image": "01_fontes_brutas/certidoes_e_registros/retratos_historicos/I192_major_antonio_luiz_oliveira_vilela_1919.jpg",
            "person_ids": ["I192", "I190", "I006"],
            "summary": (
                "Retrato oficial de outubro de 1919 do Major Antônio Luiz de Oliveira Vilela (1863–1936), "
                "chefe político de Itaguara (MG) e tetravô materno. Foi a inspiração real para o personagem "
                "Major Anacleto no conto 'A volta do marido pródigo', do clássico Sagarana, de João Guimarães Rosa."
            ),
            "evidence_links": [
                {"label": "Referência literária: Sagarana (Guimarães Rosa)", "type": "note", "detail": "O Museu Casa Guimarães Rosa preserva este retrato e fotografias de sua residência em Itaguara (MCGR009_0434, MCGR009_0444)."},
            ],
            "parsed_text": (
                "MUSEU CASA GUIMARÃES ROSA (SECULT-MG) — Item MCGR009_0431\n\n"
                "Retratado: Major Antônio Luiz de Oliveira Vilela (1863–1936)\n"
                "Local: Itaguara / Itaúna, Minas Gerais · Data: Outubro de 1919\n"
                "Contexto: Chefe político local e inspiração direta do personagem 'Major Anacleto' "
                "no conto 'A volta do marido pródigo' (Sagarana, 1946)."
            ),
            "original_text": "Fotografia de estúdio datada de outubro de 1919, acervo SECULT-MG / Museu Casa Guimarães Rosa.",
        },
        {
            "id": "ART09",
            "title": "Gláucio Nogueira Bustamante",
            "subtitle": "Mapa da Diversidade Cultural de Itaúna (S012)",
            "date": "séc. XX–XXI",
            "year": 1995,
            "category": "Retrato Histórico",
            "place_id": "itauna",
            "source_id": "S012",
            "image": "01_fontes_brutas/certidoes_e_registros/retratos_historicos/I005_glaucio_bustamante_mapa_diversidade.jpg",
            "person_ids": ["I005", "I002", "I181", "I182"],
            "summary": (
                "Fotografia institucional de Gláucio Nogueira Bustamante (I005), filho do Dr. Antônio Bustamante "
                "da Costa e de Raimunda 'Nenzú' Mendes Nogueira, preservada no Mapa da Diversidade Cultural de Itaúna."
            ),
            "evidence_links": [
                {"label": "Ponte documental das linhagens Bustamante e Nogueira", "type": "note", "detail": "Conecta Itaúna do século XX à descendência de Pouso Alto, Juiz de Fora (1713) e Astúrias (1364)."},
            ],
            "parsed_text": (
                "MAPA DA DIVERSIDADE CULTURAL DE ITAÚNA (Fonte S012)\n\n"
                "Retratado: Gláucio Nogueira Bustamante (I005)\n"
                "Filiação: Dr. Antônio Bustamante da Costa (I181) × Raimunda Mendes Nogueira 'Nenzú' (I182)\n"
                "Cônjuge: Maria da Conceição Oliveira Bustamante (I006)."
            ),
            "original_text": "Retrato publicado no perfil oficial do Mapa da Diversidade Cultural (Itaúna, MG).",
        },
        {
            "id": "ART10",
            "title": "Genealogia da Família Corradi — Capa & Raízes (1857)",
            "subtitle": "Obra de referência familiar (S004, 2023, p. 1)",
            "date": "2023",
            "year": 1857,
            "category": "Livro & Genealogia",
            "place_id": "rovere_veronese",
            "source_id": "S004",
            "image": "assets/artifacts/pdf_corradi_p1-01.jpg",
            "person_ids": ["I011", "I012", "I007", "I004", "I001"],
            "summary": (
                "Capa do levantamento compilado 'Genealogia da Família Corradi' (2023, 40 páginas), base documental "
                "que reúne batismos, casamentos e a história dos Corradi desde Roverè Veronese (Verona) até "
                "Itabirito e a siderurgia de Itaúna."
            ),
            "evidence_links": [
                {"label": "Batismo em Roverè Veronese (21/02/1857, nº 9)", "type": "note", "detail": "Marcellino Corradi nasceu sob o Império Austríaco (Reino Lombardo-Vêneto, 1815–1866)."},
                {"label": "Cotejo crítico com o Manifesto de 1888 (C012)", "type": "conflict", "detail": "Ver análise GPS comparando a data de chegada relatada em S004 com o documento primário do Vapor Tibet."},
            ],
            "parsed_text": (
                "GENEALOGIA DA FAMÍLIA CORRADI (Fonte S004 — Edição 2023, 40 pp.)\n\n"
                "Compilação familiar cobrindo a origem em Roverè Veronese (Verona, Vêneto — 1º dos XIII Comuni Cimbri), "
                "o casamento de Marcellino Corradi e Maria Vereconda Corlaiti (05/10/1881), o estabelecimento em "
                "Itabira do Campo (Itabirito) e a consolidação do ramo Corradi em Itaúna (MG)."
            ),
            "original_text": "Página 1 digitalizada do PDF '114_2023_Genealogia_da_Familia_Corradi.pdf'.",
        },
        {
            "id": "ART11",
            "title": "Genealogia Corradi — Página 3: Roverè Veronese & Chegada",
            "subtitle": "Assento de Roverè di Velo e filhos do casal (S004, p. 3)",
            "date": "1881",
            "year": 1881,
            "category": "Livro & Genealogia",
            "place_id": "itabirito",
            "source_id": "S004",
            "image": "assets/artifacts/pdf_corradi_p3-03.jpg",
            "person_ids": ["I011", "I012", "I007"],
            "summary": (
                "Página 3 do livro da Família Corradi detalhando o núcleo fundador de Marcellino Corradi e "
                "Maria Vereconda Corlaiti, suas datas vitais e a sequência de filhos — fonte comparada diretamente "
                "ao manifesto primário do Vapor Tibet (02/05/1888)."
            ),
            "evidence_links": [
                {"label": "Conflito C012: Comparar com Manifesto do Vapor Tibet", "type": "conflict", "detail": "S004 lista Teresa (1882), Virgílio (1884) e Horácio (1887) em Itabira do Campo; o manifesto de 1888 mostra os 3 chegando do porto de Gênova com os pais."},
            ],
            "parsed_text": (
                "GENEALOGIA DA FAMÍLIA CORRADI — Página 3 (Fonte S004)\n\n"
                "Registra Marcellino Corradi (*21/02/1857 Roverè Veronese), Maria Vereconda Corlaiti (*16/01/1860), "
                "casamento em 05/10/1881, e a relação dos filhos: Thereza (1882), Virgílio (1884), Horácio (1887), "
                "Hermínio (1890) e Antônio Marcelino Corradi (I007, *06/05/1892)."
            ),
            "original_text": "Página 3 digitalizada do PDF '114_2023_Genealogia_da_Familia_Corradi.pdf'.",
        },
        {
            "id": "ART12",
            "title": "A Família Fortes Bustamante (1364–1998)",
            "subtitle": "Obra histórica e Processo De Genere · 244 páginas (S005)",
            "date": "1364–1998",
            "year": 1364,
            "category": "Monografia Histórica",
            "place_id": "cangas_narcea",
            "source_id": "S005",
            "image": "assets/artifacts/pdf_fortes_p1-001.jpg",
            "person_ids": ["I136", "I163", "I164", "I142", "I181"],
            "summary": (
                "Monografia de 244 páginas documentando os Fortes Bustamante desde a escritura asturiana de "
                "10/08/1364 (Gonzalo Fuertes de Cangas, Monastério de San Juan de Corias), passando pelo Juiz de Fora "
                "Dr. Luiz Fortes de Bustamante e Sá (1678–1741) até Pouso Alto e Itanhandu."
            ),
            "evidence_links": [
                {"label": "Escritura de 10/08/1364 (Asturias Ilustrada, 1760)", "type": "note", "detail": "Ponto mais antigo verificado de toda a árvore genealógica — Geração -22."},
                {"label": "Crítica à Lenda de Carlos Magno (H008)", "type": "conflict", "detail": "A própria obra (pp. 16–19, citando Georges Duby) refuta o vínculo lendário com 'Dom Rodrigo, sobrinho de Carlos Magno'."},
            ],
            "parsed_text": (
                "FAMÍLIA FORTES BUSTAMANTE (Fonte S005 — 244 pp.)\n\n"
                "Reúne o Processo De Genere de Portugal, a carta régia de Juiz de Fora (ANTT), os assentos da "
                "Capela do Capivari (Pouso Alto) e a linhagem asturiana Fuertes de Sierra / Fuertes de Cangas até "
                "10 de agosto de 1364."
            ),
            "original_text": "Página 1 digitalizada do PDF '126_FamiliaFortesBustamante.pdf'.",
        },
        {
            "id": "ART13",
            "title": "Inventário Coleção Família Caldeira Brant (APM)",
            "subtitle": "Arquivo Público Mineiro — Origem Flamenga em Antuérpia (1643)",
            "date": "1643–1730",
            "year": 1643,
            "category": "Arquivo Público",
            "place_id": "antuerpia",
            "source_id": "S026",
            "image": "assets/artifacts/pdf_brant_p4-4.jpg",
            "person_ids": ["I240", "I234", "I225"],
            "summary": (
                "Inventário oficial do Arquivo Público Mineiro (p. 4) registrando o nascimento de Jan van Brabant "
                "(Hans van Brant / João Caldeira Brant) em Antuérpia, Bélgica, em 10/03/1643, filho de Paul van Brabant "
                "e Cornélia Keteler — que traduziu 'Keteler' para 'Caldeira' em Lisboa — e a trajetória de seu filho "
                "Ambrósio Caldeira Brant em São João del-Rei."
            ),
            "evidence_links": [
                {"label": "Tradução flamenga: Keteler → Caldeira", "type": "note", "detail": "Cônsul em Lisboa, Jan van Brabant naturalizou-se português e adotou o sobrenome Caldeira Brant."},
                {"label": "Conflito C011 (Vínculo Jacinta Maria → Ambrósio)", "type": "conflict", "detail": "Mantido em status PROVÁVEL até confirmação paroquial direta de Jacinta Maria da Assunção (I225)."},
            ],
            "parsed_text": (
                "ARQUIVO PÚBLICO MINEIRO — INVENTÁRIO DA COLEÇÃO FAMÍLIA CALDEIRA BRANT (p. 4)\n\n"
                "Documenta Jan van Brabant (João Caldeira Brant, *10/03/1643, Antuérpia, filho de Paul van Brabant "
                "e Cornélia Keteler) e seu filho, o Mestre de Campo Ambrósio Caldeira Brant (*21/12/1673 Lisboa "
                "†1728/1730 São João del-Rei), comandante emboaba e 1º Juiz Ordinário de São João del-Rei (08/12/1713)."
            ),
            "original_text": "Página 4 digitalizada do PDF 'APM_Inventario_Caldeira_Brant.pdf' (Arquivo Público Mineiro).",
        },
        {
            "id": "ART14",
            "title": "Revista do Arquivo Público Mineiro — Sertões da Mantiqueira",
            "subtitle": "Estudo histórico sobre Pouso Alto, Borda do Campo e os Fortes Bustamante",
            "date": "1709–1750",
            "year": 1709,
            "category": "Arquivo Público",
            "place_id": "pouso_alto",
            "source_id": "S031",
            "image": "assets/artifacts/pdf_mantiqueira_p1-1.jpg",
            "person_ids": ["I136", "I134", "I132"],
            "summary": (
                "Artigo da Revista do Arquivo Público Mineiro (RAPM) analisando a ocupação colonial da Serra da "
                "Mantiqueira, Borda do Campo (Barbacena), Capivari e Pouso Alto — cenário da dupla ascendência "
                "Fortes Bustamante nos séculos XVIII e XIX."
            ),
            "evidence_links": [
                {"label": "Sesmaria do Juiz de Fora (1713)", "type": "note", "detail": "Concedida ao Dr. Luiz Fortes de Bustamante e Sá ao longo do Caminho Novo das Minas."},
            ],
            "parsed_text": (
                "REVISTA DO ARQUIVO PÚBLICO MINEIRO (RAPM 2012/2013)\n\n"
                "Contexto histórico-documental da ocupação dos sertões da Mantiqueira, das sesmarias ao longo do "
                "Caminho Novo e da fixação das famílias fundadoras de Barbacena, Pouso Alto e Itanhandu."
            ),
            "original_text": "Página 1 digitalizada do PDF 'APM_RAPM_2012E03_Mantiqueira.pdf'.",
        },
    ]


def build_stories() -> list[dict]:
    """Histórias curadas para a aba Linha do Tempo (modo Histórias)."""
    return [
        {
            "id": "ST01", "year_label": "1364", "year": 1364,
            "title": "A escritura asturiana de San Juan de Corias",
            "summary": "Em 10 de agosto de 1364, Gonzalo Fuertes de Cangas e Inês González registram escritura ligada ao Monastério de San Juan de Corias, nas Astúrias — o marco documental mais antigo da família (Geração −22), onze gerações antes da chegada do ramo ao Brasil.",
            "artifact_id": "ART12", "place_id": "cangas_narcea",
            "person_ids": ["I163", "I164"],
            "tag": "Astúrias · Espanha",
        },
        {
            "id": "ST02", "year_label": "1470–1597", "year": 1470,
            "title": "Da Ilha da Madeira à São Vicente quinhentista",
            "summary": "Pelo ramo materno de Wanda Nogueira (I003), a genealogia alcança o Funchal (c. 1470, Paulo Rodrigues) e os primeiros inventários de São Paulo quinhentista (SAESP), com João do Prado (natural de Olivença, inventário de 1597) e Felipa Vicente (†1627).",
            "artifact_id": None, "place_id": "madeira",
            "person_ids": ["I125", "I101", "I102"],
            "tag": "Madeira → São Paulo",
        },
        {
            "id": "ST03", "year_label": "1643", "year": 1643,
            "title": "De Antuérpia a Lisboa: Keteler vira Caldeira Brant",
            "summary": "Nasce em Antuérpia (10/03/1643) Jan van Brabant, filho de Paul van Brabant e Cornélia Keteler. Cônsul em Lisboa, traduz o sobrenome materno flamenco para 'Caldeira' e inicia a linhagem que, em Minas Gerais, daria origem ao 1º Juiz Ordinário de São João del-Rei (1713).",
            "artifact_id": "ART13", "place_id": "antuerpia",
            "person_ids": ["I240", "I234"],
            "tag": "Flandres → Minas Gerais",
        },
        {
            "id": "ST04", "year_label": "1678–1741", "year": 1713,
            "title": "O Juiz de Fora que batizou uma cidade",
            "summary": "Nascido na Vila de Ourém (1678), o bacharel Dr. Luiz Fortes de Bustamante e Sá é nomeado Juiz de Fora do Rio de Janeiro (carta régia na Torre do Tombo) e recebe em 1713 a 'Sesmaria do Juiz de Fora' no Caminho Novo — origem histórica do nome da cidade mineira.",
            "artifact_id": "ART14", "place_id": "ourem",
            "person_ids": ["I136", "I138"],
            "tag": "Ourém → Juiz de Fora",
        },
        {
            "id": "ST05", "year_label": "1811", "year": 1811,
            "title": "O testamento de 28 páginas em Tamanduá",
            "summary": "Natural de Frazão (Porto, *1725), o Ten.-Cel. Antônio Vilela Frazão redige testamento detalhando a Fazenda Engenho do Bom Jardim da Mata do Jacaré, lavras de ouro no Paraopeba, 400 barris de aguardente e o custeio dos estudos sacerdotais do neto.",
            "artifact_id": None, "place_id": "frazao",
            "person_ids": ["I214", "I215"],
            "tag": "Porto → Minas Gerais",
        },
        {
            "id": "ST06", "year_label": "1857–1860", "year": 1857,
            "title": "Os Cimbros de Roverè sob o Império Austríaco",
            "summary": "Marcellino Corradi (*21/02/1857) e Maria Vereconda Corlaiti (*16/01/1860) nascem em Roverè Veronese — o 1º dos XIII Comuni Cimbri (colônia alpina bávaro-tirolesa de 1287) — quando a província de Verona ainda integrava o Império Austríaco (1815–1866), explicando a memória familiar de origem austríaca.",
            "artifact_id": "ART10", "place_id": "rovere_veronese",
            "person_ids": ["I011", "I012"],
            "tag": "Império Austríaco · Vêneto",
        },
        {
            "id": "ST07", "year_label": "1877", "year": 1877,
            "title": "Cofundação em Campos dos Goytacazes",
            "summary": "O português Joaquim Pereira Barbosa Cabral (nascido em São João de Ovil, Baião) e Maria Cândida de Mattos Pimenta cofundam em 11/03/1877 a Igreja Presbiteriana de Campos dos Goytacazes, com intensa presença na imprensa fluminense entre 1872 e 1899.",
            "artifact_id": None, "place_id": "campos",
            "person_ids": ["I030", "I031"],
            "tag": "Porto → Campos, RJ",
        },
        {
            "id": "ST08", "year_label": "1888", "year": 1888,
            "title": "Onze dias antes da Lei Áurea: o Vapor Tibet",
            "summary": "Em 2 de maio de 1888, o manifesto do Vapor Tibet (Gênova → Rio de Janeiro) registra nas linhas 42–46 Marcellino Corradi (31), a esposa 'Benardina' (28) e os três filhos pequenos: Teresa (5), Virgílio (3½) e Orázio (1). Quatro anos depois nasceria no Brasil Antônio Marcelino Corradi (I007).",
            "artifact_id": "ART01", "place_id": "rio_de_janeiro",
            "person_ids": ["I011", "I012", "I007"],
            "tag": "Travessia Atlântica · C012",
        },
        {
            "id": "ST09", "year_label": "1919", "year": 1919,
            "title": "O Major Anacleto que inspirou o Sagarana",
            "summary": "Em outubro de 1919, o Major Antônio Luiz de Oliveira Vilela (1863–1936), chefe político de Itaguara, posa para o retrato hoje guardado no Museu Casa Guimarães Rosa. Sua figura inspirou o personagem Major Anacleto no conto 'A volta do marido pródigo'.",
            "artifact_id": "ART08", "place_id": "itaguara",
            "person_ids": ["I192", "I190"],
            "tag": "Itaguara · Literatura",
        },
        {
            "id": "ST10", "year_label": "1933–1943", "year": 1943,
            "title": "Dr. Antônio Bustamante: 'O Milionário do Bem'",
            "summary": "Médico, poeta, sobrevivente da pólio e presidente do Esporte Clube de Itaúna, Dr. Antônio Bustamante casou-se com Raimunda 'Nenzú' Mendes Nogueira. Na véspera de sua morte (09/10/1943), inscreveu a esposa na escola de enfermagem da Cruz Vermelha para enfrentar o preconceito pelo exemplo.",
            "artifact_id": "ART02", "place_id": "itauna",
            "person_ids": ["I181", "I182", "I246", "I005"],
            "tag": "Itaúna · 2ª Guerra",
        },
        {
            "id": "ST11", "year_label": "1994", "year": 1994,
            "title": "O encontro das linhagens em Itaúna",
            "summary": "Em 23 de julho de 1994, na Matriz de Sant'Ana de Itaúna, casam-se Alberto Corradi Junior (I001) e Gláucia Oliveira Bustamante Corradi (I002), reunindo numa só árvore 662 anos de registros entre Astúrias, Portugal, Flandres, Império Austríaco, Itália e Minas Gerais.",
            "artifact_id": "ART09", "place_id": "itauna",
            "person_ids": ["I001", "I002", "I004", "I003", "I005", "I006"],
            "tag": "Itaúna · Geração 0",
        },
    ]


def build_summary_chapters() -> list[dict]:
    """Capítulos editoriais ilustrados para a aba Resumo (estilo monografia digital)."""
    return [
        {
            "id": "ch1",
            "eyebrow": "Corradi & Corlaiti • Capítulo 1 • 1815–1892",
            "title": "Dos Montes Lessini ao Vapor Tibet",
            "person_ids": ["I011", "I012", "I007", "I004", "I001"],
            "paragraphs": [
                "Na memória da família Corradi, os antepassados teriam vindo da Áustria. O cruzamento entre os registros paroquiais de Verona e a geopolítica europeia do século XIX revela por que essa memória estava certa: Roverè Veronese (antiga Roverè di Velo), onde nasceram Marcellino Corradi (21/02/1857) e Maria Vereconda Corlaiti (16/01/1860), foi o primeiro dos XIII Comuni Cimbri — colônia germânica alpina fundada em 1287 — e pertencia ao Império Austríaco (Reino Lombardo-Vêneto) até 1866.",
                "Em 2 de maio de 1888, onze dias antes da assinatura da Lei Áurea, o manifesto de bordo do Vapor francês Tibet, partido de Gênova rumo ao Porto do Rio de Janeiro, registrou nas linhas 42 a 46 a chegada de Marcellino (31 anos, contadino), sua esposa grafada foneticamente como 'Benardina' (28) e os três filhos mais velhos: Teresa (5), Virgílio (3½) e Orázio (1). Todas as cinco idades conferem ao mês com as datas familiares.",
                "O documento primário de 1888 inaugura o Conflito Documental C012 frente à tradição compilada em 2023 (S004), que situava a chegada logo após o casamento de 1881. Seguidos pelo nascimento de Hermínio (1890) e de Antônio Marcelino Corradi (06/05/1892) em Minas Gerais, os Corradi consolidaram em Itabirito e depois em Itaúna um legado ligado ao trabalho industrial e à siderurgia mineira."
            ],
            "citations": ["S036", "S004", "S019"],
            "figure": {
                "artifact_id": "ART01",
                "caption": "Manifesto original do Vapor Tibet (02/05/1888, linhas 42–46): Marcellino Corradi, esposa 'Benardina' e filhos Teresa, Virgílio e Orázio desembarcando no Rio de Janeiro."
            },
            "map_illustration": "corradi_route",
        },
        {
            "id": "ch2",
            "eyebrow": "Fortes Bustamante & Fuertes • Capítulo 2 • 1364–1943",
            "title": "Das Astúrias ao 'Milionário do Bem' em Itaúna",
            "person_ids": ["I181", "I182", "I136", "I142", "I163"],
            "paragraphs": [
                "Pelo ramo paterno de Gláucia Oliveira Bustamante Corradi (I002), a árvore recua vinte e duas gerações contínuas até 10 de agosto de 1364, quando Gonzalo Fuertes de Cangas e Inês González figuram em escritura ligada ao Monastério de San Juan de Corias, nas Astúrias (Asturias Ilustrada, 1760). Onze gerações depois, o bacharel Dr. Luiz Fortes de Bustamante e Sá (1678–1741), natural de Ourém, torna-se Juiz de Fora do Rio de Janeiro (carta régia na Torre do Tombo) e primeiro sesmeiro da 'Sesmaria do Juiz de Fora' em 1713.",
                "Nota metodológica GPS: a lenda oral que ligava o sobrenome Bustamante a um suposto 'Dom Rodrigo, sobrinho de Carlos Magno' no século VIII é expressamente refutada pela historiografia (S005, pp. 16–19, apoiada em Georges Duby). O sobrenome Bustamante entra na documentação verificável em Portugal no século XVII (Luiz de Bustamante × Jerônima de Esparsa), enquanto a raiz medieval de 1364 pertence à varonia asturiana Fuertes de Cangas.",
                "Após dois séculos de dupla ascendência nos sertões da Mantiqueira (Pouso Alto e Itanhandu), a linhagem chega a Itaúna na figura extraordinária do Dr. Antônio Bustamante da Costa (c. 1910–1943). Sobrevivente da poliomielite, médico, poeta e presidente do Esporte Clube de Itaúna — que chegou a trazer o América-RJ para um jogo histórico na cidade —, casou-se com Raimunda 'Nenzú' Mendes Nogueira. Na véspera de sua morte (09/10/1943), inscreveu a própria esposa na recém-criada Escola de Enfermagem da Cruz Vermelha para calar o preconceito pelo exemplo, sendo eternizado no discurso fúnebre como 'o milionário do Bem'."
            ],
            "citations": ["S005", "S024", "S031", "S033"],
            "figure": {
                "artifact_id": "ART02",
                "caption": "Dr. Antônio Bustamante da Costa (à esquerda) com Orlando Gomide em Itaúna, em 10 de novembro de 1933 — fotografia preservada no jornal ITA VOX (1986)."
            },
            "map_illustration": "bustamante_route",
        },
        {
            "id": "ch3",
            "eyebrow": "Nogueira de Faria & Mendes • Capítulo 3 • 1886–2017",
            "title": "A Casa de João Nogueira em Itaúna",
            "person_ids": ["I005", "I182", "I183", "I246", "I247"],
            "paragraphs": [
                "O cruzamento dos recortes do jornal ITA VOX (1987), dos registros do Cemitério Central de Itaúna (Lote 01/50/03), de 18 fontes no FamilySearch e de atas da Câmara Municipal resolveu o Conflito C010 e revelou a ascendência materna de Gláucio Nogueira Bustamante (I005).",
                "Sua mãe, Raimunda Mendes Nogueira — conhecida por toda a vida como 'Nenzú', apelido que legou à filha Maria Nenzu — era filha única entre irmãos do líder cívico João Nogueira de Faria (1886–1950, membro do 2º Conselho Consultivo de Itaúna em 1932 e hoje homenageado com a Praça João Nogueira) e de Maria da Conceição Mendes. Entre os irmãos de Nenzú destacaram-se José Mendes Nogueira ('Zé Nogueira', 1924–2017, fundador do Grupo J. Mendes) e o médico Dr. Walter Mendes Nogueira (1926–1989)."
            ],
            "citations": ["S033", "S034", "S035", "S003"],
            "figure": {
                "artifact_id": "ART05",
                "caption": "Crônica de Rubem de Lima Coutinho (ITA VOX, junho de 1987) sobre o lar de Nenzú, seu pai João Nogueira e o casamento com Dr. Bustamante."
            },
        },
        {
            "id": "ch4",
            "eyebrow": "Oliveira Vilela & Caldeira Brant • Capítulo 4 • 1605–1936",
            "title": "De Antuérpia e do Porto ao Sagarana",
            "person_ids": ["I006", "I190", "I192", "I214", "I234", "I240"],
            "paragraphs": [
                "Pelo lado materno de Gláucia (Maria da Conceição Oliveira Bustamante, I006), a família encontra um dos capítulos mais singulares da literatura e da história mineira. Seu avô, o Major Antônio Luiz de Oliveira Vilela (1863–1936), chefe político de Itaguara, foi a inspiração direta de João Guimarães Rosa para o personagem Major Anacleto no conto 'A volta do marido pródigo', de Sagarana.",
                "Recuando ao século XVIII, o Ten.-Cel. Antônio Vilela Frazão (*1725 em Frazão, Porto) legou um testamento de 28 páginas (1811/1813) descrevendo sua Fazenda Engenho do Bom Jardim da Mata do Jacaré, lavras de ouro no Paraopeba e o custeio dos estudos sacerdotais do neto.",
                "Mais longe ainda, pela linha de Jacinta Maria da Assunção (vínculo sob status Provável no Conflito C011), as fontes conectam o ramo ao Mestre de Campo Ambrósio Caldeira Brant (1673–1730), primeiro Juiz Ordinário de São João del-Rei (1713) — filho do flamenco Jan van Brabant (Hans van Brant), nascido em Antuérpia em 10/03/1643, que traduziu o sobrenome materno Keteler para 'Caldeira' ao naturalizar-se português."
            ],
            "citations": ["S022", "S025", "S026", "S023"],
            "figure": {
                "artifact_id": "ART08",
                "caption": "Major Antônio Luiz de Oliveira Vilela em outubro de 1919 — fotografia do acervo do Museu Casa Guimarães Rosa (SECULT-MG)."
            },
        },
        {
            "id": "ch5",
            "eyebrow": "Faria Sodré & Troncos Paulistas • Capítulo 5 • 1470–1915",
            "title": "Da Ilha da Madeira a Pitangui e São Vicente",
            "person_ids": ["I003", "I026", "I042", "I064", "I101", "I125"],
            "paragraphs": [
                "A linhagem materna de Wanda Nogueira de Mattos Corradi (I003) atravessa Minas Gerais e São Paulo rumo aos primórdios da colonização atlântica. Passando por Flávio José de Faria (citado no Liberal Mineiro de 1882–1889) e pelo núcleo colonial de Miguel de Faria Sodré em Pitangui e Igaratinga, a árvore atinge a São Paulo quinhentista.",
                "Nos inventários e testamentos do Arquivo do Estado de São Paulo (SAESP) surgem João do Prado (natural de Olivença, inventário de 1597), Felipa Vicente (†1627) e os troncos Leme, Bueno, Preto e Moraes de Antas — recuando ainda mais até Paulo Rodrigues no Funchal, Ilha da Madeira (c. 1470)."
            ],
            "citations": ["S008", "S018", "S028", "S032"],
        },
        {
            "id": "ch6",
            "eyebrow": "Cabral & Mattos Pimenta • Capítulo 6 • 1746–1901",
            "title": "Do Porto a Campos dos Goytacazes",
            "person_ids": ["I029", "I030", "I031"],
            "paragraphs": [
                "Pela avó materna de Wanda (Almerinda de Mattos Faria), a pesquisa cruza Minas rumo ao Norte Fluminense. Joaquim Pereira Barbosa Cabral (nascido em São João de Ovil, Baião, Porto) e Maria Cândida de Mattos Pimenta (de raízes em Marco de Canaveses desde 1746) foram cofundadores da Igreja Presbiteriana de Campos dos Goytacazes em 11 de março de 1877.",
                "A Hemeroteca Digital da Biblioteca Nacional confirmou quinze menções a Joaquim na imprensa do Rio de Janeiro entre 1872 e 1899 (Gazeta de Campos, Jornal do Commercio, O Paiz e O Fluminense) — silenciando exatamente após seu falecimento em janeiro de 1901."
            ],
            "citations": ["S009", "S011", "S028", "S030"],
        },
        {
            "id": "ch7",
            "eyebrow": "Fronteiras da Pesquisa • Capítulo 7 • Padrão GPS",
            "title": "Convergências, Hipóteses e Próximos Cartórios",
            "person_ids": ["I008", "I025", "I027", "I170", "I177"],
            "paragraphs": [
                "Seguindo o Genealogical Proof Standard (GPS), toda hipótese ainda sem certidão primária permanece estritamente separada da árvore confirmada. Entre elas está a possível convergência dos ramos Corradi (I001) e Bustamante (I002) na São Paulo do século XVI via João do Prado e Felipa Vicente (H009, Provável), e a pista paleográfica de 1619 mencionando parentesco com a descendência de João Ramalho e Bartira (H007, Hipótese).",
                "No plano recente (Geração −3 em Itaúna), duas frentes cartorárias permanecem abertas para futuras atualizações: o ramo Oliveira de Iracema de Oliveira Corradi (1900–1936, BW-005) e o ramo Nogueira de Olímpio Nogueira de Sousa (c. 1877–1963, BW-006)."
            ],
            "citations": ["S015", "S017", "S003"],
        },
    ]


def build_narratives() -> dict:
    """Duas narrativas literárias completas e enriquecidas historicamente: Lado do Pai e Lado da Mãe."""
    return {
        "paterna": {
            "id": "paterna",
            "book_number": "Livro I",
            "side_label": "Lado do Pai",
            "short_tab": "Lado do Pai",
            "title": "Das Montanhas Cimbrias ao Ferro de Minas",
            "subtitle": "A saga paterna de Alberto Corradi Junior (I001) — unindo os Alpes sob o Império Austríaco, o açúcar da Ilha da Madeira quinhentista, o ouro de Pitangui e o Norte Fluminense até Itaúna.",
            "houses": "Corradi · Corlaiti · Nogueira · Faria Sodré · Cabral",
            "span": "c. 1470 — 2026",
            "reading_time": "~12 min de leitura",
            "flags": ["🇦🇹", "🇮🇹", "🇵🇹", "🇧🇷"],
            "accent": "#8c6239",
            "accent_soft": "#efe6d8",
            "teaser": (
                "Começa em vilarejos alpinos de língua germânica acima de Verona — então súditos do Império Austríaco —, "
                "cruza o Atlântico onze dias antes da Lei Áurea até o primeiro alto-forno da siderurgia brasileira e se "
                "encontra em Minas com raízes madeirenses de 1470, inventários paulistas de 1597, a Revolta de Pitangui "
                "e a imprensa carioca do Segundo Reinado."
            ),
            "chapters": [
                {
                    "id": "p1",
                    "eyebrow": "Livro I · Capítulo 1 · 1287–1881",
                    "title": "Os Cimbros sob a Águia Austríaca",
                    "person_ids": ["I013", "I014", "I011", "I012"],
                    "paragraphs": [
                        "Durante gerações, repetiu-se nas conversas de família uma frase curiosa: os Corradi não teriam vindo apenas da Itália, mas da Áustria. À primeira vista, quando encontramos os registros de batismo da família na província de Verona, a memória oral pareceu um equívoco de mapa. Bastou, porém, recuar um passo na história europeia para descobrir que a memória da família estava rigorosamente certa.",
                        "A aldeia de Roverè Veronese — então chamada Roverè di Velo — ergue-se nos Montes Lessini, nas encostas alpinas acima de Verona. Desde o ano de 1287, quando o bispo Bartolomeo della Scala concedeu terras a lenhadores e pastores vindos da Baviera e do Tirol, aquela região formava o núcleo dos Tredici Comuni Cimbri (os Treze Municípios Cimbros): uma ilha cultural e linguística alpina onde se falava o cimbro, um dialeto arcaico do alto-alemão antigo, isolado entre montanhas de pedra calcária.",
                        "Mais do que isso: após a queda de Napoleão e o Congresso de Viena (1815), todo o Vêneto passou a integrar o Império Austríaco sob a coroa dos Habsburgo (o Reino Lombardo-Vêneto), condição que só terminaria em outubro de 1866, após a Terceira Guerra de Independência Italiana. Foi, portanto, como súditos do Imperador da Áustria que nasceram em Roverè Veronese Antônio Corradi (06/09/1830), Elena Tereza Dal Maso (31/01/1835), seu filho Marcellino Corradi (21/02/1857) e sua futura esposa Maria Vereconda Corlaiti (16/01/1860)."
                    ],
                    "quote": {
                        "text": "Dal registro degli atti di Battesimo anno 1857 nº 9 risulta che Figlio di Antonio e di Dal Maso Teresa — Corradi Marcellino — nato il 21 febbraio 1857 in Roverè Veronese, fu battezzato il 22 febbraio 1857.",
                        "attribution": "Extrato paroquial da Curia Vescovile di Verona (Parrocchia di Roverè Veronese, 1857)"
                    },
                    "curiosity": {
                        "label": "Curiosidade Histórica · Por que 'da Áustria'?",
                        "text": "Quem nascia em Verona ou no Vêneto antes de 1866 crescia vendo bandeiras imperiais de Viena, pagava impostos em florins austríacos e carregava documentos emitidos pelo Reino Lombardo-Vêneto. A memória familiar de 'origem austríaca' preservou intacta, por mais de um século, a fronteira geopolítica do dia em que Marcellino e Vereconda vieram ao mundo."
                    },
                    "citations": ["S004", "S019"],
                    "figure": {
                        "artifact_id": "ART10",
                        "caption": "Capa da compilação familiar Genealogia da Família Corradi (2023), que preservou o extrato paroquial de batismo de Marcellino em Roverè Veronese."
                    },
                    "action": {"type": "journey", "pid": "I011", "label": "Seguir a jornada de Marcellino no mapa →"}
                },
                {
                    "id": "p2",
                    "eyebrow": "Livro I · Capítulo 2 · 1888–1968",
                    "title": "Onze Dias Antes da Lei Áurea: o Vapor Tibet e o Berço da Siderurgia",
                    "person_ids": ["I011", "I012", "I007", "I008", "I004"],
                    "paragraphs": [
                        "Na década de 1880, a crise agrária no norte da Itália desencadeou a Grande Emigrazione: milhares de famílias camponesas desceram os Alpes rumo ao porto de Gênova carregando ferramentas, retratos e cartas de parentes já estabelecidos na América. Em maio de 1888, o Vapor francês Tibet cruzou o Atlântico com famílias vênetas a bordo — entre elas, nas linhas 42 a 46 do manifesto original de passageiros, Marcellino Corradi (31 anos, profissão contadino), sua esposa registrada foneticamente pelo escrivão francês como 'Benardina' (28 anos) e três crianças pequenas: Teresa (5 anos), Virgílio (3½ anos — faltavam exatamente dezesseis dias para completar quatro!) e Orázio (1 ano).",
                        "O navio atracou no Porto do Rio de Janeiro em 2 de maio de 1888. Imagine o Brasil naquela semana: faltavam exatamente onze dias para a Princesa Isabel assinar a Lei Áurea (13 de maio de 1888). O Rio fervilhava de comícios abolicionistas, jornais em edição extraordinária e trens partindo da Corte pela Estrada de Ferro Dom Pedro II (depois Central do Brasil) rumo às serras de Minas Gerais.",
                        "A travessia de Marcellino abre um dos achados mais instigantes da pesquisa (Conflito Documental C012): a tradição oral reunida em 2023 (S004) situava a chegada do casal logo após o casamento de outubro de 1881, mas o manifesto contemporâneo do Vapor Tibet prova que os cinco cruzaram o oceano juntos em 02/05/1888 — conferindo ao mês as idades de todos os cinco passageiros! Quatro anos depois, em 6 de maio de 1892, já em Minas Gerais, nasceria o filho brasileiro que continuaria a nossa linha direta: Antônio Marcelino Corradi (I007).",
                        "O ofício trazido das montanhas de pedra dos Lessini encontrou destino perfeito em Minas Gerais. Marcellino trabalhou como pedreiro e mestre de cantaria nas obras ferroviárias da E.F. Dom Pedro II em Carandaí e na histórica Usina Esperança, em Itabira do Campo (atual Itabirito) — inaugurada exatamente em 1888 como o primeiro alto-forno moderno bem-sucedido da siderurgia brasileira! Do ferro de Itabirito a família seguiu para Itaúna, onde Antônio Marcelino casou-se com Iracema de Oliveira (1900–1936), pais de Alberto Corradi (I004)."
                    ],
                    "curiosity": {
                        "label": "Curiosidade de Época · A Usina Esperança (1888)",
                        "text": "Quando Marcellino assentava pedras e fornos em Itabira do Campo, a Usina Esperança fundia o primeiro ferro-gusa contínuo em alto-forno do Brasil — a semente da indústria siderúrgica que décadas mais tarde definiria a economia de Itaúna e do oeste mineiro."
                    },
                    "citations": ["S036", "S004"],
                    "figure": {
                        "artifact_id": "ART01",
                        "caption": "Folha original do manifesto do Vapor Tibet (02/05/1888, linhas 42–46). Clique na imagem para explorar cada linha manuscrita com transcrição interativa."
                    },
                    "map_illustration": "corradi_route",
                    "action": {"type": "artifact_line", "art": "ART01", "line": "42", "label": "Abrir linha 42 do manuscrito com lupa →"}
                },
                {
                    "id": "p3",
                    "eyebrow": "Livro I · Capítulo 3 · c. 1470–1627",
                    "title": "O 'Ouro Branco' da Ilha da Madeira e o Inventário no Meio do Sertão",
                    "person_ids": ["I125", "I101", "I102"],
                    "paragraphs": [
                        "Se o lado paterno do seu pai nos leva aos Alpes do século XIX, o lado materno dele — através da sua avó Wanda Nogueira de Mattos Corradi (I003) — recua de uma só vez quatro séculos adentro, até o nascimento do mundo atlântico.",
                        "Por volta de 1470 — quase trinta anos antes de Pedro Álvares Cabral avistar o Monte Pascoal — nasce no Funchal, na Ilha da Madeira, o nosso ancestral Paulo Rodrigues (I125). A Madeira de 1470 era o coração econômico do Atlântico português: seus engenhos produziam o 'ouro branco' — o açúcar refinado que abastecia cortes de Flandres, Gênova e Veneza e que serviu de laboratório agrícola para a futura colonização do Brasil.",
                        "Duas gerações depois, esse tronco atlântico desembarca na Capitania de São Vicente e na recém-fundada Vila de São Paulo de Piratininga. Ali encontramos João do Prado (I101, nascido cerca de 1540 na praça fortificada de Olivença, no Alentejo), que exerceu o cargo de Juiz Ordinário em São Paulo, e sua esposa Felipa Vicente (I102, falecida em 1627). Ao lado dos troncos Leme, Bueno, Preto e Moraes de Antas, eles pertencem à primeira geração de povoadores da planície paulista."
                    ],
                    "curiosity": {
                        "label": "Curiosidade Histórica · Um Inventário Lavrado no Meio da Mata (1597)",
                        "text": "João do Prado faleceu em 13 de fevereiro de 1597 durante uma expedição armada ao sertão, no arraial do Capitão-Mor João Pereira de Sousa Botafogo. Como exigia a lei das Ordenações, seus bens foram arrolados duas vezes: primeiro no próprio acampamento no mato e depois na Vila de São Paulo (SAESP vol. 1, fl. 77) — um dos inventários mais antigos ainda existentes no Brasil, onde até um chapéu de feltro, uma cunha de ferro ou um gibão de algodão tinham valor declarado em réis."
                    },
                    "citations": ["S008", "S018", "S013"]
                },
                {
                    "id": "p4",
                    "eyebrow": "Livro I · Capítulo 4 · 1683–1957",
                    "title": "A Sétima Vila do Ouro, a Revolta de Pitangui e Sant'Ana de São João Acima",
                    "person_ids": ["I064", "I055", "I042", "I028"],
                    "paragraphs": [
                        "Com a descoberta das grandes jazidas de ouro nas Gerais no final do século XVII, os descendentes paulistas de João do Prado subiram a serra rumo ao oeste mineiro. Entre eles estava Miguel de Faria Sodré (I064), nascido em São Sebastião (litoral de São Paulo) por volta de 1683 e estabelecido em Pitangui — conhecida historicamente como a 'Sétima Vila do Ouro' de Minas Gerais, reduto orgulhoso dos bandeirantes paulistas após a Guerra dos Emboabas.",
                        "Em 1720, Miguel de Faria Sodré ocupou o cargo de Juiz Ordinário de Pitangui — justamente no ano dramático da Revolta de Pitangui (1719–1720), quando moradores da vila se insurgiram contra a cobrança de impostos e contra as tropas enviadas pelo governador Conde de Assumar! Sobrevivendo a esse período turbulento, Miguel faleceu em Pitangui em 1754, deixando sua descendência espalhada por Igaratinga e pelo povoado vizinho de Sant'Ana de São João Acima — o futuro município de Itaúna.",
                        "No século XIX, o ramo já estava solidamente fincado na vida cívica itaunense: Flávio José de Faria (I042, c. 1842–1926) foi vereador em Itaúna e teve seu nome registrado nas páginas do jornal oitocentista Liberal Mineiro (1882–1889), passando o bastão ao filho Serjobes Augusto de Faria (I028, 1885–1957)."
                    ],
                    "curiosity": {
                        "label": "Curiosidade de Lugar · De 'Sant'Ana de São João Acima' a 'Itaúna'",
                        "text": "Até a emancipação em 16 de setembro de 1901, a cidade onde quase toda a família se radicou chamava-se Sant'Ana de São João Acima (por ficar às margens do rio São João). Ao tornar-se município, recebeu o nome tupi Itaúna — 'pedra preta' — em homenagem às rochas escuras da região."
                    },
                    "citations": ["S008", "S028", "S032"]
                },
                {
                    "id": "p5",
                    "eyebrow": "Livro I · Capítulo 5 · 1827–1921",
                    "title": "Do Douro à Imprensa de D. Pedro II e à Igreja de Campos",
                    "person_ids": ["I030", "I031", "I029"],
                    "paragraphs": [
                        "Antes de chegar definitivamente a Itaúna, a árvore materna do seu pai faz um desvio surpreendente pelo Vale do Douro português e pela planície açucareira do Norte Fluminense. Em 16 de janeiro de 1827, nasce na freguesia de São João de Ovil (Concelho de Baião, Distrito do Porto) Joaquim Pereira Barbosa Cabral (I030). Atravessando o Atlântico ainda jovem, casou-se com a campista Generosa Emiliana de Mattos (I031, nascida cerca de 1841 em Guarus, Campos dos Goytacazes).",
                        "Em 11 de março de 1877 — em pleno Império de D. Pedro II, quando o catolicismo era religião oficial de Estado e o protestantismo apenas começava a lançar raízes no interior do Brasil —, Joaquim e Generosa assinaram a ata como membros cofundadores da Igreja Evangélica Presbiteriana de Campos dos Goytacazes.",
                        "A vida pública e comercial de Joaquim foi intensa: pesquisas na Hemeroteca Digital da Biblioteca Nacional revelaram quinze ocorrências de seu nome na grande imprensa do Rio de Janeiro entre 1872 e 1899 — incluindo Gazeta de Campos, Jornal do Commercio, O Paiz, Gazeta de Noticias, Revista de Engenharia e O Fluminense. Da família nasceu em Niterói (02/01/1884) Aureslina Pereira de Mattos (I029), que acompanhou a mudança para Minas Gerais (Abadia de Martinho Campos e Itaúna) e se casou com Serjobes Augusto de Faria."
                    ],
                    "curiosity": {
                        "label": "Curiosidade Biográfica · A Última Viagem a Portugal (1908)",
                        "text": "Já octogenário, depois de construir toda a família entre o Rio de Janeiro e Minas Gerais, Joaquim Pereira Barbosa Cabral embarcou de volta a Portugal para rever a irmã Margarida — e faleceu em sua terra natal em março de 1908. Generosa permaneceu em Itaúna até 1921, ao lado dos filhos e netos."
                    },
                    "citations": ["S009", "S011", "S028", "S030"],
                    "action": {"type": "journey", "pid": "I030", "label": "Ver a rota Portugal → Campos → Itaúna →"}
                },
                {
                    "id": "p6",
                    "eyebrow": "Livro I · Capítulo 6 · 1912–1994",
                    "title": "A Rua Irdevan Nogueira e o Encontro em Sant'Ana",
                    "person_ids": ["I027", "I025", "I026", "I003", "I004", "I001"],
                    "paragraphs": [
                        "Na Itaúna do século XX, todos esses rios — o alpino-austríaco dos Corradi, o paulista-madeirense dos Faria Sodré e o portuense-fluminense dos Cabral — convergiram no mesmo mapa de ruas. Da união de Irdevan Nogueira (I025, 1912–2000, filho de Olímpio Nogueira de Sousa, hoje homenageado com a Rua Irdevan Nogueira em Itaúna) com Maura de Faria Matos Nogueira (I026, 1913–1981) nasceu Wanda Nogueira de Mattos Corradi (I003).",
                        "Em 4 de janeiro de 1958, na Matriz de Sant'Ana de Itaúna (Livro 07, fl. 36v, registro 1), Alberto Corradi (I004, neto do imigrante Marcellino) casou-se com Wanda. Do casal nasceu em 21 de novembro de 1964 Alberto Corradi Junior (I001). Trinta anos mais tarde, em 23 de julho de 1994, sob as mesmas torres de Sant'Ana, a história paterna encontraria o grande rio do Livro II: o casamento com Gláucia Oliveira Bustamante Corradi (I002)."
                    ],
                    "citations": ["S002", "S003", "S004", "S007"]
                }
            ]
        },
        "materna": {
            "id": "materna",
            "book_number": "Livro II",
            "side_label": "Lado da Mãe",
            "short_tab": "Lado da Mãe",
            "title": "Das Astúrias e de Antuérpia ao Milionário do Bem",
            "subtitle": "A saga materna de Gláucia Oliveira Bustamante Corradi (I002) — vinte e duas gerações (1364–2026) entre mosteiros medievais espanhóis, Flandres, o Juiz de Fora, Guimarães Rosa e Itaúna.",
            "houses": "Fortes Bustamante · Fuertes · Nogueira · Oliveira Vilela · Caldeira Brant",
            "span": "1364 — 2026",
            "reading_time": "~14 min de leitura",
            "flags": ["🇪🇸", "🇧🇪", "🇵🇹", "🇧🇷"],
            "accent": "#4f7090",
            "accent_soft": "#e3ebf3",
            "teaser": (
                "Começa com um pergaminho medieval nas montanhas das Astúrias em 1364, passa pelo mito de Carlos Magno, "
                "por um cônsul flamenco de Antuérpia que traduziu o próprio sobrenome para português, pelo magistrado "
                "que batizou Juiz de Fora, pelo personagem real do Sagarana de Guimarães Rosa e pelo médico poeta "
                "lembrado em Itaúna como 'o milionário do Bem'."
            ),
            "chapters": [
                {
                    "id": "m1",
                    "eyebrow": "Livro II · Capítulo 1 · 1364–1678",
                    "title": "O Pergaminho de 1364 e a Lenda de Carlos Magno",
                    "person_ids": ["I163", "I164", "I142", "I143", "I138"],
                    "paragraphs": [
                        "Para encontrar o primeiro registro escrito da linhagem da sua mãe, é preciso voltar 662 anos no tempo — para uma Europa ainda marcada pela Guerra dos Cem Anos e pelas cicatrizes recentes da Peste Negra. Em 10 de agosto de 1364, nas montanhas verdes de Cangas del Narcea, nas Astúrias (Reino de Castela), Gonzalo Fuertes de Cangas (I163) e sua esposa Inês González (I164) firmaram uma escritura de doação de bens ao poderoso Monastério beneditino de San Juan de Corias — hoje conhecido como o 'Escorial das Astúrias'.",
                        "Ali está a Geração −22 da família: o marco documental mais antigo de toda a nossa árvore. A partir de Gonzalo e Inês, onze gerações ininterruptas da casa fidalga dos Fuertes de Sierra / Fuertes de Cangas mantiveram o solar asturiano entre Cangas, Tineo e Navia, atravessando toda a Idade Média tardia e o Renascimento até cruzar a fronteira para Portugal no século XVII, onde se uniram ao sobrenome Bustamante (Luiz de Bustamante I142 × Jerônima de Esparsa I143)."
                    ],
                    "curiosity": {
                        "label": "Mito vs. Documento (GPS · H008) · E Dom Rodrigo, sobrinho de Carlos Magno?",
                        "text": "Uma tradição oral antiga contava que o sobrenome Bustamante remontaria a 'Dom Rodrigo de Bustamante, sobrinho de Carlos Magno' no século VIII. Como demonstram a historiografia medieval (Georges Duby) e a própria monografia da família (S005, pp. 16–19), essas genealogias carolíngias eram mitos de prestígio criados séculos depois pelas casas nobres ibéricas — sem lastro documental no século VIII. A história real, porém, não precisa de lenda: chegar documentalmente a 10 de agosto de 1364 pela varonia Fuertes de Cangas já coloca a família entre as árvores mais profundas documentáveis no Brasil."
                    },
                    "citations": ["S005"],
                    "figure": {
                        "artifact_id": "ART12",
                        "caption": "Capa da monografia histórica A Família Fortes Bustamante (244 páginas, S005), reunindo o Processo De Genere e os brasões das casas Fuertes e Bustamante."
                    }
                },
                {
                    "id": "m2",
                    "eyebrow": "Livro II · Capítulo 2 · 1678–1741",
                    "title": "O Bacharel de Coimbra que Batizou Juiz de Fora",
                    "person_ids": ["I136", "I134", "I138", "I139"],
                    "paragraphs": [
                        "Nascido em 2 de maio de 1678 na Vila de Ourém (Santarém, Portugal), o Dr. Luiz Fortes de Bustamante e Sá (I136) formou-se bacharel em Direito pela Universidade de Coimbra no ano de 1700 — justamente na virada de século em que notícias fabulosas de ouro descoberto nas Gerais incendiavam Lisboa.",
                        "Em 1711, o rei D. João V assinou a carta régia (hoje preservada na Torre do Tombo: ANTT, Mercês de D. João V, lv. 5, f. 14) nomeando-o Juiz de Fora da cidade de São Sebastião do Rio de Janeiro. Ele desembarcou no Rio num momento eletrizante: 1711 foi o próprio ano em que a esquadra do corsário francês René Duguay-Trouin invadiu a Baía de Guanabara e tomou a cidade de assalto!",
                        "Em 1713, Dr. Luiz recebeu da Coroa a concessão da 'Sesmaria do Juiz de Fora', às margens do Caminho Novo — a estrada aberta para ligar as Minas do Ouro diretamente ao porto do Rio de Janeiro sem precisar passar por São Paulo. A fazenda e a paragem do Juiz de Fora prosperaram tanto que batizaram definitivamente a cidade mineira de Juiz de Fora. Décadas depois, ele ainda viveria em São João del-Rei, onde faleceu em 7 de outubro de 1741, deixando em Minas o filho José Fortes de Bustamante e Sá (I134) e a longa linhagem que se enraizaria nos sertões da Serra da Mantiqueira (Barbacena, Pouso Alto e Itanhandu)."
                    ],
                    "curiosity": {
                        "label": "Curiosidade Histórica · Por que o cargo se chamava 'Juiz de Fora'?",
                        "text": "Na administração portuguesa, os juízes locais muitas vezes cediam a pressões de parentes e fazendeiros poderosos. Por isso a Coroa enviava magistrados formados em Coimbra que vinham 'de fora' da terra, sem vínculos locais, para representar a justiça real com independência. Da sesmaria de um desses magistrados — nosso ancestral Dr. Luiz — nasceu o nome de uma das maiores cidades de Minas Gerais."
                    },
                    "citations": ["S005", "S014", "S024", "S031"],
                    "figure": {
                        "artifact_id": "ART14",
                        "caption": "Estudo da Revista do Arquivo Público Mineiro sobre as famílias fundadoras dos sertões da Mantiqueira, Borda do Campo e Pouso Alto."
                    },
                    "map_illustration": "bustamante_route",
                    "action": {"type": "journey", "pid": "I136", "label": "Seguir a rota Ourém → Rio → São João del-Rei →"}
                },
                {
                    "id": "m3",
                    "eyebrow": "Livro II · Capítulo 3 · 1643–1730",
                    "title": "De Antuérpia a São João del-Rei: Como 'Keteler' Virou 'Caldeira'",
                    "person_ids": ["I240", "I234", "I225"],
                    "paragraphs": [
                        "Se mudarmos agora para o ramo da sua avó materna, Maria da Conceição Oliveira Bustamante (I006), o mapa dá um salto inesperado até o Mar do Norte. Em 10 de março de 1643, na próspera cidade portuária de Antuérpia, em Flandres (atual Bélgica), nasce Jan van Brabant (I240), filho de Paul van Brabant e Cornélia Keteler — conforme registra o Inventário da Coleção Família Caldeira Brant no Arquivo Público Mineiro (p. 4).",
                        "Enviado a Lisboa como cônsul flamenco, Jan decidiu naturalizar-se português. Ao adaptar o próprio nome à nova pátria, fez uma tradução genial e literal: em neerlandês, o sobrenome materno 'Keteler' significa caldeireiro — e virou 'Caldeira'! Assim nasceu em Portugal o nome João Caldeira Brant (também registrado como Hans van Brant).",
                        "Seu filho nascido em Lisboa por volta de 1673, o Mestre de Campo Ambrósio Caldeira Brant (I234), tornou-se um dos personagens mais poderosos das Minas Gerais setecentistas: comandou a guarnição emboaba no Rio das Mortes durante a Guerra dos Emboabas (1708–1709), hospedou os governadores da capitania, foi eleito em 8 de dezembro de 1713 um dos dois primeiros Juízes Ordinários da Vila de São João del-Rei — cedendo seu próprio sobrado como sede do Senado da Câmara por seis anos! —, construiu a Capela de N. Sra. da Conceição e originou o célebre tronco mineiro do qual sairia o Marquês de Barbacena."
                    ],
                    "curiosity": {
                        "label": "Rigor GPS (Conflito C011) · Transparência Documental",
                        "text": "A origem flamenga de Jan van Brabant e a biografia de Ambrósio Caldeira Brant estão 100% confirmadas em arquivos oficiais (APM e Arquivo Nacional). Já o elo intermediário que liga nossa ancestral Jacinta Maria da Assunção (I225) como filha de Ambrósio aparece em árvores indexadas (S023), mas ainda aguarda batismo paroquial direto — por isso o mantemos honestamente marcado como [PROVÁVEL]."
                    },
                    "citations": ["S026", "S023"],
                    "figure": {
                        "artifact_id": "ART13",
                        "caption": "Página 4 do Inventário da Coleção Família Caldeira Brant (Arquivo Público Mineiro), detalhando o nascimento de Jan van Brabant em Antuérpia em 10/03/1643."
                    },
                    "action": {"type": "journey", "pid": "I240", "label": "Ver a travessia Antuérpia → Lisboa no mapa →"}
                },
                {
                    "id": "m4",
                    "eyebrow": "Livro II · Capítulo 4 · 1725–1936",
                    "title": "O Testamento de 28 Páginas e o Major Anacleto do Sagarana",
                    "person_ids": ["I214", "I215", "I192", "I190", "I006"],
                    "paragraphs": [
                        "Ainda pelo lado materno de Gláucia, dois homens separados por um século e meio oferecem retratos vivíssimos de Minas Gerais — um no papel de cartório do Brasil colonial, o outro nas páginas da maior literatura brasileira.",
                        "O primeiro é o Tenente-Coronel Antônio Vilela Frazão (I214), nascido em 30 de outubro de 1725 na freguesia de São Martinho de Frazão (Paços de Ferreira, Distrito do Porto). Ao morrer octogenário em Minas Gerais (1813), deixou um testamento monumental de 28 páginas (preservado no Projeto Compartilhar e na Casa dos Contos do APM): nele descreve a Fazenda Engenho do Bom Jardim da Mata do Jacaré (na Vila de São Bento do Tamanduá), uma casa de negócio em Candeias, lavras de ouro no Rio Paraopeba, produção anual de 400 barris de aguardente e 100 arrobas de açúcar, e registra minuciosamente os 497$071 réis investidos para custear os estudos sacerdotais do neto Manoel Luís.",
                        "Cem anos depois, seu descendente em Itaguara (então distrito de Itaúna), o Major Antônio Luiz de Oliveira Vilela (I192, 1863–1936) — avô da sua avó Maria da Conceição (I006) — era o chefe político local que marcou profundamente a imaginação de um jovem médico e escritor que passou por aquelas bandas: João Guimarães Rosa. Major Antônio Luiz serviu de inspiração real para o personagem Major Anacleto no célebre conto 'A volta do marido pródigo', de Sagarana (1946)! Seu retrato de estúdio de outubro de 1919 e as fotografias de sua residência em Itaguara são hoje peças oficiais do Museu Casa Guimarães Rosa (SECULT-MG)."
                    ],
                    "curiosity": {
                        "label": "Curiosidade Literária · Da Política de Itaguara para a Literatura Mundial",
                        "text": "No conto 'A volta do marido pródigo' (Sagarana), Guimarães Rosa recria a atmosfera das pequenas vilas do centro-oeste mineiro com o humor e a autoridade patriarcal do Major Anacleto — eternizando na ficção o perfil real do tetravô Major Antônio Luiz, retratado de chapéu e terno em outubro de 1919."
                    },
                    "citations": ["S022", "S025", "S023"],
                    "figure": {
                        "artifact_id": "ART08",
                        "caption": "Major Antônio Luiz de Oliveira Vilela em outubro de 1919 — fotografia oficial do Dossiê Sagarana no Museu Casa Guimarães Rosa (SECULT-MG)."
                    }
                },
                {
                    "id": "m5",
                    "eyebrow": "Livro II · Capítulo 5 · 1910–1943",
                    "title": "O Médico Poeta, o América-RJ e o 'Milionário do Bem'",
                    "person_ids": ["I184", "I181", "I182", "I246", "I005", "I183"],
                    "paragraphs": [
                        "Depois de dois séculos nos sertões da Mantiqueira — onde o casamento entre os primos Ignácio Fortes Bustamante e Maria Onolasca em Pouso Alto e Itanhandu criou uma dupla ascendência até 1364 —, a linhagem chega a Itaúna na figura inesquecível do seu bisavô: o Dr. Antônio Bustamante da Costa (I181, nascido em Itanhandu por volta de 1910).",
                        "Sobrevivente da poliomielite, Antônio chegou a Itaúna com o apoio do grande amigo Orlando Gomide (com quem posou para a fotografia de 10 de novembro de 1933). Apesar da sequela física, irradiava uma presença magnética: clínico do Hospital de Itaúna ao lado dos Drs. Antônio Augusto Lima Coutinho e Dorinato Lima, orador brilhante, poeta e apaixonado por futebol. Em Itaúna conheceu e se casou com Raimunda Mendes Nogueira — conhecida por toda a vida como 'Nenzú' (I182) —, filha única entre os filhos do líder cívico João Nogueira de Faria (membro do 2º Conselho Consultivo de Itaúna em 1932, hoje Praça João Nogueira) e irmã de José Mendes Nogueira ('Zé Nogueira', fundador do Grupo J. Mendes) e do médico Dr. Walter Mendes Nogueira.",
                        "Como Presidente do Esporte Clube de Itaúna, protagonizou o maior evento esportivo da cidade até então: usou todo o seu prestígio para trazer o elenco profissional do América Football Club do Rio de Janeiro para um amistoso em Itaúna, com banda de música, baile no Club Itaunense e reportagem em cores na revista nacional O Sport Ilustrado. Na medicina preventiva, estava décadas à frente do seu tempo: pedia aos amigos que abandonassem cigarro e álcool, fizessem exercícios respiratórios pela manhã e comessem frutas ('Tomate é uma maravilha. Banana é melhor do que carne').",
                        "Em outubro de 1943 — auge da 2ª Guerra Mundial, com o Brasil mobilizado no conflito —, Dr. Bustamante ajudou a fundar em Itaúna a Escola de Enfermagem da Cruz Vermelha Brasileira (inaugurada em 08/10/1943). Na manhã de 9 de outubro, ao ouvir boatos preconceituosos de que escolas de enfermagem seriam 'imorais' para moças de família, chegou cedo ao hospital e anunciou que acabara de matricular a própria esposa, Nenzú, na turma inaugural. No dia seguinte, 10 de outubro de 1943, faleceu subitamente aos 33 anos — apenas três meses após o nascimento da filha Maria Nenzu. À beira do túmulo, o Dr. Lima Coutinho batizou a instituição de 'Escola de Enfermagem Dr. Bustamante da Costa' e deixou sua definição definitiva: 'não o milionário de pecúnia, mas o milionário do Bem'."
                    ],
                    "quote": {
                        "text": "Não existe talento desperdiçado, meu caro. Aquele nosso amigo bambuiense cumpre a sua missão: de passarinho... Deve ser uma cousa maravilhosa... simplesmente cantar. Assim como ele.",
                        "attribution": "Dr. Antônio Bustamante da Costa em Bambuí (MG), ao ouvir um senhor idoso cantar árias italianas de ouvido na praça (crônica de Rubem de Lima Coutinho, ITA VOX, 1987)"
                    },
                    "curiosity": {
                        "label": "Verso de Amor & Humor Inquebrável",
                        "text": "Quando lhe perguntaram por que dedicara a Itaúna o poema 'Os Verdes Quintais da Minha Terra', respondeu em rima: 'Sim, minha cidade é Itanhandú / Mas, aqui, é terra da Nenzú.' E sobre as sequelas da pólio, sorria aos jovens jogadores do clube: 'Que me importam os meus pés se posso correr e marcar meus gols com os seus?'"
                    },
                    "citations": ["S033", "S034", "S035", "S003", "S005"],
                    "figure": {
                        "artifact_id": "ART02",
                        "caption": "Dr. Antônio Bustamante (à esquerda) e Orlando Gomide em 10/11/1933 — clique para abrir a foto com os rostos marcados e a anotação manuscrita da família."
                    },
                    "action": {"type": "artifact_line", "art": "ART02", "line": "f1", "label": "Abrir foto interativa com rostos marcados →"}
                },
                {
                    "id": "m6",
                    "eyebrow": "Livro II · Capítulo 6 · 1943–2026",
                    "title": "A Convergência dos Dois Rios (e um Mistério de 400 Anos)",
                    "person_ids": ["I005", "I006", "I002", "I001", "I170", "I177"],
                    "paragraphs": [
                        "O legado do Dr. Antônio e de Nenzú continuou no filho Gláucio Nogueira Bustamante (I005), que ao casar-se com Maria da Conceição Oliveira Bustamante (I006) uniu em Itaúna a linha medieval dos Fortes Bustamante à linhagem dos Oliveira Vilela e Caldeira Brant. Desse lar nasceu Gláucia Oliveira Bustamante Corradi (I002).",
                        "Em 23 de julho de 1994, na Matriz de Sant'Ana de Itaúna, o casamento de Alberto Corradi Junior (I001) e Gláucia (I002) fechou um arco de 662 anos — costurando no mesmo fio histórico as Astúrias de 1364, a Ilha da Madeira de 1470, a São Paulo de 1597, a Antuérpia de 1643, o Juiz de Fora de 1713, o Porto de 1725, os Alpes austríacos de 1857, o Vapor Tibet de 1888 e a Itaúna do século XX."
                    ],
                    "curiosity": {
                        "label": "Mistério GPS em Aberto (H009 & H007) · Os Dois Lados Já Tinham se Cruzado no Séc. XVI?",
                        "text": "Há uma pista fascinante ainda sob verificação documental (H009, Provável): pelo ramo materno dos Fortes Bustamante em Pouso Alto (Felipa Gaga do Prado, I170), as fontes indexadas sugerem descendência do mesmo casal quinhentista de São Paulo — João do Prado (I101) e Felipa Vicente (I102) — que já está no Livro I do lado do seu pai! Além disso, uma petição original de 23/04/1619 (SAESP vol. 5, H007, Hipótese) cita parentesco do tronco Lázaro de Torres com a família de Francisco Ramalho Tamarutaca, neto de João Ramalho e Bartira (filha do cacique Tibiriçá)."
                    },
                    "citations": ["S002", "S012", "S015", "S017"],
                    "figure": {
                        "artifact_id": "ART09",
                        "caption": "Gláucio Nogueira Bustamante (I005) — registro preservado no Mapa da Diversidade Cultural de Itaúna (S012)."
                    }
                }
            ]
        }
    }


def build_payload(db: dict) -> dict:
    inds = {i["id"]: i for i in db["individuals"]}
    families = db["families"]

    # Mapear pais, filhos e cônjuges
    parents_of: dict[str, list[str]] = {}
    children_of: dict[str, list[str]] = {}
    spouses_of: dict[str, list[dict]] = {}

    for f in families:
        h = f.get("husband_id")
        w = f.get("wife_id")
        marr = next((e for e in f.get("events", []) if e.get("type") == "MARR"), None)
        marr_info = {"date": marr.get("date"), "place": marr.get("place")} if marr else None
        if h and w:
            spouses_of.setdefault(h, []).append({"id": w, "fid": f["id"], "marr": marr_info})
            spouses_of.setdefault(w, []).append({"id": h, "fid": f["id"], "marr": marr_info})
        for cid in f.get("children_ids", []):
            plist = []
            if h:
                plist.append(h)
                children_of.setdefault(h, []).append(cid)
            if w:
                plist.append(w)
                children_of.setdefault(w, []).append(cid)
            if plist:
                parents_of[cid] = plist

    # Retratos verificados (crops)
    portraits = {
        "I005": "01_fontes_brutas/certidoes_e_registros/retratos_historicos/I005_glaucio_bustamante_crop.jpg",
        "I181": "01_fontes_brutas/certidoes_e_registros/retratos_historicos/I181_dr_antonio_bustamante_1933_crop.jpg",
        "I192": "01_fontes_brutas/certidoes_e_registros/retratos_historicos/I192_major_antonio_luiz_1919_crop.jpg",
    }

    artifacts = build_artifacts()
    artifacts_by_person: dict[str, list[str]] = {}
    artifacts_by_place: dict[str, list[str]] = {}
    for a in artifacts:
        for pid in a["person_ids"]:
            artifacts_by_person.setdefault(pid, []).append(a["id"])
        if a.get("place_id"):
            artifacts_by_place.setdefault(a["place_id"], []).append(a["id"])

    # Construir estrutura de lugares canônicos com eventos e pessoas
    places_map: dict[str, dict] = {}
    for _, canon in CANONICAL_PLACES:
        if canon["id"] not in places_map:
            places_map[canon["id"]] = {
                **canon,
                "events": [],
                "person_ids": set(),
                "years": [],
                "artifact_ids": artifacts_by_place.get(canon["id"], []),
            }

    # Montar indivíduos enxutos e completos
    people_out = []
    all_events_out = []
    for ind in db["individuals"]:
        pid = ind["id"]
        evs = ind.get("events", [])
        birt = next((e for e in evs if e.get("type") == "BIRT"), None)
        deat = next((e for e in evs if e.get("type") == "DEAT"), None)
        b_yr = extract_year(birt.get("date") if birt else None)
        d_yr = extract_year(deat.get("date") if deat else None)
        countries = infer_countries(ind)
        country = countries[0] if countries else "BR"

        ev_list = []
        for e in evs:
            pl = (e.get("place") or "").strip()
            canon = match_canonical_place(pl)
            yr = extract_year(e.get("date"))
            ev_obj = {
                "type": e.get("type", "EVEN"),
                "date": e.get("date") or "",
                "year": yr,
                "place": pl,
                "place_id": canon["id"] if canon else None,
                "desc": e.get("description") or "",
                "status": e.get("status") or ind.get("status", "PROVAVEL"),
                "sources": e.get("source_ids", []),
            }
            ev_list.append(ev_obj)

            if canon:
                pm = places_map[canon["id"]]
                pm["person_ids"].add(pid)
                if yr:
                    pm["years"].append(yr)
                pm["events"].append({
                    "pid": pid,
                    "name": ind["full_name"],
                    "type": ev_obj["type"],
                    "date": ev_obj["date"],
                    "year": yr,
                    "place_raw": pl,
                    "desc": ev_obj["desc"],
                })
            if yr:
                all_events_out.append({
                    "year": yr,
                    "date": ev_obj["date"],
                    "type": ev_obj["type"],
                    "pid": pid,
                    "name": ind["full_name"],
                    "place": canon["name"] if canon else pl,
                    "place_id": canon["id"] if canon else None,
                    "desc": ev_obj["desc"],
                })

        # Irmãos (filhos dos mesmos pais)
        sibs = []
        p_ids = parents_of.get(pid, [])
        if p_ids:
            sib_set = set()
            for p in p_ids:
                for c in children_of.get(p, []):
                    if c != pid:
                        sib_set.add(c)
            sibs = sorted(sib_set)

        ext = ind.get("external_ids") or {}
        fs_id = ext.get("familysearch") if isinstance(ext, dict) else None

        people_out.append({
            "id": pid,
            "name": ind["full_name"],
            "given": ind.get("given_names", ""),
            "surname": ind.get("surname", ""),
            "sex": ind.get("sex", "U"),
            "gen": ind.get("generation", 0),
            "branch": ind.get("branch", ""),
            "status": ind.get("status", "PROVAVEL"),
            "living": ind.get("is_living") == "YES",
            "birth_year": b_yr,
            "death_year": d_yr,
            "birth_place": (birt.get("place") or "") if birt else "",
            "country": country,
            "countries": countries,
            "portrait": portraits.get(pid),
            "notes": [
                {"status": n.get("status", "PROVAVEL"), "text": n.get("text", "")}
                if isinstance(n, dict) else {"status": ind.get("status", "PROVAVEL"), "text": str(n)}
                for n in (ind.get("notes") or [])
                if (isinstance(n, dict) and n.get("text")) or (isinstance(n, str) and n.strip())
            ],
            "sources": ind.get("source_ids", []),
            "fs_id": fs_id,
            "parents": p_ids,
            "children": children_of.get(pid, []),
            "spouses": spouses_of.get(pid, []),
            "siblings": sibs,
            "events": ev_list,
            "artifacts": artifacts_by_person.get(pid, []),
        })

    # Incluir casamentos no feed de lugares e eventos
    for f in families:
        h, w = f.get("husband_id"), f.get("wife_id")
        if not (h and w and h in inds and w in inds):
            continue
        for e in f.get("events", []):
            if e.get("type") != "MARR":
                continue
            pl = (e.get("place") or "").strip()
            canon = match_canonical_place(pl)
            yr = extract_year(e.get("date"))
            pair_name = f"{inds[h]['full_name']} × {inds[w]['full_name']}"
            if canon:
                pm = places_map[canon["id"]]
                pm["person_ids"].add(h)
                pm["person_ids"].add(w)
                if yr:
                    pm["years"].append(yr)
                pm["events"].append({
                    "pid": h,
                    "name": pair_name,
                    "type": "MARR",
                    "date": e.get("date") or "",
                    "year": yr,
                    "place_raw": pl,
                    "desc": e.get("description") or "",
                })
            if yr:
                all_events_out.append({
                    "year": yr,
                    "date": e.get("date") or "",
                    "type": "MARR",
                    "pid": h,
                    "name": pair_name,
                    "place": canon["name"] if canon else pl,
                    "place_id": canon["id"] if canon else None,
                    "desc": e.get("description") or "",
                })

    places_out = []
    for pm in places_map.values():
        if not pm["events"] and not pm["artifact_ids"]:
            continue
        yrs = sorted(pm["years"])
        pm["events"].sort(key=lambda x: (x["year"] or 9999, x["name"]))
        places_out.append({
            "id": pm["id"],
            "name": pm["name"],
            "region": pm["region"],
            "country": pm["country"],
            "lat": pm["lat"],
            "lng": pm["lng"],
            "count": len(pm["events"]),
            "people_count": len(pm["person_ids"]),
            "min_year": yrs[0] if yrs else None,
            "max_year": yrs[-1] if yrs else None,
            "artifact_ids": pm["artifact_ids"],
            "events": pm["events"],
        })
    places_out.sort(key=lambda p: -p["count"])
    all_events_out.sort(key=lambda e: (e["year"], e["name"]))

    sources_out = [
        {
            "id": s["id"],
            "title": s["title"],
            "type": s.get("type", ""),
            "repo": s.get("repository", ""),
            "author": s.get("author", ""),
            "date": s.get("date_published", ""),
            "citation": s.get("citation", ""),
            "reliability": s.get("reliability", ""),
            "url": s.get("url"),
        }
        for s in db.get("sources", [])
    ]

    conflicts_out = [
        {
            "id": c["id"],
            "pid": c.get("individual_id"),
            "status": c.get("status", ""),
            "topic": c.get("field") or c.get("topic") or "",
            "res": c.get("resolution", ""),
        }
        for c in db.get("conflicts", [])
    ]

    hypotheses_out = [
        {
            "id": h["id"],
            "status": h.get("status", "HIPOTESE"),
            "pids": h.get("individual_ids", []),
            "basis": h.get("basis", ""),
        }
        for h in db.get("hypothesized_relations", [])
    ]

    return {
        "meta": {
            "title": "Famílias Corradi & Bustamante",
            "span": "1364–2026",
            "generations": 22,
            "author_credit": "Luca Bustamante Corradi",
            "individuals_count": len(people_out),
            "families_count": len(families),
            "sources_count": len(sources_out),
            "places_count": len(places_out),
            "artifacts_count": len(artifacts),
        },
        "countries": COUNTRIES,
        "houses": LANES,
        "people": people_out,
        "sources": sources_out,
        "conflicts": conflicts_out,
        "hypotheses": hypotheses_out,
        "artifacts": artifacts,
        "stories": build_stories(),
        "all_events": all_events_out,
        "places": places_out,
        "chapters": build_summary_chapters(),
        "narratives": build_narratives(),
    }


def main() -> None:
    db = json.loads(DB_PATH.read_text(encoding="utf-8"))
    payload = build_payload(db)
    OUT_DATA_JS.parent.mkdir(parents=True, exist_ok=True)
    js = "window.FAMILY_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    OUT_DATA_JS.write_text(js, encoding="utf-8")

    # Relatório de cobertura de lugares
    unmatched = []
    for ind in db["individuals"]:
        for ev in ind.get("events", []):
            pl = (ev.get("place") or "").strip()
            if pl and not match_canonical_place(pl):
                unmatched.append(pl)
    print(
        f"Gerado {OUT_DATA_JS} ({len(js):,} bytes) | "
        f"{len(payload['people'])} pessoas, {len(payload['places'])} lugares, "
        f"{len(payload['artifacts'])} artefatos, {len(payload['stories'])} histórias, "
        f"{len(payload['all_events'])} eventos datados | lugares sem match: {len(set(unmatched))}"
    )
    if unmatched:
        print("Unmatched:", sorted(set(unmatched))[:10])


if __name__ == "__main__":
    main()
