# Progress

## Done

- [x] Initialize project
- [x] [2025-07-14] Create Next.js API proxy routes for ANBIMA Flask API (publications, sheets, sheet data, analysis endpoints)
- [x] [2025-07-14] Create `nextjs/.env.local` with `ANBIMA_API_BASE=http://127.0.0.1:8000`

## Doing

- [ ] Current task

## Done (continued)

- [x] [2025-07-14] Build Watchlist feature: lib/watchlist.ts (server actions), components/SaveWatchlistButton.tsx, components/WatchlistCard.tsx, app/[locale]/watchlist/page.tsx. Build passes ✅

## Next

- [ ] Upcoming task
[2025-07-09] - Main app layout with Navbar ✅
- components/Navbar.tsx created (dark, responsive, i18n locale switch, InsForge auth gates)
- app/[locale]/layout.tsx updated (InsforgeProvider, Navbar, footer)
- app/layout.tsx updated (dark class, zinc bg, updated metadata)
- app/[locale]/page.tsx updated (dark finance hero, navigation Link)
- Build: PASS ✅

[2025-07-14] - Built main dashboard page with charts:
- Created `nextjs/components/charts/GrowthChart.tsx`: horizontal BarChart (recharts), sorted top-15 classes by absolute growth, color-coded blue/red, custom dark tooltip.
- Created `nextjs/components/charts/RankingChart.tsx`: horizontal BarChart, top-10 by latest_value, indigo fill, custom dark tooltip.
- Created `nextjs/components/charts/TimeSeriesChart.tsx`: LineChart with monotone curve, blue stroke, preserveStartEnd X-axis ticks.
- Created `nextjs/components/ChartCard.tsx`: reusable dark zinc-900 card wrapper with title slot.
- Created `nextjs/app/[locale]/dashboard/page.tsx`: full client-side dashboard with publication/sheet/class selectors, parallel growth+ranking fetches, series fetch on class change, useAuth for Save-to-Watchlist CTA, empty state, error state.
- Build: ✅ passes (Next.js 16.2.0 Turbopack, TypeScript clean, 0 errors). Route `/[locale]/dashboard` rendered as dynamic (ƒ).
