# Sync Radar — Product Requirements Document

## Vision
**Sync Radar** is an AI-powered sync licensing marketplace for Sony Music's team.
It matches creative briefings from ad agencies, film studios, brands and games to the entire Sony catalog in seconds — a job that traditionally takes days of email + memory-based curation.

## Core Features (shipped)
1. **Vibe Search (AI)** — natural-language brief → Claude Sonnet 4.6 ranks tracks with justification chips and brand-aware reasoning.
2. **Radar Home** — pipeline KPIs, "heating up on TikTok" carousel, hot briefings feed, "Business case" doc entry.
3. **Browse by Industry (16 brand categories)** — every track tagged; multi-brand combine filter (e.g., automotive + luxury → 5 tracks).
4. **Track Detail** — waveform preview scrubbing, auto-cut 15s/30s/60s pills, rights & sample clearance card, cultural signal.
5. **License Calculator** — territory × media × duration × exclusivity → real-time low/mid/high USD quote.
6. **Auto Pitch Email (AI)** — one tap → Claude writes a ready-to-send agency email in ~8s (copy + share).
7. **Deal Rooms** — create shareable link with shortlisted tracks + quotes; agency votes up/down; audit trail in Mongo.
8. **Briefings Feed** — deal pipeline with status filters.
9. **Trends Radar** — full ranked list of trending catalog.
10. **In-app Business Case Docs** — 4 docs (Technical, Commercial, Market Opportunity, Pricing & Plans) rendered as in-app HTML, downloadable as PDF (WeasyPrint) or PPTX (python-pptx).
11. **Brand Studio** — user creates custom brand skin (name + hex color + cover image); persists in Mongo and instantly re-brands every generated doc (HTML/PDF/PPTX).
12. **SVG Charts in Docs** — every ROI/OPEX/KPI/pipeline table is auto-detected and rendered as a brand-tinted SVG bar or area chart above the table (renders in-app WebView, WeasyPrint PDF, and printable). 36+ charts across the 4 specs.

## Design
- **6 Glass / Luxe DARK** personality with Sony Signal Red `#D91627` accent.
- Bottom tab nav (Radar / Vibe / Briefings / Trends). Deep-linked shareable Deal Room + Docs.
- Full dark theme, no logins for MVP.

## Stack
- **Frontend**: Expo Router, react-native-safe-area-context, expo-blur, expo-linear-gradient, expo-image, expo-haptics, expo-clipboard, react-native-webview, lucide-react-native, @tanstack/react-query.
- **Backend**: FastAPI + emergentintegrations (Claude Sonnet 4.6). MongoDB for deal rooms.
- **Docs**: markdown → HTML (custom Sony-branded CSS) → PDF via WeasyPrint · PPTX via python-pptx (14 slides / doc).

## Data
- **100 Sony catalog tracks** across genres (city pop, hyperpop, latin funk, DnB, k-pop, cinematic, etc.) and eras (1972-2024).
- **16 brand categories** with track counts: automotive (28), tech (16), luxury (26), fashion (35), beauty (20), sports (15), food-beverage (19), travel (22), banking (11), telecom-streaming (17), gaming (20), film-trailer (22), family-kids (17), sustainability (11), retail (14), pharma-health (7).
- 6 seeded briefings across A24, Nike, Apple, HBO Max, Wieden+Kennedy Tokyo, Ogilvy São Paulo.

## What is NOT in the MVP
- Real audio playback (waveform is animated visual; needs a real preview URL + expo-audio in v2).
- Real trend feed (currently seeded scores).
- Auth (Okta SSO planned for v1).

## Dec 2026 — Workflow pt-BR (Deals First) + Roster estrito + Tiers + Áudio real
- **Novo workflow**: Faixa → Deal Picker (deal existente ou novo) → Deal Detail. Só então aparecem CTAs License Quote + Pitch por faixa, sempre no contexto de um deal.
- **License Quote**: territórios Brasil/Lusofonia/LATAM/Mundial (+ 9 mídias, 5 prazos, 3 exclusividades) em pt-BR, com botão "Salvar como opção" que persiste no deal — suporta múltiplas opções por faixa (Opção 1, 2, 3…).
- **Pitch 2 passos**: Primeiro gera documentos executivos (One-pager da faixa em PDF + Resumo do deal em PDF). Depois o e-mail IA faz referência aos anexos.
- **Deals pipeline persistente**: coleção `deals` no Mongo. Endpoints POST/GET/DELETE em `/api/deals/*`.
- **Catálogo**: 300 faixas, restrito ao roster real de 33 artistas:
  - Sony Music BR (15): Luan Santana, Ludmilla, Pedro Sampaio, Zaynara, Raphaela Santos, Panda, Capital Inicial, Gusttavo Lima, Zé Vaqueiro, Roberto Carlos, Dennis DJ, Luísa Sonza, Marina Sena, Baco Exu do Blues, Pabllo Vittar.
  - Som Livre (13): Luan Pereira, Marília Mendonça, Dilsinho, Zé Neto & Cristiano, Jota.pê, Djavan, Melly, Bruna Black, Ayla & Julio Cesar, Silva, Maiara & Maraisa, Israel & Rodolffo, Menos É Mais.
  - Sony International (5): Adele, Beyoncé, Harry Styles, The Weeknd, Shakira.
- **Tiers de preço**: classic-br R$180-280k, hits-br R$120-220k, international R$380-750k.
- **Áudio real**: `AudioSnippet` com `expo-audio`; trecho de 15s começando no `peak_moment_sec`; biblioteca mapeia 16 moods → sample SoundHelix estável.

## Dez 2026 — Iteração 10: Kanban DnD + Pitch Deck + Edit + Specs AWS Sony

**Mudanças grandes:**
- **Kanban board** na aba Deals (4 colunas: Urgentes, Em negociação, Shortlist, Fechados). Drag-and-drop (long-press) para reordenar dentro da coluna via `react-native-draggable-flatlist`. Mover entre colunas via menu "Mover" no card. Deadline destacado em vermelho quando ≤ 7 dias.
- **Edit Deal** (`/edit-deal/[id]`): editar todos os campos incluindo status e deadline. PATCH /api/deals/{id} com validação de status, deadline e duração.
- **Deadline de entrega** no deal: campo opcional AAAA-MM-DD, visível no deal detail e nos cards do Kanban.
- **Pitch Deck PPTX** (`/api/pitch-package/deal/{id}.pptx`): deck 16:9 marca Sony, capa + briefing + 1 slide por faixa com ficha + fee calculado + próximos passos.
- **One-pager PDF detalhado** com breakdown do fee (base × território × mídia × prazo × exclusividade = resultado + faixa low/high).
- **3 documentos persistidos** no deal (`generated_docs`): one-pager, resumo, deck PPTX. Re-gerar substitui a versão anterior da mesma faixa. Deal detail lista todos os pacotes com botão Baixar.

**Preços atualizados (faixa realista BR):**
- `international`: R$ 480k – 1,15M
- `classic-br`: R$ 300k – 650k
- `hits-br`: R$ 200k – 480k
- `mid`: R$ 120k – 240k

**Removido:**
- Deal Room compartilhável (feature, telas, endpoints frontend).
- Docs de Market Opportunity e Pricing & Plans (filtrados do /api/docs).
- `briefing/[id].tsx` e `room/[code].tsx` (rotas deletadas).

**Visual:**
- Pool de 75 artwork URLs (vs 25 anterior), consistência por artista (3 covers por artista, deterministicas).

**Docs atualizados (jan 2027 + AWS Sony):**
- `spec_tecnica.md`: arquitetura dentro do perímetro AWS Sony (ECS Fargate · DocumentDB · Bedrock · S3 · CloudFront · SQS/Lambda), business rules completas (match %, tiers, multiplicadores de cotação, workflow do deal, kanban, documentos), cronograma Jan-Jun 2027, CAPEX R$ 1,053M.
- `spec_comercial.md`: início Jan 2027, go-live Jun 2027, receita incremental projetada R$ 3,48M em 2027 e R$ 7,20M em 2028, payback 4,1 meses após go-live.
