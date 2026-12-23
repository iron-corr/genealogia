#!/usr/bin/env python3
"""
Validador de integridade do repositório genealógico (GPS + GEDCOM 5.5.1).

Verifica:
1. Presença da arquitetura obrigatória de pastas e arquivos mestres.
2. Validade estrutural e referencial de 00_master/database.json.
3. Existência de todos os dossiês referenciados por indivíduos.
4. Conformidade básica do arquivo 00_master/arvore_mestra.ged (HEAD/TRLR, UTF-8,
   limite de 255 bytes por linha, ponteiros @ID@ válidos e sincronia com database.json).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

VALID_STATUSES = {"CONFIRMADO", "PROVAVEL", "HIPOTESE"}

REQUIRED_PATHS = [
    "00_master/arvore_mestra.ged",
    "00_master/database.json",
    "00_master/status_projeto.md",
    "01_fontes_brutas/certidoes_e_registros",
    "01_fontes_brutas/jornais_e_diarios",
    "01_fontes_brutas/imigracao_e_arquivos",
    "02_logs_de_pesquisa/research_log.md",
    "03_dossies_individuais",
    "04_hipoteses_e_bloqueios/brick_walls.md",
    "04_hipoteses_e_bloqueios/perguntas_para_familia.md",
    "scripts/sync_gedcom.py",
    "scripts/validate_repo.py",
]

GEDCOM_LINE_RE = re.compile(r"^(\d+) (?:(@[^@]+@) )?([A-Z0-9_]+)(?: (.*))?$")
XREF_VALUE_RE = re.compile(r"^@([^@]+)@$")


def validate_repo(repo_root: Path) -> list[str]:
    errors: list[str] = []

    # 1. Estrutura obrigatória
    for rel in REQUIRED_PATHS:
        if not (repo_root / rel).exists():
            errors.append(f"[ESTRUTURA] Caminho obrigatório ausente: {rel}")

    db_path = repo_root / "00_master/database.json"
    ged_path = repo_root / "00_master/arvore_mestra.ged"
    if not db_path.exists():
        return errors

    # 2. Validação do JSON
    try:
        db = json.loads(db_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"[JSON] Erro de sintaxe em database.json: {exc}")
        return errors

    source_ids: set[str] = set()
    for src in db.get("sources", []):
        sid = src.get("id")
        if not sid:
            errors.append("[JSON] Fonte sem campo 'id'.")
        elif sid in source_ids:
            errors.append(f"[JSON] ID de fonte duplicado: {sid}")
        else:
            source_ids.add(sid)

    indi_ids: set[str] = set()
    for indi in db.get("individuals", []):
        iid = indi.get("id")
        if not iid:
            errors.append("[JSON] Indivíduo sem campo 'id'.")
            continue
        if iid in indi_ids:
            errors.append(f"[JSON] ID de indivíduo duplicado: {iid}")
        indi_ids.add(iid)

        if indi.get("status") not in VALID_STATUSES:
            errors.append(f"[JSON] Indivíduo {iid} com status inválido: {indi.get('status')}")

        dossier = indi.get("dossier_path")
        if not dossier or not (repo_root / dossier).is_file():
            errors.append(f"[DOSSIÊ] Arquivo ausente para {iid}: {dossier}")

        for sid in indi.get("source_ids", []):
            if sid not in source_ids:
                errors.append(f"[REF] Indivíduo {iid} referencia fonte inexistente: {sid}")

        for ev in indi.get("events", []):
            if ev.get("status") not in VALID_STATUSES:
                errors.append(f"[JSON] Evento {ev.get('id')} de {iid} com status inválido: {ev.get('status')}")
            if not ev.get("source_ids"):
                errors.append(f"[GPS] Evento {ev.get('id')} de {iid} sem citação de fonte!")
            for sid in ev.get("source_ids", []):
                if sid not in source_ids:
                    errors.append(f"[REF] Evento {ev.get('id')} referencia fonte inexistente: {sid}")

        for note in indi.get("notes", []):
            if note.get("status") not in VALID_STATUSES:
                errors.append(f"[JSON] Nota em {iid} com status inválido: {note.get('status')}")

    fam_ids: set[str] = set()
    for fam in db.get("families", []):
        fid = fam.get("id")
        if not fid or fid in fam_ids:
            errors.append(f"[JSON] ID de família ausente ou duplicado: {fid}")
            continue
        fam_ids.add(fid)
        if fam.get("status") not in VALID_STATUSES:
            errors.append(f"[JSON] Família {fid} com status inválido: {fam.get('status')}")
        for ref_key in ("husband_id", "wife_id"):
            ref = fam.get(ref_key)
            if ref and ref not in indi_ids:
                errors.append(f"[REF] Família {fid}.{ref_key} referencia indivíduo inexistente: {ref}")
        for cid in fam.get("children_ids", []):
            if cid not in indi_ids:
                errors.append(f"[REF] Família {fid} referencia filho inexistente: {cid}")

    for hyp in db.get("hypothesized_relations", []):
        hid = hyp.get("id", "<sem-id>")
        if hyp.get("status") not in VALID_STATUSES:
            errors.append(f"[JSON] Hipótese {hid} com status inválido: {hyp.get('status')}")
        for key in ("husband_id", "wife_id"):
            ref = hyp.get(key)
            if ref and ref not in indi_ids:
                errors.append(f"[REF] Hipótese {hid}.{key} referencia indivíduo inexistente: {ref}")
        for list_key in ("children_ids", "individual_ids"):
            for ref in hyp.get(list_key, []):
                if ref not in indi_ids:
                    errors.append(f"[REF] Hipótese {hid}.{list_key} referencia indivíduo inexistente: {ref}")

    # 3. Validação do GEDCOM 5.5.1
    if ged_path.exists():
        raw_lines = ged_path.read_text(encoding="utf-8").splitlines()
        if not raw_lines or raw_lines[0] != "0 HEAD":
            errors.append("[GEDCOM] Arquivo não inicia com '0 HEAD'.")
        if not raw_lines or raw_lines[-1] != "0 TRLR":
            errors.append("[GEDCOM] Arquivo não termina com '0 TRLR'.")

        defined_xrefs: set[str] = set()
        referenced_xrefs: set[str] = set()
        ged_indi_ids: set[str] = set()
        prev_level = -1

        for idx, line in enumerate(raw_lines, start=1):
            byte_len = len(line.encode("utf-8"))
            if byte_len > 255:
                errors.append(f"[GEDCOM] Linha {idx} excede 255 bytes ({byte_len} bytes).")
            m = GEDCOM_LINE_RE.match(line)
            if not m:
                errors.append(f"[GEDCOM] Sintaxe inválida na linha {idx}: {line}")
                continue
            level = int(m.group(1))
            xref = m.group(2)
            tag = m.group(3)
            value = m.group(4)

            if level > prev_level + 1 and prev_level != -1:
                errors.append(f"[GEDCOM] Salto inválido de nível na linha {idx} ({prev_level} -> {level}).")
            prev_level = level

            if xref:
                clean_xref = xref.strip("@")
                if clean_xref in defined_xrefs:
                    errors.append(f"[GEDCOM] XREF duplicado na linha {idx}: {xref}")
                defined_xrefs.add(clean_xref)
                if tag == "INDI":
                    ged_indi_ids.add(clean_xref)

            if value:
                vm = XREF_VALUE_RE.match(value.strip())
                if vm:
                    referenced_xrefs.add(vm.group(1))

        missing_xrefs = referenced_xrefs - defined_xrefs
        if missing_xrefs:
            errors.append(f"[GEDCOM] Ponteiros referenciados sem definição: {sorted(missing_xrefs)}")

        if ged_indi_ids != indi_ids:
            errors.append(
                f"[SINCRONIA] Indivíduos no GEDCOM ({sorted(ged_indi_ids)}) diferem do database.json ({sorted(indi_ids)})."
            )

    return errors


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    errors = validate_repo(repo_root)
    if errors:
        print("FALHA NA VALIDAÇÃO DO REPOSITÓRIO:", file=sys.stderr)
        for err in errors:
            print(f" - {err}", file=sys.stderr)
        sys.exit(1)

    db = json.loads((repo_root / "00_master/database.json").read_text(encoding="utf-8"))
    print(
        "OK — Repositório íntegro e conforme ao GPS/GEDCOM 5.5.1 | "
        f"Indivíduos: {len(db['individuals'])} | "
        f"Famílias confirmadas: {len(db['families'])} | "
        f"Hipóteses: {len(db['hypothesized_relations'])} | "
        f"Fontes: {len(db['sources'])}"
    )


if __name__ == "__main__":
    main()
