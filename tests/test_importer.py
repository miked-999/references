"""Tests for the import service (app.services.importer)."""

import pytest
from sqlmodel import select

from app.models import Report, ReportVersion, VersionReference
from app.services.importer import import_reports


def _make_record(doc_number, version="1.0", title="Test", references=None):
    return {
        "doc_number": doc_number,
        "title": title,
        "author": "Test Author",
        "issued_date": "2024-01-15",
        "version": version,
        "summary": "A test summary",
        "references": references or [],
    }


class TestBasicImport:
    """Test basic import functionality."""

    def test_import_single_report(self, session):
        records = [_make_record("EDNS_0000000001")]
        versions, refs = import_reports(records, session)
        assert versions == 1
        assert refs == 0
        # Verify DB state
        report = session.exec(select(Report)).first()
        assert report is not None
        assert report.doc_number == "EDNS_0000000001"

    def test_import_multiple_reports(self, session):
        records = [
            _make_record("EDNS_0000000001"),
            _make_record("EDNS_0000000002"),
            _make_record("EDNS_0000000003"),
        ]
        versions, refs = import_reports(records, session)
        assert versions == 3

    def test_import_with_references(self, session):
        records = [
            _make_record("EDNS_0000000001"),
            _make_record("EDNS_0000000002", references=[
                {"doc_number": "EDNS_0000000001", "version": "1.0"}
            ]),
        ]
        versions, refs = import_reports(records, session)
        assert versions == 2
        assert refs == 1

    def test_import_skips_records_without_doc_number(self, session):
        records = [
            {"title": "No Doc Number"},
            _make_record("EDNS_0000000001"),
        ]
        versions, refs = import_reports(records, session)
        assert versions == 1


class TestUpsert:
    """Test upsert behavior on re-import."""

    def test_reimport_updates_metadata(self, session):
        records1 = [_make_record("EDNS_0000000001", title="Original")]
        import_reports(records1, session)

        records2 = [_make_record("EDNS_0000000001", title="Updated")]
        import_reports(records2, session)

        rv = session.exec(select(ReportVersion)).first()
        assert rv.title == "Updated"

    def test_reimport_same_doc_different_version(self, session):
        records = [
            _make_record("EDNS_0000000001", version="1.0"),
            _make_record("EDNS_0000000001", version="2.0", title="V2"),
        ]
        versions, _ = import_reports(records, session)
        assert versions == 2
        reports = session.exec(select(Report)).all()
        assert len(reports) == 1  # same report, two versions


class TestReferenceResolution:
    """Test reference resolution edge cases."""

    def test_external_refs_ignored(self, session):
        records = [
            _make_record("EDNS_0000000001", references=[
                {"external": "URL:https://example.com/123"}
            ]),
        ]
        versions, refs = import_reports(records, session)
        assert refs == 0

    def test_self_reference_excluded(self, session):
        records = [
            _make_record("EDNS_0000000001", references=[
                {"doc_number": "EDNS_0000000001", "version": "1.0"}
            ]),
        ]
        versions, refs = import_reports(records, session)
        assert refs == 0

    def test_unknown_reference_skipped(self, session):
        records = [
            _make_record("EDNS_0000000001", references=[
                {"doc_number": "EDNS_NONEXISTENT", "version": "1.0"}
            ]),
        ]
        versions, refs = import_reports(records, session)
        assert refs == 0

    def test_legacy_string_ref_resolved(self, session):
        """Legacy string refs (just doc_number) resolve to the highest known version."""
        records = [
            _make_record("EDNS_0000000001", version="1.0"),
            _make_record("EDNS_0000000001", version="2.0"),
            _make_record("EDNS_0000000002", references=["EDNS_0000000001"]),
        ]
        versions, refs = import_reports(records, session)
        # Should resolve to version 2.0 of EDNS_0000000001
        assert refs == 1
        vref = session.exec(select(VersionReference)).first()
        target = session.get(ReportVersion, vref.target_version_id)
        assert target.version == "2.0"


class TestTruncate:
    """Test truncate mode."""

    def test_truncate_clears_existing_data(self, session):
        records1 = [_make_record("EDNS_0000000001")]
        import_reports(records1, session)

        records2 = [_make_record("EDNS_0000000002")]
        import_reports(records2, session, truncate=True)

        reports = session.exec(select(Report)).all()
        assert len(reports) == 1
        assert reports[0].doc_number == "EDNS_0000000002"


class TestVersionNormalizationInImport:
    """Test that version normalization is applied during import."""

    def test_integer_version_normalized(self, session):
        records = [_make_record("EDNS_0000000001", version=2)]
        import_reports(records, session)
        rv = session.exec(select(ReportVersion)).first()
        assert rv.version == "2.0"

    def test_date_parsing(self, session):
        from datetime import date
        records = [_make_record("EDNS_0000000001")]
        import_reports(records, session)
        rv = session.exec(select(ReportVersion)).first()
        assert rv.issued_date == date(2024, 1, 15)
        assert rv.year == 2024
