# Sync Radar — Product Requirements Document

## Vision
**Sync Radar** is an AI-powered sync licensing marketplace for Sony Music's team.
It matches creative briefings from ad agencies, film studios, brands and games to the entire Sony catalog in seconds — a job that traditionally takes days of email + memory-based curation. It also handles the auto-cut, rights clearance, price calculation and deal pipeline in one place.

## Users
- Sony Music's sync licensing team (primary)
- Partner agencies with guest access (v2)

## Core Features (MVP shipped)
1. **Vibe Search (AI)** — natural-language creative brief → Claude Sonnet 4.6 ranks tracks with justification chips and a peak-moment hook second.
2. **Radar Home** — pipeline KPIs, "heating up on TikTok" carousel, hot briefings feed.
3. **Track Detail** — full metadata, waveform preview scrubbing, auto-cut 15s/30s/60s pills, rights & sample clearance card, cultural signal (TikTok/Reels/Shorts scores).
4. **License Calculator** — territory × media × duration × exclusivity multipliers → real-time low/mid/high USD quote with sticky glass "Finalize deal" footer.
5. **Briefings Feed** — deal pipeline with status filters (urgent / in-negotiation / shortlisted / closed-won), budget, media, territory, term.
6. **Trends Radar** — full ranked list of what is currently exploding on short-form video.

## Design
- **6 Glass / Luxe DARK** personality with Sony Signal Red `#D91627` accent, glassmorphism, cinematic hero imagery, tight utility typography.
- Bottom tab nav (4 tabs). Sticky glass footers on Track Detail + Calculator.
- Full dark theme, no logins.

## Stack
- **Frontend**: Expo Router (React Native), react-native-safe-area-context, expo-blur, expo-linear-gradient, expo-image, expo-haptics, lucide-react-native, @tanstack/react-query.
- **Backend**: FastAPI + emergentintegrations (Claude Sonnet 4.6 via EMERGENT_LLM_KEY). MongoDB present but not required for MVP (data seeded in `catalog.py`).

## Data
- **100 Sony catalog tracks** spanning genres (city pop, hyperpop, latin funk, DnB, k-pop, cinematic, etc.), eras (1972-2024) and territories.
- **16 brand categories** with track counts: automotive (28), tech (16), luxury (26), fashion (35), beauty (20), sports (15), food-beverage (19), travel (22), banking (11), telecom-streaming (17), gaming (20), film-trailer (22), family-kids (17), sustainability (11), retail (14), pharma-health (7).
- 6 seeded briefings across A24, Nike, Apple, HBO Max, Wieden+Kennedy Tokyo, Ogilvy São Paulo.
- **Vibe Search AI now considers brand_categories** — briefs like "Nike sneaker drop" pull tracks explicitly tagged `sports` + `fashion`.

## What is NOT in the MVP
- Real audio playback (waveform is animated visual scrubbing; needs a real preview URL + expo-audio in v2).
- Real trend feed (currently seeded scores).
- Client guest portal + watermarked share links.
- Persistent briefings (they are read-only for now).
