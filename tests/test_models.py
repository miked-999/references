"""Tests for version normalization and date parsing utilities in the importer."""

import pytest
from app.services.importer import _normalize_version, _parse_date, _version_key


class TestNormalizeVersion:
    """Test _normalize_version handles all input variants correctly."""

    def test_none_defaults_to_1_0(self):
        assert _normalize_version(None) == "1.0"

    def test_integer(self):
        assert _normalize_version(2) == "2.0"

    def test_float(self):
        assert _normalize_version(1.0) == "1.0"
        assert _normalize_version(2.3) == "2.3"

    def test_string_digit_only(self):
        assert _normalize_version("3") == "3.0"

    def test_string_normal(self):
        assert _normalize_version("2.1") == "2.1"

    def test_string_with_leading_zeros(self):
        assert _normalize_version("02.03") == "2.3"

    def test_string_with_whitespace(self):
        assert _normalize_version("  1  ") == "1.0"

    def test_malformed_string_defaults(self):
        assert _normalize_version("abc") == "1.0"

    def test_empty_string_defaults(self):
        assert _normalize_version("") == "1.0"


class TestParseDate:
    """Test _parse_date handles valid and invalid dates."""

    def test_valid_date(self):
        from datetime import date
        assert _parse_date("2023-01-15") == date(2023, 1, 15)

    def test_empty_string(self):
        assert _parse_date("") is None

    def test_malformed_date(self):
        assert _parse_date("not-a-date") is None

    def test_invalid_date_values(self):
        assert _parse_date("2023-13-01") is None


class TestVersionKey:
    """Test _version_key returns correct sort tuple."""

    def test_normal(self):
        assert _version_key("2.1") == (2, 1)

    def test_zero(self):
        assert _version_key("0.0") == (0, 0)

    def test_malformed(self):
        assert _version_key("abc") == (0, 0)

    def test_ordering(self):
        versions = ["1.0", "2.1", "1.3", "2.0"]
        sorted_versions = sorted(versions, key=_version_key)
        assert sorted_versions == ["1.0", "1.3", "2.0", "2.1"]
