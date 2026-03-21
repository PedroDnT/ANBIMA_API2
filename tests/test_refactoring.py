#!/usr/bin/env python3
"""Test refactored v1 API endpoints"""

import sys
from pathlib import Path

# Add src/ to path for imports
ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
sys.path.insert(0, str(SRC_DIR))

from anbima_api import create_app


def test_endpoints():
    app = create_app()
    client = app.test_client()

    print("=" * 70)
    print("ANBIMA API v1 Refactoring Tests")
    print("=" * 70)

    # Test 1: Health check
    print("\n✓ Test 1: Health check")
    r = client.get("/health")
    print(f"  Status: {r.status_code}")
    data = r.get_json()
    assert data.get("status") == "ok", "Health check failed"
    print(f"  Response: {data}")

    # Test 2: List publications (v1)
    print("\n✓ Test 2: List publications (v1)")
    r = client.get("/api/v1/publications")
    print(f"  Status: {r.status_code}")
    data = r.get_json()
    assert data.get("status") == "success", "Publications endpoint failed"
    assert "data" in data, "Missing 'data' key in response"
    count = len(data.get("data", {}).get("publications", []))
    print(f"  Publications count: {count}")

    if count > 0:
        pub_date = data["data"]["publications"][0]["published_at"]
        print(f"  Latest publication: {pub_date}")

        # Test 3: Get publication sheets (v1)
        print(f"\n✓ Test 3: Get sheets for publication {pub_date}")
        r = client.get(f"/api/v1/publications/{pub_date}/sheets")
        print(f"  Status: {r.status_code}")
        data = r.get_json()
        assert data.get("status") == "success", "Sheets endpoint failed"
        sheets = data.get("data", {}).get("sheets", [])
        print(f"  Sheets count: {len(sheets)}")

        if sheets:
            sheet_name = sheets[0]["sheet_name"]
            print(f"  First sheet: {sheet_name}")

            # Test 4: Get sheet data (v1)
            print(f"\n✓ Test 4: Get sheet data (v1) - {sheet_name}")
            r = client.get(
                f"/api/v1/publications/{pub_date}/sheets/{sheet_name}?rows_limit=5"
            )
            print(f"  Status: {r.status_code}")
            data = r.get_json()
            assert data.get("status") == "success", "Sheet endpoint failed"
            print(f"  Response has 'data' key: {'data' in data}")

            # Test 5: Get treated sheet (v1)
            print("\n✓ Test 5: Get treated sheet (v1)")
            r = client.get(
                f"/api/v1/publications/{pub_date}/sheets/{sheet_name}/treated?rows_limit=5"
            )
            print(f"  Status: {r.status_code}")
            data = r.get_json()
            assert data.get("status") == "success", "Treated sheet endpoint failed"
            sheet_data = data.get("data", {}).get("sheet", {})
            print(f"  Sheet rows_mode: {sheet_data.get('rows_mode')}")
            assert sheet_data.get("rows_mode") == "data_only", "Expected data_only mode"

            # Test 6: Error handling - invalid sheet
            print("\n✓ Test 6: Error handling - invalid sheet")
            r = client.get(f"/api/v1/publications/{pub_date}/sheets/INVALID_SHEET")
            print(f"  Status: {r.status_code}")
            data = r.get_json()
            assert data.get("status") == "error", "Expected error response"
            assert data.get("error_code") == "SHEET_NOT_FOUND", (
                "Expected SHEET_NOT_FOUND error"
            )
            assert "timestamp" in data, "Missing timestamp in error"
            assert "path" in data, "Missing path in error"
            print(f"  Error code: {data.get('error_code')}")
            print(f"  Error message: {data.get('message')}")

            # Test 7: Error handling - missing parameter
            print("\n✓ Test 7: Error handling - missing parameter")
            r = client.get(
                f"/api/v1/publications/{pub_date}/sheets/{sheet_name}/analysis/series"
            )
            print(f"  Status: {r.status_code}")
            data = r.get_json()
            assert data.get("status") == "error", "Expected error response"
            assert data.get("error_code") == "VALIDATION_ERROR", (
                "Expected VALIDATION_ERROR when required query param is absent"
            )
            print(f"  Error code: {data.get('error_code')}")

            # Test 8: Check response structure standardization
            print("\n✓ Test 8: Response structure validation")
            r = client.get("/api/v1/publications")
            data = r.get_json()
            assert "status" in data, "Missing 'status'"
            assert "data" in data, "Missing 'data'"
            print("  ✓ Success response has standardized structure")

            r = client.get(f"/api/v1/publications/{pub_date}/sheets/INVALID")
            data = r.get_json()
            assert "status" in data and data["status"] == "error", (
                "Missing error status"
            )
            assert "error_code" in data, "Missing error_code"
            assert "message" in data, "Missing message"
            assert "details" in data, "Missing details"
            assert "timestamp" in data, "Missing timestamp"
            assert "path" in data, "Missing path"
            print("  ✓ Error response has standardized structure")

    print("\n" + "=" * 70)
    print("✅ All tests passed! Refactoring successful.")
    print("=" * 70)


if __name__ == "__main__":
    test_endpoints()
