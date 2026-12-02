# Sync Radar — Contexto do teste (Workflow + Tiers + Roster + UI/UX pt-BR)

## Problem Statement
8 alterações solicitadas pelo usuário:

1. **Track detail em PT-BR**: todas as informações da tela de detalhe da faixa precisam estar em português.
2. **License Quote em PT-BR e funcional**: tela da calculadora + fluxo de salvar a cotação. Territórios principais: Brasil, LATAM, Mundial (a lista completa segue aceita no backend: brasil, brasil-lusofonia, latam, mundial, regional-estadual, capital-unica, worldwide, etc).
3. **Workflow novo**: após escolher a faixa, o usuário escolhe se ela entra em um deal existente ou cria um novo deal (podendo também criar deal diretamente no Deal Pipeline). Só após preencher o deal é que aparecem as opções de License Quote + Pitch.
4. **License Quote salva como opção**: depois de ajustar as opções, um botão "Salvar como opção" grava a cotação no deal (pode salvar múltiplas). O deal detail mostra as opções salvas por faixa.
5. **Pitch com documentos executivos**: antes do e-mail, o usuário gera documentos executivos (one-pager da faixa + resumo do deal). Depois o e-mail de pitch referencia esses anexos.
6. **Tiers de preço**: `base_price_brl` reflete tiers (Classic BR, Hits atuais BR, Internacional). Mais realista.
7. **Preview de áudio**: player real tocando trecho de 15s começando no `peak_moment_sec`, usando bibliotecas de áudio grátis mapeadas por mood.
8. **Catálogo com casting STRITO Sony/Som Livre**: somente os 33 artistas listados pelo usuário (15 Sony BR + 13 Som Livre + 5 Sony Internacional). Ninguém mais.

## Arquivos relevantes
- Backend:
  - `/app/backend/gen_catalog.py` (reescrito, 33 artistas fixos, tiers de preço, preview_url)
  - `/app/backend/catalog.py` (gerado — 300 faixas)
  - `/app/backend/server.py` (novos endpoints: /api/deals, /api/deals/{id}, POST /api/deals, POST /api/deals/{id}/tracks, POST /api/deals/{id}/quotes, DELETE track/quote, /api/pitch-package, /api/pitch-package/{track_id}/onepager.pdf, /api/pitch-package/deal/{id}.pdf; license/quote agora aceita chaves EN e PT)

- Frontend:
  - `/app/frontend/app/track/[id].tsx` (reescrito em PT-BR + player AudioSnippet + CTA Adicionar ao Deal)
  - `/app/frontend/app/deal-picker/[trackId].tsx` (novo — pick deal existente ou criar novo)
  - `/app/frontend/app/new-deal.tsx` (novo — form criação)
  - `/app/frontend/app/deal/[id].tsx` (novo — detalhe de deal com opções salvas por faixa)
  - `/app/frontend/app/calculator/[id].tsx` (reescrito em PT-BR, R$, salvar como opção)
  - `/app/frontend/app/pitch/[id].tsx` (reescrito — 2 passos: docs executivos + e-mail)
  - `/app/frontend/app/(tabs)/briefings.tsx` (renomeado para "Deals" + botão "Novo Deal")
  - `/app/frontend/app/(tabs)/_layout.tsx` (label "Deals")
  - `/app/frontend/app/(tabs)/search.tsx` (suporta ?dealId= — direct-add ao deal)
  - `/app/frontend/src/api.ts` (tipos Deal/SavedQuote/PitchPackage + métodos)
  - `/app/frontend/src/components/AudioSnippet.tsx` (novo — expo-audio com snippet de 15s do peak)

## Credenciais / sem login
App não tem login. `/app/memory/test_credentials.md` está vazio por design.

## Pontos de atenção
- O catálogo é gerado estaticamente em Python; qualquer artista fora da lista é bug.
- Deals custom vivem no Mongo (coleção `deals`). Briefings estáticos (brf_###) seguem em memória.
- Faixas existentes nos briefings estáticos (ex: trk_010) fazem parte do catálogo recém-gerado.
