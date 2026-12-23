#!/usr/bin/env python3
"""
Gera 00_master/arvore_mestra.ged (GEDCOM 5.5.1, UTF-8) a partir de 00_master/database.json.

Regra de rigor (Genealogical Proof Standard):
- Apenas vínculos presentes em `families` (com status CONFIRMADO ou PROVAVEL) viram
  registros estruturais `FAM` / `FAMS` / `FAMC`.
- Relações em `hypothesized_relations` (status HIPOTESE) NUNCA são promovidas a
  vínculos estruturais na árvore GEDCOM; ficam registradas apenas como notas analíticas
  marcadas com [HIPÓTESE].
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MAX_LINE_BYTES = 240  # Margem segura abaixo do limite de 255 bytes da spec GEDCOM 5.5.1

ALLOWED_GEDCOM_FAM_STATUSES = {"CONFIRMADO", "PROVAVEL"}

STATUS_DISPLAY = {
    "CONFIRMADO": "[CONFIRMADO]",
    "PROVAVEL": "[PROVÁVEL]",
    "HIPOTESE": "[HIPÓTESE]",
}


def wrap_gedcom_text(level: int, tag: str, text: str) -> list[str]:
    """Formata um campo textual GEDCOM respeitando limite de bytes UTF-8 com CONT/CONC."""
    lines: list[str] = []
    paragraphs = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    for p_idx, paragraph in enumerate(paragraphs):
        cur_tag = tag if p_idx == 0 else "CONT"
        cur_level = level if p_idx == 0 else level + 1

        if not paragraph:
            lines.append(f"{cur_level} {cur_tag}")
            continue

        remaining = paragraph
        first_chunk = True
        while remaining:
            use_level = cur_level if first_chunk else level + 1
            use_tag = cur_tag if first_chunk else "CONC"
            prefix = f"{use_level} {use_tag} "
            budget = MAX_LINE_BYTES - len(prefix.encode("utf-8"))

            # Corta de forma segura em fronteira de caractere UTF-8 (e preferindo espaço)
            encoded = remaining.encode("utf-8")
            if len(encoded) <= budget:
                lines.append(prefix + remaining)
                remaining = ""
            else:
                chunk_chars = 0
                acc_bytes = 0
                for ch in remaining:
                    ch_len = len(ch.encode("utf-8"))
                    if acc_bytes + ch_len > budget:
                        break
                    acc_bytes += ch_len
                    chunk_chars += 1

                # Tenta recuar até um espaço para evitar quebrar palavras no meio
                candidate = remaining[:chunk_chars]
                last_space = candidate.rfind(" ")
                if last_space > max(10, chunk_chars // 2):
                    # Mantém o espaço no final da linha atual (padrão seguro para CONC)
                    split_at = last_space + 1
                else:
                    split_at = chunk_chars

                lines.append(prefix + remaining[:split_at])
                remaining = remaining[split_at:]

            first_chunk = False

    return lines


def build_gedcom(db: dict[str, Any]) -> str:
    """Converte o dicionário carregado de database.json em texto GEDCOM 5.5.1."""
    now_utc = datetime.now(timezone.utc)
    ged_date = now_utc.strftime("%d %b %Y").upper()
    ged_time = now_utc.strftime("%H:%M:%S")

    lines: list[str] = [
        "0 HEAD",
        "1 SOUR GENEALOGIA_CORRADI_BUSTAMANTE",
        "2 NAME Projeto Genealógico Corradi & Bustamante (GPS)",
        f"2 VERS {db.get('metadata', {}).get('schema_version', '1.0.0')}",
        "1 DEST ANY",
        f"1 DATE {ged_date}",
        f"2 TIME {ged_time}",
        "1 SUBM @SUBM1@",
        "1 FILE arvore_mestra.ged",
        "1 GEDC",
        "2 VERS 5.5.1",
        "2 FORM LINEAGE-LINKED",
        "1 CHAR UTF-8",
        "1 LANG Portuguese",
        "0 @SUBM1@ SUBM",
        "1 NAME Equipe de Investigação Genealógica Corradi & Bustamante",
    ]

    # Mapas de vínculos estruturais válidos (apenas families confirmadas ou prováveis)
    valid_families: list[dict[str, Any]] = []
    fams_by_indi: dict[str, list[str]] = {}
    famc_by_indi: dict[str, list[str]] = {}

    for fam in db.get("families", []):
        if fam.get("status") not in ALLOWED_GEDCOM_FAM_STATUSES:
            continue
        valid_families.append(fam)
        fam_id = fam["id"]
        for partner_key in ("husband_id", "wife_id"):
            pid = fam.get(partner_key)
            if pid:
                fams_by_indi.setdefault(pid, []).append(fam_id)
        for cid in fam.get("children_ids", []):
            famc_by_indi.setdefault(cid, []).append(fam_id)

    # Registros individuais (INDI)
    for indi in db.get("individuals", []):
        iid = indi["id"]
        lines.append(f"0 @{iid}@ INDI")
        lines.append(f"1 NAME {indi['gedcom_name']}")
        if indi.get("given_names"):
            lines.append(f"2 GIVN {indi['given_names']}")
        if indi.get("surname"):
            lines.append(f"2 SURN {indi['surname']}")
        if indi.get("suffix"):
            lines.append(f"2 NSFX {indi['suffix']}")

        sex = indi.get("sex")
        if sex in {"M", "F", "U"}:
            lines.append(f"1 SEX {sex}")

        for ev in indi.get("events", []):
            ev_type = ev["type"]
            lines.append(f"1 {ev_type}")
            if ev.get("date_gedcom"):
                lines.append(f"2 DATE {ev['date_gedcom']}")
            if ev.get("place"):
                lines.extend(wrap_gedcom_text(2, "PLAC", ev["place"]))
            desc_parts = []
            st = STATUS_DISPLAY.get(ev.get("status", ""), "")
            if st:
                desc_parts.append(st)
            if ev.get("description"):
                desc_parts.append(ev["description"])
            if desc_parts:
                lines.extend(wrap_gedcom_text(2, "NOTE", " ".join(desc_parts)))
            for sid in ev.get("source_ids", []):
                lines.append(f"2 SOUR @{sid}@")

        for fam_id in fams_by_indi.get(iid, []):
            lines.append(f"1 FAMS @{fam_id}@")
        for fam_id in famc_by_indi.get(iid, []):
            lines.append(f"1 FAMC @{fam_id}@")

        for note in indi.get("notes", []):
            prefix = STATUS_DISPLAY.get(note.get("status", ""), "")
            full_note = f"{prefix} {note['text']}".strip()
            lines.extend(wrap_gedcom_text(1, "NOTE", full_note))

        for sid in indi.get("source_ids", []):
            lines.append(f"1 SOUR @{sid}@")

    # Registros familiares (FAM)
    for fam in valid_families:
        fid = fam["id"]
        lines.append(f"0 @{fid}@ FAM")
        if fam.get("husband_id"):
            lines.append(f"1 HUSB @{fam['husband_id']}@")
        if fam.get("wife_id"):
            lines.append(f"1 WIFE @{fam['wife_id']}@")
        for cid in fam.get("children_ids", []):
            lines.append(f"1 CHIL @{cid}@")
        for ev in fam.get("events", []):
            ev_type = ev["type"]
            lines.append(f"1 {ev_type}")
            if ev.get("date_gedcom"):
                lines.append(f"2 DATE {ev['date_gedcom']}")
            if ev.get("place"):
                lines.extend(wrap_gedcom_text(2, "PLAC", ev["place"]))
            for sid in ev.get("source_ids", []):
                lines.append(f"2 SOUR @{sid}@")
        st = STATUS_DISPLAY.get(fam.get("status", ""), "")
        if st:
            lines.extend(wrap_gedcom_text(1, "NOTE", f"{st} Vínculo familiar validado no banco mestre."))
        for sid in fam.get("source_ids", []):
            lines.append(f"1 SOUR @{sid}@")

    # Registros de fontes (SOUR)
    for src in db.get("sources", []):
        sid = src["id"]
        lines.append(f"0 @{sid}@ SOUR")
        if src.get("title"):
            lines.extend(wrap_gedcom_text(1, "TITL", src["title"]))
        if src.get("author"):
            lines.extend(wrap_gedcom_text(1, "AUTH", src["author"]))
        if src.get("repository"):
            lines.extend(wrap_gedcom_text(1, "PUBL", src["repository"]))
        if src.get("citation"):
            lines.extend(wrap_gedcom_text(1, "TEXT", src["citation"]))
        if src.get("url"):
            lines.extend(wrap_gedcom_text(1, "NOTE", f"URL: {src['url']}"))
        if src.get("notes"):
            lines.extend(wrap_gedcom_text(1, "NOTE", src["notes"]))

    lines.append("0 TRLR")
    return "\n".join(lines) + "\n"


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Gera arvore_mestra.ged a partir de database.json")
    parser.add_argument(
        "--db",
        type=Path,
        default=repo_root / "00_master" / "database.json",
        help="Caminho para database.json",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=repo_root / "00_master" / "arvore_mestra.ged",
        help="Caminho de saída para arvore_mestra.ged",
    )
    args = parser.parse_args()

    db = json.loads(args.db.read_text(encoding="utf-8"))
    gedcom_text = build_gedcom(db)
    args.out.write_text(gedcom_text, encoding="utf-8")
    print(
        f"GEDCOM gerado com sucesso em {args.out} "
        f"({len(db.get('individuals', []))} INDI, "
        f"{sum(1 for f in db.get('families', []) if f.get('status') in ALLOWED_GEDCOM_FAM_STATUSES)} FAM, "
        f"{len(db.get('sources', []))} SOUR)."
    )


if __name__ == "__main__":
    main()
