# Sync Radar — Contexto do teste (Iteração 10)

## Problem Statement
10 alterações solicitadas:
1. Remover Deal Room compartilhável (feature + endpoints frontend) — pitch só por email.
2. One-pager mais detalhado com breakdown de fee; revisar numerosos (pricing tiers upward).
3. Novo PPTX deck de pitch, download junto one-pager + resumo; os 3 docs persistidos e regeneráveis.
4. Kanban board drag-and-drop (4 colunas: urgente/em-negociação/shortlist/fechado).
5. (Áudio Sony real — fora deste teste; mantemos SoundHelix).
6. Edit deal (todos os campos + status + deadline).
7. Preview images — expandir pool (de 25 para ~75 unsplash URLs, consistência por artista).
8. Vibe Search: botão de voltar (backBtn no header quando dealId presente).
9. Remover Market Opportunity + Pricing & Plans do listagem de Docs.
10. Atualizar specs técnica e comercial: Jan 2027 start, AWS Sony, business rules.

## Backend endpoints novos / alterados a validar
- POST /api/deals aceita `deadline` (ISO YYYY-MM-DD)
- PATCH /api/deals/{id} atualiza client/project/brief/budget_brl/territory/media/duration_months/exclusivity/status/deadline. Só funciona em deal custom (400 em brf_*).
- GET /api/deals/{id} retorna os novos campos `deadline`, `generated_docs`, `updated_at`.
- GET /api/deals/{id}/docs retorna lista de packages gerados.
- GET /api/pitch-package/deal/{deal_id}.pptx retorna binário PPTX válido (MIME openxml + assinatura PK).
- GET /api/pitch-package/{track_id}/onepager.pdf?deal_id=XYZ retorna PDF contendo bloco "CÁLCULO DO FEE" com a tabela de multiplicadores (território/mídia/prazo/exclusividade).
- POST /api/pitch-package retorna 3 documentos quando deal_id é passado (`onepager`, `deal_brief`, `pitch_deck`). Também persiste `generated_docs` no deal custom. Re-gerar para a mesma faixa substitui o pacote antigo (mesmo track_id); não afeta pacotes de outras faixas do mesmo deal.
- GET /api/docs retorna apenas 2 docs: `tecnica` e `comercial` (não mais `mercado`/`precos`).
- Tracks tem agora base_price_brl mais alto. Faixas verificáveis:
  - international ∈ [472000, 1158000]
  - classic-br ∈ [297000, 657000]
  - hits-br ∈ [192000, 488000]

## Files of reference
- /app/backend/server.py
- /app/backend/gen_catalog.py
- /app/backend/catalog.py
- /app/backend/docs.py

## Credenciais / sem login
App não tem login. test_credentials.md vazio por design.
