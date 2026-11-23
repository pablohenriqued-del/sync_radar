# Sync Radar — Test Context

## User Problem Statement
User requested a downloadable PPTX presentation explaining all app features, in Portuguese, showing all the screens. The PPTX must be downloadable from the Showcase screen in the app.

## What was implemented
1. **Backend endpoint** `/api/showcase.pptx`:
   - Serves `/app/backend/static/sync_radar_showcase.pptx` (2.9MB, 20 slides)
   - Content-Type: application/vnd.openxmlformats-officedocument.presentationml.presentation
   - Content-Disposition: attachment; filename="sync-radar-showcase.pptx"
   - Returns HTTP 200

2. **PPTX file** generated via `python-pptx` (`/app/showcase/build_pptx.py`):
   - 20 slides in Portuguese covering Opening, Radar Home, Trend Radar, Brand Match, Vibe Search (3 slides), Track Detail, Calculator, Clearance, Briefings (2), Deal Rooms, Pitch Email AI, Docs, SVG Charts (2), Brand Studio (2), Closing
   - Each slide: dark background + Sony-red bloom + screenshot on left + red eyebrow + title + bullets on right

3. **Frontend showcase screen** (`/app/frontend/app/showcase.tsx`):
   - "Baixar apresentação (PPTX)" button (testID `download-pptx`) between the video and the play controls
   - On web: triggers browser download via `<a download>` anchor
   - On native: uses `expo-file-system/legacy` downloadAsync + `expo-sharing` to share
   - Shows loading state while downloading

## Testing required
- Backend: GET /api/showcase.pptx returns 200, correct MIME, non-zero size
- Frontend: /showcase screen loads, shows the red "Baixar apresentação (PPTX)" button, clicking it (on web) triggers a download of a .pptx file
