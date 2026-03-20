#!/usr/bin/env python3
"""
Validation Test Script

Demonstrates Pydantic validation without requiring full API dependencies.
Tests validation models directly to ensure they work correctly.
"""

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field, validator, ValidationError


# Pydantic Models (copied from xlsx_api.py for standalone testing)

class PaginationParams(BaseModel):
    """Pagination query parameters."""

    offset: int = Field(default=0, ge=0, description="Offset for pagination")
    limit: int = Field(
        default=1000, ge=1, le=10000, description="Limit for results per page"
    )

    class Config:
        str_strip_whitespace = True


class PublicationQueryParams(BaseModel):
    """Query parameters for publication endpoint."""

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

    class Config:
        str_strip_whitespace = True


class PublishedAtPath(BaseModel):
    """Path parameter validation for published_at."""

    published_at: str = Field(
        ..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="Publication date (YYYY-MM-DD)"
    )

    @validator("published_at")
    def validate_date_format(cls, v):
        """Validate that the date is a valid ISO date."""
        try:
            datetime.fromisoformat(v)
        except ValueError:
            raise ValueError("Invalid date format. Expected YYYY-MM-DD")
        return v


class AnalysisSeriesParams(BaseModel):
    """Query parameters for class series analysis."""

    class_name: str = Field(..., min_length=1, description="Asset class name (required)")

    class Config:
        str_strip_whitespace = True


# Test Functions

def test_pagination_valid():
    """Test valid pagination parameters."""
    params = PaginationParams(offset=0, limit=100)
    assert params.offset == 0
    assert params.limit == 100
    print("✓ Valid pagination parameters")


def test_pagination_defaults():
    """Test pagination defaults."""
    params = PaginationParams()
    assert params.offset == 0
    assert params.limit == 1000
    print("✓ Pagination defaults work")


def test_pagination_invalid_negative():
    """Test invalid negative offset."""
    try:
        PaginationParams(offset=-10, limit=100)
        assert False, "Should have raised ValidationError"
    except ValidationError as e:
        errors = e.errors()
        assert len(errors) == 1
        assert errors[0]["loc"] == ("offset",)
        assert "greater than or equal to 0" in errors[0]["msg"]
        print("✓ Negative offset rejected")


def test_pagination_invalid_limit_too_high():
    """Test invalid limit exceeding maximum."""
    try:
        PaginationParams(offset=0, limit=50000)
        assert False, "Should have raised ValidationError"
    except ValidationError as e:
        errors = e.errors()
        assert len(errors) == 1
        assert errors[0]["loc"] == ("limit",)
        assert "less than or equal to 10000" in errors[0]["msg"]
        print("✓ Limit exceeding 10000 rejected")


def test_pagination_invalid_limit_too_low():
    """Test invalid limit below minimum."""
    try:
        PaginationParams(offset=0, limit=0)
        assert False, "Should have raised ValidationError"
    except ValidationError as e:
        errors = e.errors()
        assert len(errors) == 1
        assert errors[0]["loc"] == ("limit",)
        assert "greater than or equal to 1" in errors[0]["msg"]
        print("✓ Limit below 1 rejected")


def test_published_at_valid():
    """Test valid date format."""
    params = PublishedAtPath(published_at="2026-03-20")
    assert params.published_at == "2026-03-20"
    print("✓ Valid date format accepted")


def test_published_at_invalid_format():
    """Test invalid date format."""
    try:
        PublishedAtPath(published_at="20-03-2026")
        assert False, "Should have raised ValidationError"
    except ValidationError as e:
        errors = e.errors()
        assert len(errors) >= 1
        print("✓ Invalid date format (DD-MM-YYYY) rejected")


def test_published_at_invalid_date():
    """Test invalid date value."""
    try:
        PublishedAtPath(published_at="2026-02-30")  # February 30th doesn't exist
        assert False, "Should have raised ValidationError"
    except ValidationError as e:
        errors = e.errors()
        assert len(errors) >= 1
        print("✓ Invalid date value (Feb 30) rejected")


def test_publication_query_valid():
    """Test valid publication query parameters."""
    params = PublicationQueryParams(
        rows_offset=10,
        rows_limit=50,
        columns="col1,col2",
        text="search term",
        month="2026-03",
        issuer="ANBIMA"
    )
    assert params.rows_offset == 10
    assert params.rows_limit == 50
    assert params.columns == "col1,col2"
    assert params.month == "2026-03"
    print("✓ Valid publication query parameters")


def test_publication_query_invalid_month():
    """Test invalid month format."""
    try:
        PublicationQueryParams(month="03-2026")  # Wrong format
        assert False, "Should have raised ValidationError"
    except ValidationError as e:
        errors = e.errors()
        assert len(errors) >= 1
        print("✓ Invalid month format rejected")


def test_analysis_series_valid():
    """Test valid class_name parameter."""
    params = AnalysisSeriesParams(class_name="RF")
    assert params.class_name == "RF"
    print("✓ Valid class_name accepted")


def test_analysis_series_missing():
    """Test missing required class_name parameter."""
    try:
        AnalysisSeriesParams()
        assert False, "Should have raised ValidationError"
    except ValidationError as e:
        errors = e.errors()
        assert len(errors) >= 1
        assert errors[0]["loc"] == ("class_name",)
        err_type = errors[0]["type"]
        # Pydantic v1 uses "value_error.missing", Pydantic v2 uses "missing"; accept both
        assert err_type in ("missing", "value_error.missing")
        print("✓ Missing class_name rejected")


def test_analysis_series_empty():
    """Test empty class_name parameter."""
    try:
        AnalysisSeriesParams(class_name="")
        assert False, "Should have raised ValidationError"
    except ValidationError as e:
        errors = e.errors()
        assert len(errors) >= 1
        print("✓ Empty class_name rejected")


def test_type_coercion():
    """Test that Pydantic coerces string numbers to integers."""
    params = PaginationParams(offset="10", limit="100")  # Strings instead of ints
    assert params.offset == 10
    assert params.limit == 100
    assert isinstance(params.offset, int)
    assert isinstance(params.limit, int)
    print("✓ String-to-int type coercion works")


def format_validation_error(e: ValidationError) -> dict:
    """Format validation error for JSON response simulation."""
    errors = []
    for error in e.errors():
        field = ".".join(str(loc) for loc in error["loc"])
        errors.append({
            "field": field,
            "message": error["msg"],
            "type": error["type"],
            "input": error.get("input"),
        })
    
    return {
        "status": "error",
        "error_code": "VALIDATION_ERROR",
        "message": "Invalid query parameters",
        "details": {"validation_errors": errors},
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "path": "/api/v1/test"
    }


def test_error_formatting():
    """Test that validation errors format correctly."""
    try:
        PaginationParams(offset=-10, limit=50000)
    except ValidationError as e:
        error_response = format_validation_error(e)
        assert error_response["status"] == "error"
        assert error_response["error_code"] == "VALIDATION_ERROR"
        assert len(error_response["details"]["validation_errors"]) == 2  # Both offset and limit invalid
        print("✓ Error formatting matches API format")


if __name__ == "__main__":
    print("=" * 60)
    print("ANBIMA API Pydantic Validation Tests")
    print("=" * 60)
    print()
    
    # Run all tests
    test_pagination_valid()
    test_pagination_defaults()
    test_pagination_invalid_negative()
    test_pagination_invalid_limit_too_high()
    test_pagination_invalid_limit_too_low()
    print()
    
    test_published_at_valid()
    test_published_at_invalid_format()
    test_published_at_invalid_date()
    print()
    
    test_publication_query_valid()
    test_publication_query_invalid_month()
    print()
    
    test_analysis_series_valid()
    test_analysis_series_missing()
    test_analysis_series_empty()
    print()
    
    test_type_coercion()
    test_error_formatting()
    print()
    
    print("=" * 60)
    print("✅ All validation tests passed!")
    print("=" * 60)
