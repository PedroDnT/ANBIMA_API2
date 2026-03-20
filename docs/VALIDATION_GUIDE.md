# API Validation Guide

## Overview

The ANBIMA API uses **Pydantic v2** for comprehensive request validation, ensuring type safety, data integrity, and clear error messages.

## Validation Layers

### 1. Path Parameter Validation

All date-based and sheet-based routes validate path parameters:

```python
# Valid request
GET /api/v1/publications/2026-03-20

# Invalid - wrong date format
GET /api/v1/publications/20-03-2026
# Returns 400 with validation error
```

**Path Parameter Schemas:**

- `published_at`: Must be `YYYY-MM-DD` format (ISO 8601 date)
- `sheet_id`: Non-empty string (sheet name or numeric index)

### 2. Query Parameter Validation

All query parameters are validated for type, range, and format:

```python
# Valid request
GET /api/v1/publications/2026-03-20?rows_limit=100&rows_offset=0

# Invalid - negative offset
GET /api/v1/publications/2026-03-20?rows_offset=-10
# Returns 400 with validation error

# Invalid - limit exceeds maximum
GET /api/v1/publications/2026-03-20?rows_limit=50000
# Returns 400 with validation error
```

**Common Query Parameters:**

| Parameter | Type | Default | Min | Max | Description |
|-----------|------|---------|-----|-----|-------------|
| `offset` | int | 0 | 0 | ∞ | Pagination offset |
| `limit` | int | 1000 | 1 | 10000 | Results per page |
| `rows_offset` | int | 0 | 0 | ∞ | Row pagination offset |
| `rows_limit` | int | 1000 | 1 | 10000 | Row limit per page |
| `normalized_offset` | int | 0 | 0 | ∞ | Normalized records offset |
| `normalized_limit` | int | 1000 | 1 | 10000 | Normalized records limit |
| `data_only` | bool | false | - | - | Return only data rows |
| `columns` | str | null | - | - | Comma-separated column names |
| `text` | str | null | - | - | Text search filter |
| `month` | str | null | - | - | Month filter (YYYY-MM) |
| `date` | str | null | - | - | Date filter (YYYY-MM-DD) |
| `class_name` | str | required* | - | - | Asset class name (series analysis) |

\* Required only for `/analysis/series` endpoint

## Validation Error Format

When validation fails, the API returns a standardized error response:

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

### Error Response Fields

- `status`: Always `"error"` for validation failures
- `error_code`: Machine-readable error identifier (`VALIDATION_ERROR`)
- `message`: Human-readable error summary
- `details.validation_errors`: Array of specific validation failures
  - `field`: Parameter name that failed validation
  - `message`: Pydantic validation error message
  - `type`: Validation constraint type
  - `input`: The invalid value provided
- `timestamp`: ISO 8601 timestamp of error
- `path`: Request path that caused the error

## Endpoint-Specific Validation

### List Publications
```http
GET /api/v1/publications
```

**No required parameters** — always succeeds (fetches from cache or ANBIMA).

---

### Get Publication
```http
GET /api/v1/publications/{published_at}
```

**Path Parameters:**
- `published_at`: Date in `YYYY-MM-DD` format

**Query Parameters (all optional):**
- `rows_offset`, `rows_limit` (0-10000)
- `normalized_offset`, `normalized_limit` (0-10000)
- `columns`: Comma-separated column names
- `text`: Search text
- `month`: Month filter (`YYYY-MM`)
- `date`: Date filter (`YYYY-MM-DD`)
- `issuer`, `instrument`, `sector`, `segment`: String filters

**Example:**
```bash
# Valid
curl "http://localhost:5000/api/v1/publications/2026-03-20?rows_limit=50"

# Invalid - bad date format
curl "http://localhost:5000/api/v1/publications/03-20-2026"
# Returns validation error
```

---

### Get Sheet
```http
GET /api/v1/publications/{published_at}/sheets/{sheet_id}
```

**Path Parameters:**
- `published_at`: Date in `YYYY-MM-DD` format
- `sheet_id`: Sheet name or numeric index

**Query Parameters:**
- `data_only`: Boolean (default: `false`)
- `rows_offset`, `rows_limit` (0-10000)
- `normalized_offset`, `normalized_limit` (0-10000)
- `columns`: Comma-separated column names
- `text`: Search text

**Example:**
```bash
# Valid - numeric sheet index
curl "http://localhost:5000/api/v1/publications/2026-03-20/sheets/0?data_only=true"

# Valid - sheet name
curl "http://localhost:5000/api/v1/publications/2026-03-20/sheets/Fundos?rows_limit=100"

# Invalid - limit too high
curl "http://localhost:5000/api/v1/publications/2026-03-20/sheets/0?rows_limit=999999"
# Returns validation error
```

---

### Analysis Series
```http
GET /api/v1/publications/{published_at}/sheets/{sheet_id}/analysis/series
```

**Path Parameters:**
- `published_at`: Date in `YYYY-MM-DD` format
- `sheet_id`: Sheet name or numeric index

**Query Parameters:**
- `class_name`: **REQUIRED** — Asset class name (min length: 1)

**Example:**
```bash
# Valid
curl "http://localhost:5000/api/v1/publications/2026-03-20/sheets/0/analysis/series?class_name=RF"

# Invalid - missing class_name
curl "http://localhost:5000/api/v1/publications/2026-03-20/sheets/0/analysis/series"
# Returns validation error
```

---

### Analysis Dashboard
```http
GET /api/v1/publications/{published_at}/sheets/{sheet_id}/analysis/dashboard
```

**Path Parameters:**
- `published_at`: Date in `YYYY-MM-DD` format
- `sheet_id`: Sheet name or numeric index

**Query Parameters:**
- `class_name`: Optional — Filter by asset class

**Example:**
```bash
# Valid - no filters
curl "http://localhost:5000/api/v1/publications/2026-03-20/sheets/0/analysis/dashboard"

# Valid - with class filter
curl "http://localhost:5000/api/v1/publications/2026-03-20/sheets/0/analysis/dashboard?class_name=RF"
```

## Common Validation Errors

### 1. Invalid Date Format
```json
{
  "error_code": "VALIDATION_ERROR",
  "message": "Invalid path parameters",
  "details": {
    "validation_errors": [
      {
        "field": "published_at",
        "message": "Invalid date format. Expected YYYY-MM-DD",
        "type": "value_error",
        "input": "20-03-2026"
      }
    ]
  }
}
```

### 2. Limit Out of Range
```json
{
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
  }
}
```

### 3. Negative Offset
```json
{
  "error_code": "VALIDATION_ERROR",
  "message": "Invalid query parameters",
  "details": {
    "validation_errors": [
      {
        "field": "rows_offset",
        "message": "ensure this value is greater than or equal to 0",
        "type": "greater_than_equal",
        "input": "-10"
      }
    ]
  }
}
```

### 4. Missing Required Parameter
```json
{
  "error_code": "VALIDATION_ERROR",
  "message": "Invalid query parameters",
  "details": {
    "validation_errors": [
      {
        "field": "class_name",
        "message": "field required",
        "type": "missing",
        "input": null
      }
    ]
  }
}
```

### 5. Empty String (min_length constraint)
```json
{
  "error_code": "VALIDATION_ERROR",
  "message": "Invalid query parameters",
  "details": {
    "validation_errors": [
      {
        "field": "class_name",
        "message": "ensure this value has at least 1 characters",
        "type": "string_too_short",
        "input": ""
      }
    ]
  }
}
```

## Testing Validation

### Using curl

```bash
# Test invalid date format
curl -i "http://localhost:5000/api/v1/publications/bad-date"

# Test limit out of range
curl -i "http://localhost:5000/api/v1/publications/2026-03-20?rows_limit=99999"

# Test negative offset
curl -i "http://localhost:5000/api/v1/publications/2026-03-20?rows_offset=-5"

# Test missing required parameter
curl -i "http://localhost:5000/api/v1/publications/2026-03-20/sheets/0/analysis/series"
```

### Using Python requests

```python
import requests

# Test invalid pagination
response = requests.get(
    "http://localhost:5000/api/v1/publications/2026-03-20",
    params={"rows_limit": 50000}
)
print(response.status_code)  # 400
print(response.json())
# {
#   "status": "error",
#   "error_code": "VALIDATION_ERROR",
#   ...
# }

# Test valid request
response = requests.get(
    "http://localhost:5000/api/v1/publications/2026-03-20",
    params={"rows_limit": 100, "rows_offset": 0}
)
print(response.status_code)  # 200
print(response.json()["status"])  # "success"
```

## Best Practices

### 1. Always Handle Validation Errors

```python
response = requests.get(api_url, params=params)

if response.status_code == 400:
    error_data = response.json()
    if error_data.get("error_code") == "VALIDATION_ERROR":
        for err in error_data["details"]["validation_errors"]:
            print(f"Invalid {err['field']}: {err['message']}")
```

### 2. Respect Limits

- Keep `limit` parameters between 1-10000
- Use pagination for large datasets
- Don't request more data than needed

### 3. Validate Dates Client-Side

```python
from datetime import datetime

def is_valid_date(date_str):
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False

# Validate before making request
if is_valid_date(published_at):
    response = requests.get(f"/api/v1/publications/{published_at}")
```

### 4. Use Type Hints

```python
from typing import Optional

def get_publication(
    published_at: str,
    rows_limit: int = 1000,
    rows_offset: int = 0,
    columns: Optional[str] = None
):
    """Fetch publication with validated parameters."""
    params = {
        "rows_limit": min(max(rows_limit, 1), 10000),  # Clamp to valid range
        "rows_offset": max(rows_offset, 0),
    }
    if columns:
        params["columns"] = columns
    
    response = requests.get(f"/api/v1/publications/{published_at}", params=params)
    response.raise_for_status()
    return response.json()
```

## Pydantic Schema Reference

All validation schemas are defined in [xlsx_api.py](./xlsx_api.py) using Pydantic BaseModel:

- `PaginationParams` — Generic pagination (offset, limit)
- `SheetQueryParams` — Sheet data queries (data_only, rows_, normalized_, columns, text)
- `PublicationQueryParams` — Publication queries (includes filters: month, date, issuer, etc.)
- `AnalysisSeriesParams` — Class series analysis (class_name required)
- `AnalysisDashboardParams` — Dashboard analysis (class_name optional)
- `PublishedAtPath` — Path validation for dates
- `SheetIdPath` — Path validation for sheet identifiers
- `ErrorResponse` — Standardized error schema
- `SuccessResponse` — Standardized success schema
- `PaginationInfo` — Pagination metadata

All schemas use Pydantic's Field constraints:
- `ge` (greater than or equal)
- `le` (less than or equal)
- `min_length`, `max_length`
- `pattern` (regex validation)
- Custom `@validator` methods

## Migration from Old API

If you were using the old API without validation:

### Before (no validation)
```bash
curl "/api/v1/publications/2026-03-20?rows_limit=abc"
# Might have caused internal server error or been silently ignored
```

### After (with Pydantic validation)
```bash
curl "/api/v1/publications/2026-03-20?rows_limit=abc"
# Returns 400 with clear validation error explaining the issue
```

**Benefits:**
- ✅ Immediate feedback on invalid inputs
- ✅ No silent failures or unexpected behavior
- ✅ Clear error messages guide you to fix issues
- ✅ Type safety ensures data integrity

## Support

For validation issues:
1. Check this guide for parameter constraints
2. Review error response `validation_errors` array
3. Ensure parameters match expected types and ranges
4. Test with minimal valid request first, then add parameters incrementally
