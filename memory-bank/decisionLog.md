# Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| 2025-07-14 | Next.js API proxy routes forward to ANBIMA Flask API | Avoids CORS issues and hides the backend URL from the browser. Routes use Next.js `fetch` with `revalidate` for ISR-style caching (15min for publications list, 30min for sheets/analysis). `params` typed as `Promise<{...}>` for Next.js 15 async params compatibility. |
