# ANBIMA API

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)

Comprehensive Flask API for fetching and analyzing ANBIMA market boletim workbooks. The API provides resource-oriented REST endpoints with Pydantic validation, standardized error responses, time-series analysis, and intelligent caching.

## Features

- 🏗️ **Resource-oriented REST design** with versioned endpoints (`/api/v1/`)
- ✅ **Pydantic v2 validation** for type-safe request/response handling
- 🎯 **Standardized error responses** with consistent error codes
- ⚡ **Smart caching** (15m publications, 60m workbook bytes, 30m parsed data)
- 📊 **Time-series analysis** (growth, ranking, series extraction)
- 🔍 **Pagination and filtering** on all data endpoints
- 🚀 **Vercel-ready** serverless deployment
- 📚 **Comprehensive documentation** with examples

## Installation

### From Source

```bash
git clone https://github.com/PedroDnT/anbima-api.git
cd anbima-api
pip install -e .
```

### From PyPI (Coming Soon)

```bash
pip install anbima-api
```

## Quick Start

### Development Server

```bash
anbima-api --serve
```

Server starts on `http://0.0.0.0:8000`.

### Python Usage

```python
from anbima_api import create_app

app = create_app()
client = app.test_client()

# List publications
response = client.get("/api/v1/publications")
print(response.json())
```

## Project Structure

```
anbima-api/
├── src/anbima_api/       # Main package
│   ├── __init__.py       # Package exports & CLI
│   └── api.py            # Flask API implementation
├── tests/                # Test suite
│   ├── test_validation.py
│   └── test_refactoring.py
├── docs/                 # Documentation
│   ├── API_QUICKREF.md
│   ├── VALIDATION_GUIDE.md
│   └── VALIDATION_IMPLEMENTATION.md
├── api/                  # Vercel serverless
│   └── index.py
├── README.md
├── LICENSE
├── pyproject.toml
├── requirements.txt
└── vercel.json
```


## Deploying on Vercel

This project is ready for Vercel serverless deployment.

### Prerequisites

```bash
npm i -g vercel
```

### Deploy Steps

```bash
# Login to Vercel
vercel login

# Deploy to preview
vercel

# Deploy to production
–```

### Using the Deployed API

After deployment, use your Vercel URL as the API base:

```bash
export API_BASE="https://your-project.vercel.app"
curl "$API_BASE/health"
curl "$API_BASE/api/v1/publications"
```

### Vercel Configuration

The project uses:
- [api/index.py](./api/index.py) - Serverless entry point
- [vercel.json](./vercel.json) - Route configuration with 60s timeout
- Automatic install of dependencies from `requirements.txt`

---

## API Overview

### Architecture

The API implements **resource-oriented REST design** with:

- **Versioned endpoints** (`/api/v1/`) for safe API evolution
- **Standardized error responses** with consistent error codes and HTTP status semantics
- **Pydantic validation** for type-safe request/response handling
- **Smart caching** (15m publications, 60m workbook bytes, 30m parsed workbooks)
- **Time-series analysis** (growth, ranking, series extraction)
- **Pagination and filtering** on all data endpoints

### Request Validation

All API endpoints use **Pydantic v2** for comprehensive input validation:

- **Path parameters**: Date format validation (`YYYY-MM-DD`), sheet identifier validation
- **Query parameters**: Type checking, range validation (e.g., `limit: 1-10000`), pattern matching
- **Detailed error responses**: Structured validation errors with field names, error types, and invalid input values

📖 **See [docs/VALIDATION_GUIDE.md](./docs/VALIDATION_GUIDE.md)** for complete validation rules, error formats, and examples.

**Example validation error:**
```json
{
  "status": "error",
  "error_code": "VALIDATION_ERROR",
  "message": "Invalid query parameters",
  "details": {
    "validation_errors": [
      {
        "field": "rows_limit",
        "message": "ensure this value is less than or equal to 10000",
        "type": "less_than_equal",
        "input": "50000"
      }
    ]
  },
  "timestamp": "2026-03-20T10:30:45.123456Z",
  "path": "/api/v1/publications/2026-03-20"
}
```

### Data Flow

1. Fetches publication list from ANBIMA CMS (Strapi-based)
2. Resolves dated publications to XLSX URLs
3. Downloads and parses workbooks
4. Extracts sheets, rows, and normalized records
5. Caches results in-memory

---

## Quick Start

```bash
# List all publications
curl http://127.0.0.1:8000/api/v1/publications

# Get specific publication sheets  
curl http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets

# Get data from a sheet
curl http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr

# Get analysis (growth, ranking, series)
curl http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr/analysis/growth
curl http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr/analysis/ranking
curl http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr/analysis/dashboard
```

---

## API Endpoints

### Health

```
GET /health
```

**Response:** `{"status": "ok"}`

### Publications

#### List All Publications
```
GET /api/v1/publications
```

Returns paginated list with metadata (id, title, published_at, urls).

#### Parse Full Publication
```
GET /api/v1/publications/{published_at}
```

Get complete publication with rows, normalized records, pagination.

**Parameters:** `rows_offset`, `rows_limit`, `normalized_offset`, `normalized_limit`, `columns`, `text`

#### List Sheets in Publication
```
GET /api/v1/publications/{published_at}/sheets
```

Get all sheets with metadata (index, name, column count, row counts).

### Sheet Data

#### Get Sheet
```
GET /api/v1/publications/{published_at}/sheets/{sheet_id}
```

Get sheet data. `sheet_id` can be name (`02-02-Vlr`) or index (`0`).

**Parameters:** `data_only` (bool), `rows_offset`, `rows_limit`, `normalized_offset`, `normalized_limit`, `columns`, `text`

#### Get Treated Sheet (Data Only)
```
GET /api/v1/publications/{published_at}/sheets/{sheet_id}/treated
```

Get only normalized/treated rows (wrapper metadata removed).

**Parameters:** `rows_offset`, `rows_limit`

### Analysis

#### Class Growth
```
GET /api/v1/publications/{published_at}/sheets/{sheet_id}/analysis/growth
```

Returns per-class growth metrics (absolute and percentage) from start to latest period.

#### Latest Ranking
```
GET /api/v1/publications/{published_at}/sheets/{sheet_id}/analysis/ranking
```

Returns classes ranked by latest period value (descending).

#### Class Series
```
GET /api/v1/publications/{published_at}/sheets/{sheet_id}/analysis/series?class_name={name}
```

Returns complete time-series for a specific asset class.

**Required:** `class_name` (query parameter)

#### Dashboard
```
GET /api/v1/publications/{published_at}/sheets/{sheet_id}/analysis/dashboard
```

Comprehensive summary: growth (top 5), ranking (top 10), selected class series.

**Optional:** `class_name` (auto-selects top growth if omitted)

---

## Response Format

### Success Response

```json
{
  "status": "success",
  "data": {
    "publication": {...},
    "sheet": {...},
    "items": [...],
    ...
  }
}
```

### Error Response

```json
{
  "status": "error",
  "error_code": "SHEET_NOT_FOUND",
  "message": "Sheet 02-02-Vlr not found in publication",
  "details": {
    "published_at": "2026-03-17",
    "sheet_id": "02-02-Vlr"
  },
  "timestamp": "2026-03-19T14:32:15.123456Z",
  "path": "/api/v1/publications/2026-03-17/sheets/02-02-Vlr"
}
```

---

## Error Codes & HTTP Status

| Code | Status | Description |
|------|--------|-------------|
| `PUBLICATION_NOT_FOUND` | 404 | Publication date not found |
| `SHEET_NOT_FOUND` | 404 | Sheet name/index not found |
| `CLASS_NOT_FOUND` | 400 | Asset class not found in sheet |
| `MISSING_PARAMETER` | 400 | Required query parameter missing |
| `INTERNAL_ERROR` | 500 | Server error |

---

## Examples

### Analyze Latest Publication

```bash
# 1. Get latest publication date
PUB=$(curl -s http://127.0.0.1:8000/api/v1/publications | \
  jq -r '.data.publications[0].published_at')
echo "Latest publication: $PUB"

# 2. Get sheets
curl -s http://127.0.0.1:8000/api/v1/publications/$PUB/sheets | jq '.data.sheets'

# 3. Get treated data
curl "http://127.0.0.1:8000/api/v1/publications/$PUB/sheets/02-02-Vlr/treated?rows_limit=50"

# 4. Analyze growth
curl "http://127.0.0.1:8000/api/v1/publications/$PUB/sheets/02-02-Vlr/analysis/growth"

# 5. Get dashboard
curl "http://127.0.0.1:8000/api/v1/publications/$PUB/sheets/02-02-Vlr/analysis/dashboard?class_name=Debêntures"
```

### Pagination

```bash
# First 100 rows
curl "http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr?rows_limit=100&rows_offset=0"

# Next 100 rows
curl "http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr?rows_limit=100&rows_offset=100"
```

### Filter Data

```bash
# By columns
curl "http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr?columns=Data,Notas%20Comerciais"

# By search text
curl "http://127.0.0.1:8000/api/v1/publications/2026-03-17/sheets/02-02-Vlr?text=2020"
```

---

## Performance

- **Cold start (no cache)**: ~4-5 seconds
- **Cached response**: ~50ms
- **Typical cache hit ratio**: 90%+

### Cache Behavior

- **Publications**: Cached 15 minutes (indexed by date)
- **Workbook bytes**: Cached 60 minutes
- **Parsed workbooks**: Cached 30 minutes

Each cache tier has its own TTL to balance freshness and performance.

---

## Project Structure

```
## Development

### Running Tests

```bash
# Run all tests
python -m pytest tests/

# Run specific test file
python tests/test_validation.py
python tests/test_refactoring.py
```

### Code Quality

This project uses [Ruff](https://github.com/astral-sh/ruff) for linting and formatting:

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Lint
ruff check .

# Format
ruff format .
```

---

## Documentation

- **[API Quick Reference](./docs/API_QUICKREF.md)** - Concise endpoint reference
- **[Validation Guide](./docs/VALIDATION_GUIDE.md)** - Complete validation documentation
- **[Validation Implementation](./docs/VALIDATION_IMPLEMENTATION.md)** - Technical implementation details

---

## Status Codes

| Code | Usage |
|------|-------|
| 200 | Successful request |
| 400 | Bad request (validation failure, invalid params) |
| 404 | Not found (publication, sheet doesn't exist) |
| 500 | Server error |

---

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Support

- **Issues**: [GitHub Issues](https://github.com/PedroDnT/anbima-api/issues)
- **Documentation**: [docs/](./docs/)
- **Email**: pedrotodescan@gmail.com

---

## Acknowledgments

- ANBIMA for providing market data
- Flask and Pydantic communities for excellent frameworks

