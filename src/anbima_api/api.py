import json
import re
import os
import tempfile
from copy import deepcopy
from datetime import datetime
from time import time
from typing import Any, Literal, Optional
from urllib.request import Request, urlopen

import pandas as pd
from pydantic import BaseModel, Field, field_validator, ValidationError, ConfigDict
from werkzeug.datastructures import FileStorage


ANBIMA_PUBLICATIONS_URL = (
    "https://data.anbima.com.br/publicacoes/boletim-de-mercado-de-capitais"
)
ANBIMA_STRAPI_CMS_URL = "https://data-strapi.prd.anbima.com.br"
ANBIMA_DIRECTORY_ENDPOINT = f"{ANBIMA_STRAPI_CMS_URL}/api/publicacoes-api-list"

PUBLICATIONS_CACHE_TTL_SECONDS = 900
WORKBOOK_BYTES_CACHE_TTL_SECONDS = 3600
PARSED_WORKBOOK_CACHE_TTL_SECONDS = 1800

_PUBLICATIONS_CACHE: dict[str, Any] = {"expires_at": 0.0, "data": None}
_WORKBOOK_BYTES_CACHE: dict[str, tuple[float, bytes]] = {}
_PARSED_WORKBOOK_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


# ============================================================================
# Pydantic Models for Request/Response Validation
# ============================================================================


class PaginationParams(BaseModel):
    """Pagination query parameters."""

    model_config = ConfigDict(str_strip_whitespace=True)

    offset: int = Field(default=0, ge=0, description="Offset for pagination")
    limit: int = Field(
        default=1000, ge=1, le=10000, description="Limit for results per page"
    )


class SheetQueryParams(BaseModel):
    """Query parameters for sheet data endpoints."""

    model_config = ConfigDict(str_strip_whitespace=True)

    data_only: bool = Field(default=False, description="Return only data rows")
    rows_offset: int = Field(default=0, ge=0, description="Pagination offset for rows")
    rows_limit: int = Field(
        default=1000, ge=1, le=10000, description="Limit for rows"
    )
    normalized_offset: int = Field(
        default=0, ge=0, description="Pagination offset for normalized records"
    )
    normalized_limit: int = Field(
        default=1000, ge=1, le=10000, description="Limit for normalized records"
    )
    columns: Optional[str] = Field(
        default=None, description="Comma-separated column names to filter"
    )
    text: Optional[str] = Field(default=None, description="Text search filter")


class PublicationQueryParams(BaseModel):
    """Query parameters for publication endpoint."""

    model_config = ConfigDict(str_strip_whitespace=True)

    rows_offset: int = Field(default=0, ge=0)
    rows_limit: int = Field(default=1000, ge=1, le=10000)
    normalized_offset: int = Field(default=0, ge=0)
    normalized_limit: int = Field(default=1000, ge=1, le=10000)
    columns: Optional[str] = None
    text: Optional[str] = None
    month: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}$")
    date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    issuer: Optional[str] = None
    instrument: Optional[str] = None
    sector: Optional[str] = None
    segment: Optional[str] = None


class AnalysisSeriesParams(BaseModel):
    """Query parameters for class series analysis."""

    model_config = ConfigDict(str_strip_whitespace=True)

    class_name: str = Field(..., min_length=1, description="Asset class name (required)")


class AnalysisDashboardParams(BaseModel):
    """Query parameters for dashboard analysis."""

    model_config = ConfigDict(str_strip_whitespace=True)

    class_name: Optional[str] = Field(
        default=None, description="Asset class name (optional)"
    )


class ErrorResponse(BaseModel):
    """Standardized error response schema."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "error",
                "error_code": "PUBLICATION_NOT_FOUND",
                "message": "Publication not found for date 2026-03-17",
                "details": {"published_at": "2026-03-17"},
                "timestamp": "2026-03-20T10:30:45.123456Z",
                "path": "/api/v1/publications/2026-03-17",
            }
        }
    )

    status: Literal["error"] = "error"
    error_code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable error message")
    details: dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(..., description="ISO 8601 timestamp")
    path: str = Field(..., description="Request path that caused the error")


class SuccessResponse(BaseModel):
    """Standardized success response schema."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "success",
                "data": {"publications": [], "count": 0},
            }
        }
    )

    status: Literal["success"] = "success"
    data: dict[str, Any] = Field(..., description="Response data payload")


class PaginationInfo(BaseModel):
    """Pagination metadata."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "offset": 0,
                "limit": 100,
                "total": 250,
                "has_next": True,
                "has_prev": False,
            }
        }
    )

    offset: int = Field(..., ge=0)
    limit: int = Field(..., ge=1)
    total: int = Field(..., ge=0)
    has_next: bool
    has_prev: bool


class PublishedAtPath(BaseModel):
    """Path parameter validation for published_at."""

    published_at: str = Field(
        ..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="Publication date (YYYY-MM-DD)"
    )

    @field_validator("published_at")
    @classmethod
    def validate_date_format(cls, v: str) -> str:
        """Validate that the date is a valid ISO date."""
        try:
            datetime.fromisoformat(v)
        except ValueError:
            raise ValueError("Invalid date format. Expected YYYY-MM-DD")
        return v


class SheetIdPath(BaseModel):
    """Path parameter validation for sheet_id."""

    sheet_id: str = Field(
        ..., min_length=1, description="Sheet name or index (0-based)"
    )


# ============================================================================
# Utility Functions
# ============================================================================


def _to_json_safe(value: Any) -> Any:
    if pd.isna(value):
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if hasattr(value, "item"):
        return value.item()
    return value


def _normalize_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip().lower()
    return re.sub(r"\s+", " ", text)


def _pick_column(columns: list[str], terms: list[str]) -> str | None:
    lowered = [column.lower() for column in columns]
    for term in terms:
        for index, column in enumerate(lowered):
            if term in column:
                return columns[index]
    return None


def _clean_text_field(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    return text if text else None


def _is_text_like_column(
    df: pd.DataFrame, column_name: str, sample_size: int = 60
) -> bool:
    if column_name not in df.columns:
        return False

    non_null = [
        value
        for value in df[column_name].tolist()
        if value is not None and not pd.isna(value)
    ]
    if not non_null:
        return False

    sample = non_null[:sample_size]
    text_like = 0
    for value in sample:
        if isinstance(value, str):
            stripped = value.strip()
            if stripped and not re.fullmatch(r"[\d\s.,-]+", stripped):
                text_like += 1

    return text_like / len(sample) >= 0.4


def _find_header_row_index(df_raw: pd.DataFrame, max_scan_rows: int = 35) -> int | None:
    keywords = [
        "data",
        "emissora",
        "emissor",
        "companhia",
        "instrument",
        "título",
        "titulo",
        "qtd",
        "quantidade",
        "valor",
        "setor",
        "segmento",
    ]

    best_row_index: int | None = None
    best_score = 0
    limit = min(max_scan_rows, len(df_raw.index))

    for row_index in range(limit):
        row_values = [
            _normalize_text(value) for value in df_raw.iloc[row_index].tolist()
        ]
        score = 0
        for cell in row_values:
            if cell and any(keyword in cell for keyword in keywords):
                score += 1
        if score > best_score:
            best_score = score
            best_row_index = row_index

    if best_score < 2:
        return None
    return best_row_index


def _build_dataframe_with_detected_header(df_raw: pd.DataFrame) -> pd.DataFrame:
    header_row_index = _find_header_row_index(df_raw)
    if header_row_index is None:
        return df_raw

    header_cells = df_raw.iloc[header_row_index].tolist()
    headers: list[str] = []
    used_counts: dict[str, int] = {}
    for column_index, cell in enumerate(header_cells):
        label = _normalize_text(cell)
        if not label:
            label = f"col_{column_index}"
        if label in used_counts:
            used_counts[label] += 1
            label = f"{label}_{used_counts[label]}"
        else:
            used_counts[label] = 0
        headers.append(label)

    data = df_raw.iloc[header_row_index + 1 :].copy()
    data.columns = headers
    return data.dropna(how="all")


def _coerce_float(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    text = text.replace(" ", "")
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    elif "," in text:
        text = text.replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def _coerce_date_iso(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    if hasattr(value, "isoformat"):
        raw = value.isoformat()
        return raw[:10] if len(raw) >= 10 else raw

    text = str(value).strip()
    if not text:
        return None

    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _extract_normalized_records(
    df: pd.DataFrame, sheet_name: str
) -> list[dict[str, Any]]:
    if df.empty:
        return []

    columns = [str(column) for column in df.columns.tolist()]
    date_col = _pick_column(columns, ["data"])
    issuer_col = _pick_column(columns, ["companhia", "emissora", "emissor"])
    instrument_col = _pick_column(columns, ["instrument", "titulo", "título"])
    quantity_col = _pick_column(columns, ["qtd", "quantidade"])
    volume_col = _pick_column(columns, ["valor", "volume"])
    sector_col = _pick_column(columns, ["setor"])
    segment_col = _pick_column(columns, ["segmento"])

    if issuer_col and not _is_text_like_column(df, issuer_col):
        issuer_col = None
    if instrument_col and not _is_text_like_column(df, instrument_col):
        instrument_col = None

    normalized: list[dict[str, Any]] = []
    for row in df.to_dict(orient="records"):
        row_date = _coerce_date_iso(row.get(date_col)) if date_col else None
        record = {
            "sheet_name": sheet_name,
            "month": row_date[:7] if row_date else None,
            "date": row_date,
            "issuer": _clean_text_field(_to_json_safe(row.get(issuer_col)))
            if issuer_col
            else None,
            "instrument": _clean_text_field(_to_json_safe(row.get(instrument_col)))
            if instrument_col
            else None,
            "quantity": _coerce_float(row.get(quantity_col)) if quantity_col else None,
            "volume": _coerce_float(row.get(volume_col)) if volume_col else None,
            "sector": _clean_text_field(_to_json_safe(row.get(sector_col)))
            if sector_col
            else None,
            "segment": _clean_text_field(_to_json_safe(row.get(segment_col)))
            if segment_col
            else None,
        }

        has_identity = any(
            record[key] is not None for key in ["date", "issuer", "instrument"]
        )
        has_measure = any(
            record[key] is not None
            for key in ["quantity", "volume", "sector", "segment"]
        )
        if has_identity and has_measure:
            normalized.append(record)

    return normalized


def _rows_to_json_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    return [
        {key: _to_json_safe(value) for key, value in row.items()}
        for row in df.to_dict(orient="records")
    ]


def _flatten_sheet_rows(
    sheet_name: str, rows: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    return [
        {"sheet_name": sheet_name, "row_index": row_index, "data": row_data}
        for row_index, row_data in enumerate(rows)
    ]


def _parse_non_negative_int(raw_value: str | None, default: int) -> int:
    if raw_value is None:
        return default
    try:
        parsed = int(raw_value)
    except ValueError:
        return default
    return parsed if parsed >= 0 else default


def _slice_items(
    items: list[dict[str, Any]], offset: int, limit: int
) -> tuple[list[dict[str, Any]], dict[str, int | bool]]:
    total = len(items)
    start = min(offset, total)
    end = min(start + limit, total)
    page = items[start:end]
    return page, {
        "total": total,
        "offset": start,
        "limit": limit,
        "returned": len(page),
        "has_more": end < total,
    }


def _normalize_sheet_payloads(file_payload: dict[str, Any]) -> list[dict[str, Any]]:
    sheets = file_payload.get("sheets", [])
    all_rows = file_payload.get("all_rows", [])
    normalized_records = file_payload.get("normalized_records", [])

    indexed_sheets: list[dict[str, Any]] = []
    for sheet_index, sheet in enumerate(sheets):
        sheet_name = sheet.get("sheet_name")
        indexed_sheets.append(
            {
                "sheet_index": sheet_index,
                "sheet_name": sheet_name,
                "columns": sheet.get("columns", []),
                "row_count": sheet.get("row_count", 0),
                "normalized_row_count": sheet.get("normalized_row_count", 0),
                "rows": [
                    row for row in all_rows if row.get("sheet_name") == sheet_name
                ],
                "normalized_records": [
                    row
                    for row in normalized_records
                    if row.get("sheet_name") == sheet_name
                ],
            }
        )
    return indexed_sheets


def _find_sheet_payload(
    sheets: list[dict[str, Any]], sheet_name: str | None, sheet_index: int | None
) -> dict[str, Any] | None:
    if sheet_name is not None:
        for sheet in sheets:
            if sheet.get("sheet_name") == sheet_name:
                return sheet
        return None
    if sheet_index is not None and 0 <= sheet_index < len(sheets):
        return sheets[sheet_index]
    return None


def _matches_filter(record_value: Any, expected_value: str) -> bool:
    if record_value is None:
        return False
    return expected_value in str(record_value).strip().lower()


def _apply_normalized_filters(
    records: list[dict[str, Any]], filters: dict[str, str]
) -> list[dict[str, Any]]:
    if not filters:
        return records

    filtered: list[dict[str, Any]] = []
    for record in records:
        if all(
            _matches_filter(record.get(field), value)
            for field, value in filters.items()
        ):
            filtered.append(record)
    return filtered


def _extract_filter_params(args: Any) -> dict[str, str]:
    filterable_fields = ["month", "date", "issuer", "instrument", "sector", "segment"]
    filters: dict[str, str] = {}
    for field in filterable_fields:
        raw_value = args.get(field)
        if raw_value:
            filters[field] = str(raw_value).strip().lower()
    return filters


def _parse_bool_flag(raw_value: str | None, default: bool = False) -> bool:
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _sort_row_items(row: dict[str, Any]) -> list[tuple[str, Any]]:
    def keyfunc(item: tuple[str, Any]) -> tuple[int, str]:
        key = str(item[0])
        return (0, f"{int(key):06d}") if key.isdigit() else (1, key)

    return sorted(row.items(), key=keyfunc)


def _row_to_cells(row: dict[str, Any]) -> list[Any]:
    return [value for _, value in _sort_row_items(row)]


def _clean_header_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    text = re.sub(r"\s+", " ", text)
    return text


def _find_matrix_header_row_index(
    rows: list[dict[str, Any]], max_scan_rows: int = 30
) -> int:
    limit = min(max_scan_rows, len(rows))
    for idx in range(limit):
        cells = _row_to_cells(rows[idx])
        normalized = [_normalize_text(cell) for cell in cells]
        text_cells = [cell for cell in normalized if cell]
        if any("data" in cell for cell in text_cells) and len(text_cells) >= 3:
            return idx
    return 0


def _make_unique_headers(raw_headers: list[Any]) -> list[str]:
    headers: list[str] = []
    seen: dict[str, int] = {}
    for idx, value in enumerate(raw_headers):
        header = _clean_header_text(value)
        if not header:
            header = f"col_{idx}"
        count = seen.get(header, 0)
        seen[header] = count + 1
        headers.append(header if count == 0 else f"{header}_{count}")
    return headers


_MONTH_MAP = {
    "jan": 1,
    "fev": 2,
    "feb": 2,
    "mar": 3,
    "abr": 4,
    "apr": 4,
    "mai": 5,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "ago": 8,
    "aug": 8,
    "set": 9,
    "sep": 9,
    "out": 10,
    "oct": 10,
    "nov": 11,
    "dez": 12,
    "dec": 12,
}


def _parse_period_label(label: Any) -> str | None:
    if label is None:
        return None
    text = str(label).strip()
    if not text:
        return None

    match = re.match(r"^([A-Za-z]{3})/(\d{2})$", text)
    if match:
        month = _MONTH_MAP.get(match.group(1).lower())
        if month is None:
            return None
        year = 2000 + int(match.group(2))
        return f"{year:04d}-{month:02d}"

    try:
        parsed = datetime.strptime(text, "%Y-%m")
        return parsed.strftime("%Y-%m")
    except ValueError:
        return None


def _build_sheet_time_series(sheet_payload: dict[str, Any]) -> dict[str, Any]:
    rows_wrapped = sheet_payload.get("rows", [])
    rows = [row.get("data", row) for row in rows_wrapped if isinstance(row, dict)]
    if not rows:
        return {"headers": [], "series": [], "classes": []}

    header_index = _find_matrix_header_row_index(rows)
    header_cells = _row_to_cells(rows[header_index])
    headers = _make_unique_headers(header_cells)

    period_col_idx = 0
    for idx, header in enumerate(headers):
        if "data" in _normalize_text(header):
            period_col_idx = idx
            break

    class_headers = [
        header
        for idx, header in enumerate(headers)
        if idx != period_col_idx and header and not header.lower().startswith("col_")
    ]

    series: list[dict[str, Any]] = []
    for row in rows[header_index + 1 :]:
        cells = _row_to_cells(row)
        if not any(cell is not None and str(cell).strip() for cell in cells):
            continue

        if len(cells) < len(headers):
            cells = cells + [None] * (len(headers) - len(cells))

        period = _parse_period_label(
            cells[period_col_idx] if period_col_idx < len(cells) else None
        )
        if period is None:
            continue

        values: dict[str, float | None] = {}
        has_numeric = False
        for col_idx, header in enumerate(headers):
            if col_idx == period_col_idx:
                continue
            if header.lower().startswith("col_"):
                continue
            value = _coerce_float(cells[col_idx] if col_idx < len(cells) else None)
            values[header] = value
            if value is not None:
                has_numeric = True

        if has_numeric:
            series.append({"period": period, "values": values})

    series.sort(key=lambda item: item["period"])
    return {
        "headers": headers,
        "classes": class_headers,
        "series": series,
    }


def _extract_class_growth(
    series: list[dict[str, Any]], classes: list[str]
) -> list[dict[str, Any]]:
    growth: list[dict[str, Any]] = []
    for class_name in classes:
        points = [
            {"period": item["period"], "value": item.get("values", {}).get(class_name)}
            for item in series
            if item.get("values", {}).get(class_name) is not None
        ]
        if len(points) < 2:
            continue

        first = points[0]
        last = points[-1]
        delta = last["value"] - first["value"]
        pct = (
            (delta / first["value"] * 100.0)
            if first["value"] not in (None, 0)
            else None
        )
        growth.append(
            {
                "class": class_name,
                "start_period": first["period"],
                "end_period": last["period"],
                "start_value": first["value"],
                "end_value": last["value"],
                "growth_absolute": delta,
                "growth_percent": pct,
            }
        )

    growth.sort(
        key=lambda item: (
            item.get("growth_percent")
            if item.get("growth_percent") is not None
            else float("-inf")
        ),
        reverse=True,
    )
    return growth


def _extract_latest_ranking(
    series: list[dict[str, Any]], classes: list[str]
) -> list[dict[str, Any]]:
    if not series:
        return []

    latest = series[-1]
    latest_period = latest["period"]
    ranking: list[dict[str, Any]] = []
    for class_name in classes:
        value = latest.get("values", {}).get(class_name)
        if value is None:
            continue
        ranking.append({"class": class_name, "period": latest_period, "value": value})

    ranking.sort(key=lambda item: item["value"], reverse=True)
    return ranking


def _extract_class_series(
    series: list[dict[str, Any]], class_name: str
) -> list[dict[str, Any]]:
    points: list[dict[str, Any]] = []
    for item in series:
        value = item.get("values", {}).get(class_name)
        if value is None:
            continue
        points.append({"period": item["period"], "value": value})
    return points


def _build_sheet_summaries(file_payload: dict[str, Any]) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    for sheet in _normalize_sheet_payloads(file_payload):
        summaries.append(
            {
                "sheet_index": sheet["sheet_index"],
                "sheet_name": sheet["sheet_name"],
                "columns": sheet["columns"],
                "row_count": sheet["row_count"],
                "normalized_row_count": sheet["normalized_row_count"],
            }
        )
    return summaries


def _fetch_url_text(url: str) -> str:
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def _fetch_url_bytes(url: str) -> bytes:
    cached = _WORKBOOK_BYTES_CACHE.get(url)
    now = time()
    if cached and cached[0] > now:
        return cached[1]

    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=60) as response:
        payload = response.read()

    _WORKBOOK_BYTES_CACHE[url] = (now + WORKBOOK_BYTES_CACHE_TTL_SECONDS, payload)
    return payload


def _fetch_json(url: str) -> dict[str, Any]:
    request = Request(
        url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    )
    with urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8", errors="replace"))


def _parse_date_br_to_iso(raw_date: str) -> str | None:
    text = raw_date.strip()
    if not text:
        return None
    try:
        return datetime.strptime(text, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def _fetch_anbima_directory() -> list[dict[str, Any]]:
    payload = _fetch_json(ANBIMA_DIRECTORY_ENDPOINT)
    return payload.get("data", {}).get("attributes", {}).get("data", [])


def _get_anbima_directory_entry(
    site_path: str = "boletim-de-mercado-de-capitais",
) -> dict[str, Any] | None:
    for item in _fetch_anbima_directory():
        if item.get("site_path") == site_path:
            return item
    return None


def _fetch_anbima_collection(api_path: str) -> list[dict[str, Any]]:
    publications: list[dict[str, Any]] = []
    page = 1
    while True:
        url = (
            f"{ANBIMA_STRAPI_CMS_URL}{api_path}"
            f"?pagination[page]={page}&pagination[pageSize]=100&populate[template][populate]=*"
        )
        payload = _fetch_json(url)
        page_items = payload.get("data", [])
        publications.extend(page_items)
        meta = payload.get("meta", {}).get("pagination", {})
        if page >= meta.get("pageCount", 1):
            break
        page += 1
    return publications


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _map_anbima_publication(item: dict[str, Any], site_path: str) -> dict[str, Any]:
    attributes = _as_dict(item.get("attributes"))
    template = _as_dict(attributes.get("template"))
    attachment = _as_dict(
        _as_dict(_as_dict(template.get("attachment")).get("data")).get("attributes")
    )
    attachment_url = attachment.get("url")
    excel_url = (
        f"{ANBIMA_STRAPI_CMS_URL}{attachment_url}"
        if attachment_url
        else template.get("alternative_file_url")
    )
    published_source = template.get("display_date") or attributes.get("publishedAt")
    published_at = (
        published_source[:10]
        if isinstance(published_source, str) and len(published_source) >= 10
        else published_source
    )
    slug = template.get("slug")
    return {
        "id": item.get("id"),
        "title": template.get("title") or attributes.get("title"),
        "published_at": published_at,
        "detail_url": f"{ANBIMA_PUBLICATIONS_URL}/{slug}"
        if slug
        else ANBIMA_PUBLICATIONS_URL,
        "slug": slug,
        "excel_url": excel_url,
        "iframe_url": template.get("iframe"),
        "site_path": site_path,
    }


def fetch_anbima_publications() -> list[dict[str, Any]]:
    now = time()
    cached_data = _PUBLICATIONS_CACHE.get("data")
    cached_expires_at = _PUBLICATIONS_CACHE.get("expires_at", 0.0)
    if cached_data is not None and cached_expires_at > now:
        return deepcopy(cached_data)

    entry = _get_anbima_directory_entry()
    if entry is None or not entry.get("api_path"):
        return []
    publications = _fetch_anbima_collection(entry["api_path"])
    mapped = [
        _map_anbima_publication(item, entry["site_path"]) for item in publications
    ]
    mapped.sort(key=lambda item: item.get("published_at") or "", reverse=True)
    _PUBLICATIONS_CACHE["data"] = mapped
    _PUBLICATIONS_CACHE["expires_at"] = now + PUBLICATIONS_CACHE_TTL_SECONDS
    return deepcopy(mapped)


def _find_publication(
    publications: list[dict[str, Any]], published_at: str
) -> dict[str, Any] | None:
    if published_at:
        for publication in publications:
            if publication.get("published_at") == published_at:
                return publication
        return None

    return None


def parse_remote_xlsx_bytes(file_bytes: bytes, filename: str) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp_dir:
        temp_path = os.path.join(tmp_dir, filename)
        with open(temp_path, "wb") as temp_file:
            temp_file.write(file_bytes)

        workbook = pd.read_excel(temp_path, sheet_name=None, header=None)

        sheets: list[dict[str, Any]] = []
        normalized_records: list[dict[str, Any]] = []
        all_rows: list[dict[str, Any]] = []
        total_rows = 0

        for sheet_name, df_raw in workbook.items():
            df = _build_dataframe_with_detected_header(df_raw)
            json_rows = _rows_to_json_records(df)
            normalized_rows = _extract_normalized_records(df, sheet_name)
            total_rows += len(json_rows)
            normalized_records.extend(normalized_rows)
            all_rows.extend(_flatten_sheet_rows(sheet_name, json_rows))

            sheets.append(
                {
                    "sheet_name": sheet_name,
                    "columns": [str(column) for column in df.columns.tolist()],
                    "row_count": len(json_rows),
                    "normalized_row_count": len(normalized_rows),
                    "rows": json_rows,
                }
            )

        return {
            "filename": filename,
            "status": "success",
            "sheet_count": len(sheets),
            "total_rows": total_rows,
            "normalized_record_count": len(normalized_records),
            "normalized_records": normalized_records,
            "all_rows": all_rows,
            "sheets": sheets,
        }


def parse_anbima_publication(published_at: str) -> dict[str, Any]:
    publications = fetch_anbima_publications()
    publication = _find_publication(publications, published_at)
    if publication is None:
        return {
            "status": "error",
            "message": "Publication not found.",
            "available_publications": publications,
        }
    if not publication.get("excel_url"):
        return {
            "status": "error",
            "message": "Excel link not found for publication.",
            "publication": publication,
        }

    excel_url = publication["excel_url"]
    now = time()
    cached_parsed = _PARSED_WORKBOOK_CACHE.get(excel_url)
    if cached_parsed and cached_parsed[0] > now:
        parsed = deepcopy(cached_parsed[1])
    else:
        file_bytes = _fetch_url_bytes(excel_url)
        filename = excel_url.rstrip("/").split("/")[-1] or "anbima.xlsx"
        parsed_payload = parse_remote_xlsx_bytes(file_bytes, filename)
        _PARSED_WORKBOOK_CACHE[excel_url] = (
            now + PARSED_WORKBOOK_CACHE_TTL_SECONDS,
            parsed_payload,
        )
        parsed = deepcopy(parsed_payload)

    parsed["publication"] = publication
    return {"status": "success", "source": "anbima", "file": parsed}


def parse_xlsx_uploads(
    files: list[FileStorage], include_raw_rows: bool = True
) -> dict[str, Any]:
    if not files:
        return {"status": "error", "message": "No files were provided.", "files": []}

    parsed_files: list[dict[str, Any]] = []

    for upload in files:
        if not upload.filename:
            parsed_files.append(
                {
                    "filename": None,
                    "status": "error",
                    "message": "Uploaded file has no filename.",
                }
            )
            continue

        if not upload.filename.lower().endswith(".xlsx"):
            parsed_files.append(
                {
                    "filename": upload.filename,
                    "status": "error",
                    "message": "Only .xlsx files are supported.",
                }
            )
            continue

        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_path = os.path.join(tmp_dir, os.path.basename(upload.filename))
            upload.save(temp_path)

            try:
                workbook = pd.read_excel(temp_path, sheet_name=None, header=None)
            except Exception as exc:  # pragma: no cover
                parsed_files.append(
                    {
                        "filename": upload.filename,
                        "status": "error",
                        "message": f"Failed to parse file: {exc}",
                    }
                )
                continue

            sheets: list[dict[str, Any]] = []
            normalized_records: list[dict[str, Any]] = []
            all_rows: list[dict[str, Any]] = []
            total_rows = 0

            for sheet_name, df_raw in workbook.items():
                df = _build_dataframe_with_detected_header(df_raw)
                json_rows = _rows_to_json_records(df)
                normalized_rows = _extract_normalized_records(df, sheet_name)
                total_rows += len(json_rows)
                normalized_records.extend(normalized_rows)

                if include_raw_rows:
                    all_rows.extend(_flatten_sheet_rows(sheet_name, json_rows))

                sheet_payload = {
                    "sheet_name": sheet_name,
                    "columns": [str(column) for column in df.columns.tolist()],
                    "row_count": len(json_rows),
                    "normalized_row_count": len(normalized_rows),
                }
                if include_raw_rows:
                    sheet_payload["rows"] = json_rows
                sheets.append(sheet_payload)

            parsed_files.append(
                {
                    "filename": upload.filename,
                    "status": "success",
                    "sheet_count": len(sheets),
                    "total_rows": total_rows,
                    "normalized_record_count": len(normalized_records),
                    "normalized_records": normalized_records,
                    "all_rows": all_rows if include_raw_rows else [],
                    "sheets": sheets,
                }
            )

    ok_count = sum(item["status"] == "success" for item in parsed_files)
    return {
        "status": "success" if ok_count else "error",
        "processed_files": len(parsed_files),
        "successful_files": ok_count,
        "files": parsed_files,
    }


def parse_xlsx_file_path(file_path: str) -> dict[str, Any]:
    with open(file_path, "rb") as file_handle:
        upload = FileStorage(stream=file_handle, filename=os.path.basename(file_path))
        return parse_xlsx_uploads([upload], include_raw_rows=True)


def create_app():
    from flask import Flask, request

    app = Flask(__name__)

    def error_response(
        error_code: str,
        message: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
        path: str | None = None,
    ) -> tuple[dict[str, Any], int]:
        """Standardized error response format."""
        return (
            {
                "status": "error",
                "error_code": error_code,
                "message": message,
                "details": details or {},
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "path": path or request.path if request else "",
            },
            status_code,
        )

    def validate_query_params(model_class, query_args):
        """Validate query parameters using Pydantic model."""
        try:
            return model_class(**query_args)
        except ValidationError as e:
            errors = []
            for error in e.errors():
                field = ".".join(str(loc) for loc in error["loc"])
                errors.append({
                    "field": field,
                    "message": error["msg"],
                    "type": error["type"],
                    "input": error.get("input"),
                })
            return error_response(
                "VALIDATION_ERROR",
                "Invalid query parameters",
                400,
                {"validation_errors": errors}
            )

    def validate_path_params(model_class, **path_params):
        """Validate path parameters using Pydantic model."""
        try:
            return model_class(**path_params)
        except ValidationError as e:
            errors = []
            for error in e.errors():
                field = ".".join(str(loc) for loc in error["loc"])
                errors.append({
                    "field": field,
                    "message": error["msg"],
                    "type": error["type"],
                    "input": error.get("input"),
                })
            return error_response(
                "VALIDATION_ERROR",
                "Invalid path parameters",
                400,
                {"validation_errors": errors}
            )

    @app.get("/health")
    def health() -> tuple[dict[str, str], int]:
        return {"status": "ok"}, 200

    @app.get("/api/v1/openapi.json")
    def openapi_json():
        """Serve the OpenAPI 3.1 specification as JSON."""
        import json as _json
        import yaml as _yaml
        from pathlib import Path as _Path
        from flask import Response as _Response

        spec_path = _Path(__file__).resolve().parent.parent.parent / "docs" / "openapi.yaml"
        with open(spec_path, "r", encoding="utf-8") as fh:
            spec = _yaml.safe_load(fh)
        return _Response(
            _json.dumps(spec, ensure_ascii=False, indent=2),
            status=200,
            mimetype="application/json",
        )

    @app.get("/api/v1/openapi.yaml")
    def openapi_yaml():
        """Serve the OpenAPI 3.1 specification as YAML."""
        from pathlib import Path as _Path
        from flask import Response as _Response

        spec_path = _Path(__file__).resolve().parent.parent.parent / "docs" / "openapi.yaml"
        with open(spec_path, "r", encoding="utf-8") as fh:
            content = fh.read()
        return _Response(content, status=200, mimetype="application/yaml")

    @app.get("/api/v1/publications")
    def list_publications_v1():
        """List all available ANBIMA publications."""
        publications = fetch_anbima_publications()
        return (
            {
                "status": "success",
                "data": {
                    "publications": publications,
                    "count": len(publications),
                    "source_url": ANBIMA_PUBLICATIONS_URL,
                },
            },
            200,
        )

    @app.get("/api/v1/publications/<published_at>")
    def get_publication_v1(published_at: str):
        """Get full publication with all rows and normalized records."""
        # Validate path parameters
        path_validation = validate_path_params(PublishedAtPath, published_at=published_at)
        if isinstance(path_validation, tuple):  # Error response
            return path_validation
        
        # Validate query parameters
        query_validation = validate_query_params(PublicationQueryParams, request.args)
        if isinstance(query_validation, tuple):  # Error response
            return query_validation
        
        params = query_validation
        filters = {
            k: v for k, v in params.model_dump().items()
            if v is not None and k not in ["rows_offset", "rows_limit", "normalized_offset", "normalized_limit"]
        }

        response = parse_anbima_publication(published_at=published_at)
        if response["status"] != "success":
            return error_response(
                "PUBLICATION_NOT_FOUND",
                f"Publication not found for date {published_at}",
                404,
                {"published_at": published_at},
            )

        file_payload = response["file"]
        filtered_normalized = _apply_normalized_filters(
            file_payload.get("normalized_records", []), filters
        )
        paged_rows, rows_pagination = _slice_items(
            file_payload.get("all_rows", []), params.rows_offset, params.rows_limit
        )
        paged_normalized, normalized_pagination = _slice_items(
            filtered_normalized, params.normalized_offset, params.normalized_limit
        )

        return (
            {
                "status": "success",
                "data": {
                    "publication": file_payload.get("publication"),
                    "all_rows": paged_rows,
                    "all_rows_pagination": rows_pagination,
                    "normalized_records": paged_normalized,
                    "normalized_pagination": normalized_pagination,
                    "applied_filters": filters,
                },
            },
            200,
        )

    @app.get("/api/v1/publications/<published_at>/sheets")
    def list_publication_sheets_v1(published_at: str):
        """List all sheets in a publication."""
        response = parse_anbima_publication(published_at=published_at)
        if response["status"] != "success":
            return error_response(
                "PUBLICATION_NOT_FOUND",
                f"Publication not found for date {published_at}",
                404,
                {"published_at": published_at},
            )

        file_payload = response["file"]
        file_payload["sheet_summaries"] = _build_sheet_summaries(file_payload)
        file_payload.pop("normalized_records", None)
        file_payload.pop("all_rows", None)

        return (
            {
                "status": "success",
                "data": {
                    "publication": file_payload.get("publication"),
                    "sheets": file_payload.get("sheet_summaries", []),
                },
            },
            200,
        )

    @app.get("/api/v1/publications/<published_at>/sheets/<sheet_id>")
    def get_publication_sheet_v1(published_at: str, sheet_id: str):
        """Get a specific sheet from a publication (sheet_id can be name or index)."""
        # Validate path parameters
        path_validation = validate_path_params(PublishedAtPath, published_at=published_at)
        if isinstance(path_validation, tuple):
            return path_validation
        
        sheet_path_validation = validate_path_params(SheetIdPath, sheet_id=sheet_id)
        if isinstance(sheet_path_validation, tuple):
            return sheet_path_validation
        
        # Validate query parameters
        query_validation = validate_query_params(SheetQueryParams, request.args)
        if isinstance(query_validation, tuple):
            return query_validation
        
        params = query_validation
        filters = {"columns": params.columns, "text": params.text}
        filters = {k: v for k, v in filters.items() if v is not None}

        response = parse_anbima_publication(published_at=published_at)
        if response["status"] != "success":
            return error_response(
                "PUBLICATION_NOT_FOUND",
                f"Publication not found for date {published_at}",
                404,
                {"published_at": published_at},
            )

        file_payload = response["file"]
        sheet_name = None
        sheet_index = None

        # Try to parse sheet_id as index first
        parsed_index = _parse_non_negative_int(sheet_id, -1)
        if parsed_index >= 0:
            sheet_index = parsed_index
        else:
            sheet_name = sheet_id

        sheet_payload = _find_sheet_payload(
            _normalize_sheet_payloads(file_payload), sheet_name, sheet_index
        )
        if sheet_payload is None:
            return error_response(
                "SHEET_NOT_FOUND",
                f"Sheet {sheet_id} not found in publication",
                404,
                {"published_at": published_at, "sheet_id": sheet_id},
            )

        filtered_normalized = _apply_normalized_filters(
            sheet_payload["normalized_records"], filters
        )
        paged_rows, rows_pagination = _slice_items(
            sheet_payload["rows"], params.rows_offset, params.rows_limit
        )
        paged_normalized, normalized_pagination = _slice_items(
            filtered_normalized, params.normalized_offset, params.normalized_limit
        )
        treated_rows = [row.get("data", row) for row in paged_rows]
        response_rows = treated_rows if params.data_only else paged_rows

        return (
            {
                "status": "success",
                "data": {
                    "publication": file_payload.get("publication"),
                    "sheet": {
                        "sheet_index": sheet_payload["sheet_index"],
                        "sheet_name": sheet_payload["sheet_name"],
                        "columns": sheet_payload["columns"],
                        "row_count": sheet_payload["row_count"],
                        "normalized_row_count": sheet_payload["normalized_row_count"],
                        "rows": response_rows,
                        "rows_mode": "data_only" if params.data_only else "wrapped",
                        "rows_pagination": rows_pagination,
                        "normalized_records": paged_normalized,
                        "normalized_pagination": normalized_pagination,
                    },
                    "applied_filters": filters,
                },
            },
            200,
        )

    @app.get("/api/v1/publications/<published_at>/sheets/<sheet_id>/treated")
    def get_treated_sheet_v1(published_at: str, sheet_id: str):
        """Get treated (data-only) rows from a sheet."""
        rows_offset = _parse_non_negative_int(request.args.get("rows_offset"), 0)
        rows_limit = (
            _parse_non_negative_int(request.args.get("rows_limit"), 1000) or 1000
        )

        response = parse_anbima_publication(published_at=published_at)
        if response["status"] != "success":
            return error_response(
                "PUBLICATION_NOT_FOUND",
                f"Publication not found for date {published_at}",
                404,
                {"published_at": published_at},
            )

        file_payload = response["file"]
        sheet_name = None
        sheet_index = None

        parsed_index = _parse_non_negative_int(sheet_id, -1)
        if parsed_index >= 0:
            sheet_index = parsed_index
        else:
            sheet_name = sheet_id

        sheet_payload = _find_sheet_payload(
            _normalize_sheet_payloads(file_payload), sheet_name, sheet_index
        )
        if sheet_payload is None:
            return error_response(
                "SHEET_NOT_FOUND",
                f"Sheet {sheet_id} not found in publication",
                404,
                {"published_at": published_at, "sheet_id": sheet_id},
            )

        paged_rows, rows_pagination = _slice_items(
            sheet_payload["rows"], rows_offset, rows_limit
        )
        treated_rows = [row.get("data", row) for row in paged_rows]

        return (
            {
                "status": "success",
                "data": {
                    "publication": file_payload.get("publication"),
                    "sheet": {
                        "sheet_index": sheet_payload["sheet_index"],
                        "sheet_name": sheet_payload["sheet_name"],
                        "columns": sheet_payload["columns"],
                        "row_count": sheet_payload["row_count"],
                        "rows": treated_rows,
                        "rows_mode": "data_only",
                        "rows_pagination": rows_pagination,
                    },
                },
            },
            200,
        )

    def _get_analysis_dataset_v1(published_at: str, sheet_id: str):
        """Helper to load analysis dataset. Returns (dataset, error_response)."""
        response = parse_anbima_publication(published_at=published_at)
        if response["status"] != "success":
            return None, error_response(
                "PUBLICATION_NOT_FOUND",
                f"Publication not found for date {published_at}",
                404,
                {"published_at": published_at},
            )

        file_payload = response["file"]
        sheet_name = None
        sheet_index = None

        parsed_index = _parse_non_negative_int(sheet_id, -1)
        if parsed_index >= 0:
            sheet_index = parsed_index
        else:
            sheet_name = sheet_id

        sheet_payload = _find_sheet_payload(
            _normalize_sheet_payloads(file_payload), sheet_name, sheet_index
        )
        if sheet_payload is None:
            return None, error_response(
                "SHEET_NOT_FOUND",
                f"Sheet {sheet_id} not found in publication",
                404,
                {"published_at": published_at, "sheet_id": sheet_id},
            )

        dataset = _build_sheet_time_series(sheet_payload)
        return {
            "publication": file_payload.get("publication"),
            "sheet": {
                "sheet_index": sheet_payload["sheet_index"],
                "sheet_name": sheet_payload["sheet_name"],
            },
            "dataset": dataset,
        }, None

    @app.get("/api/v1/publications/<published_at>/sheets/<sheet_id>/analysis/growth")
    def analysis_growth_v1(published_at: str, sheet_id: str):
        """Get class growth analysis."""
        data, err = _get_analysis_dataset_v1(published_at, sheet_id)
        if err:
            return err

        growth = _extract_class_growth(
            data["dataset"]["series"], data["dataset"]["classes"]
        )
        return (
            {
                "status": "success",
                "data": {
                    "publication": data["publication"],
                    "sheet": data["sheet"],
                    "metric": "class_growth",
                    "items": growth,
                },
            },
            200,
        )

    @app.get("/api/v1/publications/<published_at>/sheets/<sheet_id>/analysis/ranking")
    def analysis_ranking_v1(published_at: str, sheet_id: str):
        """Get latest ranking analysis."""
        data, err = _get_analysis_dataset_v1(published_at, sheet_id)
        if err:
            return err

        ranking = _extract_latest_ranking(
            data["dataset"]["series"], data["dataset"]["classes"]
        )
        return (
            {
                "status": "success",
                "data": {
                    "publication": data["publication"],
                    "sheet": data["sheet"],
                    "metric": "latest_ranking",
                    "items": ranking,
                },
            },
            200,
        )

    @app.get("/api/v1/publications/<published_at>/sheets/<sheet_id>/analysis/series")
    def analysis_series_v1(published_at: str, sheet_id: str):
        """Get class series analysis."""
        # Validate path parameters
        path_validation = validate_path_params(PublishedAtPath, published_at=published_at)
        if isinstance(path_validation, tuple):
            return path_validation
        
        sheet_path_validation = validate_path_params(SheetIdPath, sheet_id=sheet_id)
        if isinstance(sheet_path_validation, tuple):
            return sheet_path_validation
        
        # Validate query parameters
        query_validation = validate_query_params(AnalysisSeriesParams, request.args)
        if isinstance(query_validation, tuple):
            return query_validation
        
        params = query_validation

        data, err = _get_analysis_dataset_v1(published_at, sheet_id)
        if err:
            return err

        classes = data["dataset"]["classes"]
        canonical_class = None
        lookup = params.class_name.strip().lower()
        for candidate in classes:
            if candidate.strip().lower() == lookup:
                canonical_class = candidate
                break
        if canonical_class is None:
            return error_response(
                "CLASS_NOT_FOUND",
                f"Class '{params.class_name}' not found in sheet",
                400,
                {"class_name": params.class_name, "available_classes": classes},
            )

        series = _extract_class_series(data["dataset"]["series"], canonical_class)
        return (
            {
                "status": "success",
                "data": {
                    "publication": data["publication"],
                    "sheet": data["sheet"],
                    "metric": "class_series",
                    "class_name": canonical_class,
                    "items": series,
                },
            },
            200,
        )

    @app.get("/api/v1/publications/<published_at>/sheets/<sheet_id>/analysis/dashboard")
    def analysis_dashboard_v1(published_at: str, sheet_id: str):
        """Get comprehensive dashboard with growth, ranking, and series."""
        requested_class_name = request.args.get("class_name")

        data, err = _get_analysis_dataset_v1(published_at, sheet_id)
        if err:
            return err

        dataset = data["dataset"]
        growth = _extract_class_growth(dataset["series"], dataset["classes"])
        ranking = _extract_latest_ranking(dataset["series"], dataset["classes"])

        selected_class = requested_class_name
        if selected_class:
            selected_class = next(
                (
                    candidate
                    for candidate in dataset["classes"]
                    if candidate.strip().lower() == selected_class.strip().lower()
                ),
                None,
            )
            if selected_class is None:
                return error_response(
                    "CLASS_NOT_FOUND",
                    f"Class '{requested_class_name}' not found in sheet",
                    400,
                    {
                        "class_name": requested_class_name,
                        "available_classes": dataset["classes"],
                    },
                )
        elif growth:
            selected_class = growth[0]["class"]
        elif ranking:
            selected_class = ranking[0]["class"]

        selected_series = (
            _extract_class_series(dataset["series"], selected_class)
            if selected_class
            else []
        )

        return (
            {
                "status": "success",
                "data": {
                    "publication": data["publication"],
                    "sheet": data["sheet"],
                    "metric": "dashboard",
                    "summary": {
                        "classes_count": len(dataset["classes"]),
                        "periods_count": len(dataset["series"]),
                        "selected_class": selected_class,
                    },
                    "growth": growth[:5],
                    "ranking": ranking[:10],
                    "series": selected_series,
                },
            },
            200,
        )

    return app
