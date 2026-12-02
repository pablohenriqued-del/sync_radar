# Sync Radar — Test Context (7-item overhaul)

## User Problem Statement
Múltiplas mudanças solicitadas:
1. Remover bolinha vermelha do logo; dar mais destaque ao nome "Sync Radar" que à tagline
2. Mover Showcase + Docs + Clearance da Home para uma nova 5ª aba "Business"
3. App 100% em pt-BR, valores em R$ (BRL), catálogo com artistas reais Sony Music Brasil + Som Livre, preferindo faixas BR
4. Vibe Search deve mostrar faixas ranqueadas por % acurácia (desc) com motivo visível
5. Acurácia máxima = 80% (cap no backend)
6. Docs devem ter apenas Sony Music + Som Livre (sem Universal/Warner/BMG)
7. Refinar visual mantendo cores Sony

## Backend changes
- `/app/backend/catalog.py`: reescrito com 36 artistas reais Sony/Som Livre (Djavan, Anitta, IZA, Marília, Luan, Gusttavo, Thiaguinho, Alok, Melim, Ivete, Legião Urbana, etc.), preços em `base_price_brl` (R$), briefings com clientes BR (Ogilvy SP, AlmapBBDO, DM9, Africa, Globo, Suno) e status PT ("urgente", "em-negociação", "shortlist", "fechado")
- `/app/backend/server.py`: VibeMatch confidence hard-capped a 80%, prompt em PT com preferência BR, LicenseQuote em BRL, dashboard em `pipeline_value_brl`, pitch_email em PT
- `/app/backend/docs.py`: BRANDS reduzido a `sony` + `somlivre` apenas

## Frontend changes
- `/app/frontend/app/(tabs)/_layout.tsx`: 5 tabs (Radar, Vibe, Briefings, Trends, Business)
- `/app/frontend/app/(tabs)/business.tsx`: nova tela com 4 cards (Executive Showcase vermelho destaque, Business Case, Clearance Portal, Brand Studio)
- `/app/frontend/app/(tabs)/index.tsx`: removidos CTAs Showcase/Docs/Clearance; novo hero "Sync Radar" grande (72pt); "SONY MUSIC · SOM LIVRE" acima; valores em R$; textos em PT
- `/app/frontend/app/(tabs)/search.tsx`: nova UI de match com barra de acurácia + bloco "POR QUE COMBINA" destacando reasons; textos em PT; presets BR
- `/app/frontend/src/api.ts`: tipos atualizados (base_price_brl, budget_brl, pipeline_value_brl, status PT)
- `/app/frontend/src/components/StatusPill.tsx`: suporta tanto status PT novos quanto EN legados
- Bulk-replace USD→BRL em /briefing/[id], /briefings, /room/[code], /track/[id], /brands/[id]

## What to test
### Backend
- `GET /api/dashboard` → retorna `pipeline_value_brl` e `catalog_size: 36`
- `GET /api/tracks` → retorna 36 tracks, todos com artistas BR reais (verificar `trk_001` = Djavan/Oceano, `trk_005` = Anitta/Envolver, `trk_010` = Marília/Infiel, `trk_024` = Alok/Hear Me Now)
- `POST /api/vibe-search` com brief "pôr do sol brasileiro acústico" → retorna matches onde:
  - Todos os `confidence` são ≤ 80
  - Ordenação é decrescente por confidence
  - Cada match tem `reasons` (lista não-vazia, em português)
  - Summary em português
- `GET /api/briefings` → retorna briefings com `budget_brl` e status PT
- `GET /api/branding` → retorna apenas `sony` e `somlivre` (2 skins)

### Frontend
- Home (`/`) exibe:
  - "SONY MUSIC · SOM LIVRE" como eyebrow pequeno
  - "Sync Radar" em título gigante (destaque > tagline)
  - Pipeline em R$
  - Sem CTAs de Showcase, Docs ou Clearance
  - Tab "BUSINESS" visível no bottom nav
- Tab "Business" (`/(tabs)/business`) exibe os 4 cards (Showcase vermelho, Docs, Clearance, Brand Studio)
- `/(tabs)/search`: busca retorna cards com "X% ACURÁCIA" (≤80%), barra de progresso vermelha, "POR QUE COMBINA" com chips de motivo

## Testing credentials
Nenhum login necessário — app sem autenticação.
