# Arquivo Histórico Familiar — Famílias Corradi & Bustamante

> 🌐 **Site da família:** https://iron-corr.github.io/genealogia/  
> Feito por **Luca Bustamante Corradi**.

Repositório auditável de pesquisa genealógica estruturado segundo o **Genealogical Proof Standard (GPS)**, voltado à reconstrução documental das linhagens **Corradi**, **Bustamante** e ramos associados (**Nogueira**, **Mattos**, **Oliveira**) entre Minas Gerais (Itaúna, Itabirito, Belo Horizonte) e o norte da Itália (Rovereto/Trento e Verona/Vêneto), além de eventuais troncos ibéricos.

## Estrutura do Repositório

```text
genealogia/
├── 00_master/
│   ├── arvore_mestra.ged          # GEDCOM 5.5.1 gerado e validado a partir do database.json
│   ├── database.json              # Base estruturada (pessoas, famílias, hipóteses, eventos, fontes)
│   └── status_projeto.md          # Painel executivo de progresso, métricas e próximas fases
├── 01_fontes_brutas/
│   ├── certidoes_e_registros/     # Transcrições, links permanentes, metadados de cartórios/igrejas
│   ├── jornais_e_diarios/         # Recortes da Hemeroteca Digital, IOF-MG, DOU
│   └── imigracao_e_arquivos/      # Listas de bordo, passaportes, SIAAPM, SIAN, Antenati/Trentino
├── 02_logs_de_pesquisa/
│   └── research_log.md            # Log cronológico de TODAS as buscas (positivas e negativas)
├── 03_dossies_individuais/        # Um dossiê .md por indivíduo mapeado
├── 04_hipoteses_e_bloqueios/
│   ├── brick_walls.md             # Muros genealógicos, homônimos e conflitos documentais
│   └── perguntas_para_familia.md  # Checklist de validações junto a parentes vivos
├── scripts/
│   ├── sync_gedcom.py             # Gera 00_master/arvore_mestra.ged a partir de 00_master/database.json
│   └── validate_repo.py           # Valida consistência JSON, GEDCOM 5.5.1 e integridade dos dossiês
└── seed_data.md                   # Dados iniciais fornecidos pela família e template de expansão
```

## Classificação de Evidências (GPS)

- **`[CONFIRMADO]`** — Corroborado por fonte primária verificável ou múltiplas fontes independentes (ou fato base fornecido diretamente pelo pesquisador sobre a geração inicial, com origem explicitada).
- **`[PROVÁVEL]`** — Forte evidência indireta ou fonte secundária confiável, pendente de confirmação por assento/certidão primária.
- **`[HIPÓTESE]`** — Pista promissora, inferência onomástica, homônimo ou árvore colaborativa sem fonte primária anexada. **Nunca** é promovida a vínculo estrutural no GEDCOM mestre até confirmação.

## Comandos Úteis

```bash
# Regenerar 00_master/arvore_mestra.ged a partir de 00_master/database.json
python3 scripts/sync_gedcom.py

# Validar integridade estrutural do banco, GEDCOM 5.5.1 e dossiês
python3 scripts/validate_repo.py
```
