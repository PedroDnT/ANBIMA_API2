# Product Context

## Overview

ANBIMA Market — a Next.js 16 App Router dashboard for Brazilian fixed-income market data powered by the ANBIMA API. Supports Portuguese (pt) and English (en) via next-intl.

## Core Features

- Multi-language support (PT/EN) with locale routing at /[locale]/...
- Dashboard for ANBIMA market data (publications, sheets, analysis)
- Watchlist for saving asset classes
- API routes proxying ANBIMA data

## Technical Stack

- Next.js 16 (App Router, Turbopack)
- next-intl ^4.8.3 for i18n
- React 19, TypeScript
- Tailwind CSS
- Recharts for data visualization
- @insforge/nextjs for auth
- Python FastAPI backend (ANBIMA API)

## Routing Structure

- `/[locale]/` — home page
- `/[locale]/dashboard` — market dashboard
- `/[locale]/watchlist` — saved watchlists
- `/api/...` — API routes (locale-agnostic)
- `/docs` — API documentation

## i18n Setup (2025-01-01)

- messages/en.json, messages/pt.json — translation files
- i18n/routing.ts — defineRouting({ locales: ['en','pt'], defaultLocale: 'en' })
- i18n/navigation.ts — createNavigation exports
- i18n/request.ts — getRequestConfig for server-side locale resolution
- proxy.ts — next-intl createMiddleware for locale routing (Next.js 16 proxy convention)