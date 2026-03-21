# ANBIMA API v1 - Quick Reference

## Base URL
```
http://127.0.0.1:8000/api/v1
```

## Core Endpoints Cheat Sheet

### Publications
| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/publications` | List all publications |
| GET | `/publications/{date}` | Get full publication data |

### Sheets
| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/publications/{date}/sheets` | List sheets in publication |
| GET | `/publications/{date}/sheets/{id}` | Get sheet data (id = name or index) |
| GET | `/publications/{date}/sheets/{id}/treated` | Get treated rows only |

### Analysis
| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/publications/{date}/sheets/{id}/analysis/growth` | Class growth metrics |
| GET | `/publications/{date}/sheets/{id}/analysis/ranking` | Latest class ranking |
| GET | `/publications/{date}/sheets/{id}/analysis/series?class_name=X` | Time series for class |
| GET | `/publications/{date}/sheets/{id}/analysis/dashboard` | Full analysis summary |

## Example Calls

```bash
# List publications
curl http://127.0.0.1:8000/api/v1/publications

# Get sheets for a publication
curl http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets

# Get sheet by name
curl http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr

# Get sheet by index (0-based)
curl http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/0

# Get treated data
curl http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr/treated

# Get growth analysis
curl http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr/analysis/growth

# Get class series
curl "http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr/analysis/series?class_name=Debêntures"

# Get dashboard
curl http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr/analysis/dashboard
```

## Query Parameters

| Parameter | Endpoint | Type | Default | Purpose |
|-----------|----------|------|---------|---------|
| `rows_offset` | sheet data | int | 0 | Pagination offset |
| `rows_limit` | sheet data | int | 1000 | Rows per page |
| `normalized_offset` | publications/sheets | int | 0 | Pagination for normalized |
| `normalized_limit` | publications/sheets | int | 1000 | Limit for normalized |
| `data_only` | get sheet | bool | false | Strip wrapper metadata |
| `columns` | sheet data | string | - | Filter columns (comma-separated) |
| `text` | sheet data | string | - | Search in rows |
| `class_name` | analysis/* | string | - | Asset class to analyze |

## Response Structure

### Success (200)
```json
{
  "status": "success",
  "data": {
    "publication": {...},
    "sheet": {...},
    "items": [...]
  }
}
```

### Error (400/404/500)
```json
{
  "status": "error",
  "error_code": "ERROR_CODE",
  "message": "Error description",
  "details": {...},
  "timestamp": "2026-03-19T14:32:15.123456Z",
  "path": "/api/v1/..."
}
```

## Error Codes

| Code | Status | Meaning |
|------|--------|---------|
| `PUBLICATION_NOT_FOUND` | 404 | Date not found |
| `SHEET_NOT_FOUND` | 404 | Sheet name/index not found |
| `CLASS_NOT_FOUND` | 400 | Asset class not in sheet |
| `MISSING_PARAMETER` | 400 | Required parameter missing |
| `INTERNAL_ERROR` | 500 | Server error |

## Common Workflows

### 1. Get Latest Data
```bash
PUB=$(curl -s http://127.0.0.1:8000/api/v1/publications | jq -r '.data.publications[0].published_at')
curl http://127.0.0.1:8000/api/v1/publications/$PUB/sheets/02-02-Vlr/treated
```

### 2. Compare Classes
```bash
curl "http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr/analysis/ranking"
```

### 3. Track Single Class Over Time
```bash
curl "http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr/analysis/series?class_name=Notas%20Comerciais"
```

### 4. Get Dashboard
```bash
curl "http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr/analysis/dashboard?class_name=Debêntures"
```

## Pagination Pattern

```bash
# First page
curl "http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr?rows_limit=100&rows_offset=0"

# Next page
curl "http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr?rows_limit=100&rows_offset=100"

# Check pagination info in response
jq '.data.sheet.rows_pagination' response.json
```

## Important Notes

- **Sheet ID:** Can be sheet name (e.g., `02-02-Vlr`) or 0-based index (e.g., `0`)
- **Dates:** Use YYYY-MM-DD format (e.g., `2026-03-17`)
- **Class Names:** Case-sensitive; use exact name from data
- **API Version:** All routes include `/v1/` for versioning
- **Cache:** Publications list (15m), workbooks (60m), parsed data (30m)

## Rate Limits

None currently implemented. Exercise responsible use.
ls

## Development

Start server:
```bash
cd /Users/pedrotodescan/Downloads/ANBIMA_API
python parsepy --serve
```

Test health:
```bash
curl http://127.0.0.1:8000/health
```

---
See [README.md](README.md) for comprehensive documentation.
See [REFACTORING.md](REFACTORING.md) for implementation details.
