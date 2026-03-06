"""Integration tests for the API endpoints (graph and import)."""

import json
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

from app.models import Report, ReportVersion, VersionReference  # ensure models are registered
from app.main import app
from app.db import get_session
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


@pytest.fixture()
def client():
    """Create a test client with an in-memory database."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    def override_session():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[get_session] = override_session
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c, engine
    app.dependency_overrides.clear()


class TestGraphEndpoint:
    """Test GET /api/graph."""

    def test_empty_graph(self, client):
        c, _ = client
        res = c.get("/api/graph")
        assert res.status_code == 200
        data = res.json()
        assert data == {"nodes": [], "links": []}

    def test_graph_with_data(self, client):
        c, engine = client
        with Session(engine) as s:
            import_reports([
                _make_record("EDNS_0000000001"),
                _make_record("EDNS_0000000002", references=[
                    {"doc_number": "EDNS_0000000001", "version": "1.0"}
                ]),
            ], s)

        res = c.get("/api/graph")
        assert res.status_code == 200
        data = res.json()
        assert len(data["nodes"]) == 2
        assert len(data["links"]) == 1

    def test_graph_node_shape(self, client):
        c, engine = client
        with Session(engine) as s:
            import_reports([_make_record("EDNS_0000000001")], s)

        res = c.get("/api/graph")
        node = res.json()["nodes"][0]
        assert node["id"] == "EDNS_0000000001#v1.0"
        assert node["doc_number"] == "EDNS_0000000001"
        assert node["title"] == "Test"
        assert node["version"] == "1.0"
        assert node["authors"] == "Test Author"
        assert node["issued_date"] == "2024-01-15"
        assert node["summary"] == "A test summary"
        assert "pk" in node
        assert "report_id" in node


class TestImportEndpoint:
    """Test POST /api/import."""

    def test_import_valid_json(self, client):
        c, _ = client
        records = [
            _make_record("EDNS_0000000001"),
            _make_record("EDNS_0000000002"),
        ]
        data = json.dumps(records).encode()
        res = c.post(
            "/api/import?truncate=false",
            files={"file": ("test.json", data, "application/json")},
        )
        assert res.status_code == 200
        result = res.json()
        assert result["imported_papers"] == 2
        assert result["imported_references"] == 0

    def test_import_non_json_rejected(self, client):
        c, _ = client
        res = c.post(
            "/api/import",
            files={"file": ("test.txt", b"not json", "text/plain")},
        )
        assert res.status_code == 400

    def test_import_invalid_json_content(self, client):
        c, _ = client
        res = c.post(
            "/api/import",
            files={"file": ("test.json", b"not valid json", "application/json")},
        )
        assert res.status_code == 400

    def test_import_non_array_rejected(self, client):
        c, _ = client
        res = c.post(
            "/api/import",
            files={"file": ("test.json", b'{"key": "value"}', "application/json")},
        )
        assert res.status_code == 400

    def test_import_with_truncate(self, client):
        c, engine = client
        # First import
        with Session(engine) as s:
            import_reports([_make_record("EDNS_0000000001")], s)

        # Second import with truncate
        records = [_make_record("EDNS_0000000002")]
        data = json.dumps(records).encode()
        res = c.post(
            "/api/import?truncate=true",
            files={"file": ("test.json", data, "application/json")},
        )
        assert res.status_code == 200

        # Verify only new data exists
        graph = c.get("/api/graph").json()
        doc_numbers = [n["doc_number"] for n in graph["nodes"]]
        assert "EDNS_0000000002" in doc_numbers
