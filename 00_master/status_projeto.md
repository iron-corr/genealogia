# Painel de Status do Projeto Genealógico — Famílias Corradi & Bustamante

**Última atualização:** 2026-12-23  
**Padrão metodológico:** Genealogical Proof Standard (GPS)  
**Fase atual:** **PROJETO CONCLUÍDO (FASES 1 A 4 FINALIZADAS E VALIDADAS)** — Todos os entregáveis mestres gerados e auditados (`RELATORIO_GENEALOGICO.md`, `visualizacao_arvore.html`, `arvore_mestra.ged`, `249` dossiês e guia final de diligências)

---

## 1. Métricas Finais Consolidadas (Fim da Fase 4)

| Indicador | Fase 1 | Fase 2 | Fase 2B | Fase 3 | Fase 4 (Final) | Observação |
|---|---:|---:|---:|---:|---:|---|
| Indivíduos cadastrados (`database.json` / `arvore_mestra.ged`) | 6 | 180 | 245 | 249 | **249** | `78` `[CONFIRMADO]`, `169` `[PROVÁVEL]`, `2` `[HIPÓTESE]`; gerações normalizadas de `0` a `-22` |
| Famílias estruturais (`FAM` no GEDCOM) | 0 | 93 | 125 | 127 | **127** | `39` `[CONFIRMADO]`, `88` `[PROVÁVEL]` — **100% dos ramos-âncora conectados!** |
| Hipóteses relacionais (`hypothesized_relations`) | 4 | 6 | 6 | 7 | **7** | `1` confirmada (`H005`), `3` `[PROVÁVEL]` (`H006`, `H009`, `H010`), `3` `[HIPÓTESE]` (`H004`, `H007`, `H008`) |
| Fontes catalogadas (`SOUR`) | 1 | 20 | 23 | 36 | **36** | `S001`–`S036` (inclui **Vapor *Tibet* `02/05/1888`**, **Acervo Dr. Bustamante `1933–1987`**, APM, SIAAPM, BNDigital e `Tombo.pt`) |
| Obras, PDFs e acervos familiares arquivados | 0 | 2 | 2 | 4 PDFs + 8 imgs | **4 PDFs + 8 imagens** | 2 livros genealógicos, 2 PDFs APM, 7 recortes *ITA VOX*/foto `1933` e manifesto Vapor *Tibet* `1888` |
| Arquivos de extração bruta consolidados | 0 | 3 | 4 | 8 | **8** | 100% transcritos e referenciados em `01_fontes_brutas/` |
| Dossiês individuais gerados (`03_dossies_individuais/`) | 6 | 180 | 245 | 249 | **249** | 100% sincronizados (0 órfãos, 0 ausentes) |
| Execuções registradas no `research_log.md` | 1 | 23 | 30 | 42 | **43** | `RL-000` a `RL-042` (incluindo buscas negativas e bloqueio CAPTCHA da BNDigital) |
| Conflitos documentais analisados (`conflicts`) | 0 | 8 | 10 | 12 | **12** | `5` resolvidos (incl. `C010`), `2` preferência primária (incl. `C012`), `5` abertos |

---

## 2. Entregáveis Finais da Fase 4

- [x] **FASE 1 — Setup e Linha de Base**
- [x] **FASE 2 — Varredura Retroativa + Adendo Gonzaga (`RL-023`) + Ponte Fase 2B (`RL-024`–`RL-029`)**
- [x] **FASE 3 — Enriquecimento Histórico e Contextual (`RL-030`–`RL-041`)**
- [x] **FASE 4 — Síntese e Visualização (`RL-042`)**
  - [x] [`00_master/arvore_mestra.ged`](arvore_mestra.ged) — GEDCOM 5.5.1 UTF-8 final validado (`249 INDI`, `127 FAM`, `36 SOUR`)
  - [x] [`RELATORIO_GENEALOGICO.md`](../RELATORIO_GENEALOGICO.md) — Relatório executivo narrativo completo por ramo familiar (`1364–2026`, 22 gerações)
  - [x] [`visualizacao_arvore.html`](../visualizacao_arvore.html) — Aplicação interativa offline gerada por [`scripts/build_visualization.py`](../scripts/build_visualization.py) a partir de `database.json`
  - [x] [`04_hipoteses_e_bloqueios/brick_walls.md`](../04_hipoteses_e_bloqueios/brick_walls.md) — Guia final priorizado de diligências cartorárias, presenciais e paleográficas
  - [x] Validação integral de conformidade executada com [`scripts/validate_repo.py`](../scripts/validate_repo.py) (exit `0`)


