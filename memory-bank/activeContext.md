# Active Context

## Current Goals

- Build out locale-aware pages (dashboard, watchlist) using the established i18n scaffolding
- Wire InsforgeProvider into app/[locale]/layout.tsx (build-layout agent)

## Current Work

- [2025-01-01] InsForge auth integration: created lib/insforge.ts, .env.local, app/api/auth/route.ts, app/providers.tsx
- [2025-01-01] next-intl i18n setup complete: messages/en.json, messages/pt.json, i18n/*.ts, proxy.ts, app/[locale]/ layout + page. Build passes cleanly ✓
- TypeScript compiles cleanly (0 errors)
- [2025-07-14] Watchlist feature complete: lib/watchlist.ts (server actions using @insforge/nextjs/server auth() + @insforge/sdk createClient with edgeFunctionToken), components/SaveWatchlistButton.tsx (client, useAuth gate), components/WatchlistCard.tsx (client, delete + router.refresh), app/[locale]/watchlist/page.tsx (server component, auth-gated). Build: ✅

## Current Blockers

- None yet

## Recent Work

[2025-07-14] - Created Next.js API proxy routes under `nextjs/app/api/anbima/` to forward requests to the ANBIMA Flask API (http://127.0.0.1:8000). Four route files created covering publications list, sheets list, sheet data, and analysis endpoints. `.env.local` created with `ANBIMA_API_BASE`. TypeScript compiles cleanly.

[2025-01-01] - Set up next-intl i18n (PT/EN) with App Router [locale] routing. Created messages/, i18n/, app/[locale]/, proxy.ts. Updated next.config.ts and root app/layout.tsx. Build passes with zero warnings.
[2025-07-09] - Built main app layout with Navbar component.
- Created `nextjs/components/Navbar.tsx`: sticky dark navbar, brand logo, Desktop/mobile nav links (Dashboard, Watchlist gated by SignedIn), EN/PT locale switcher using next-intl useRouter.replace, InsForge SignInButton/SignUpButton/UserButton, responsive hamburger drawer.
- Updated `app/[locale]/layout.tsx`: added InsforgeProvider + Navbar + zinc-950 flex shell + ANBIMA footer.
- Updated `app/layout.tsx`: added `dark` class on html, updated metadata description, zinc body bg.
- Updated `app/[locale]/page.tsx`: dark finance hero layout using `Link` from `@/i18n/navigation` (not next/link directly).
- Build: ✅ passes (Next.js 16.2.0 Turbopack, TypeScript clean, zero errors).

[2025-07-14] - Dashboard page built. All chart components created under `nextjs/components/charts/`. `ChartCard` wrapper at `nextjs/components/ChartCard.tsx`. Dashboard page at `nextjs/app/[locale]/dashboard/page.tsx`. Build passes cleanly with no TypeScript errors. Next logical steps: build watchlist page, wire actual InsForge DB persistence for Save-to-Watchlist.
