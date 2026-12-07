"""Contract and reconciliation tests against the real processed artifacts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient


def test_health_reports_ready_artifacts(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["artifactsLoaded"] is True
    assert body["modelValidated"] is True
    assert body["customers"] == 4338
    assert all(body["checks"].values())
    assert list(body["checks"]) == ["artifacts", "modelAssignments", "reconciliation"]


def test_openapi_exposes_nine_operations_plus_health(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    assert {
        "/api/v1/meta",
        "/api/v1/dashboard",
        "/api/v1/segments",
        "/api/v1/segments/{cluster}",
        "/api/v1/customers",
        "/api/v1/customers/{customer_id}",
        "/api/v1/stability",
        "/api/v1/insights",
        "/api/v1/methodology",
        "/api/v1/health",
    } == set(paths)


def test_meta_matches_artifacts(client: TestClient, project_root: Path) -> None:
    body = client.get("/api/v1/meta").json()
    assert body["mode"] == "api"
    assert body["dataset"] == {
        "name": "UCI Online Retail (ID 352)",
        "id": 352,
        "doi": "https://doi.org/10.24432/C5BW33",
        "licence": "CC BY 4.0",
        "referenceDate": "2011-12-10",
        "transactionsIn": 541909,
        "transactionsKept": 392692,
        "customers": 4338,
    }
    assert len(body["sources"]) == 8
    for source in body["sources"]:
        payload = (project_root / source["file"]).read_bytes()
        assert hashlib.sha256(payload).hexdigest() == source["sha256"]
    assert body["runs"]["protocolFingerprint"] == "bfab85bfe2ec12ef"


def test_dashboard_reconciles_with_source(client: TestClient) -> None:
    body = client.get("/api/v1/dashboard").json()
    assert body["customers"] == 4338
    assert body["segments"] == 3
    assert body["totalRevenue"] == 8887208.89
    assert body["averageRevenue"] == 2048.69
    assert body["medianRevenue"] == 668.57
    assert body["algorithm"] == "K-Means"
    assert [row["cluster"] for row in body["clusterSizes"]] == [0, 1, 2]
    assert [row["customers"] for row in body["clusterSizes"]] == [2038, 980, 1320]
    assert sum(row["customers"] for row in body["clusterSizes"]) == 4338
    assert round(sum(row["revenue"] for row in body["clusterSizes"]), 2) == 8887208.89
    assert body["stability"] == {
        "verdict": "stable",
        "verdictLabel": "Stable",
        "recorded": 280,
        "expected": 280,
        "failed": 0,
        "degraded": 0,
        "pooledMeanAri": 0.9786946666666667,
        "worstP05Ari": 0.951696,
        "worstBandMeanAri": 0.932991,
        "minClusterMeanJaccard": 0.982714,
    }


def test_segments_match_profiles(client: TestClient) -> None:
    body = client.get("/api/v1/segments").json()
    assert [segment["cluster"] for segment in body] == [0, 1, 2]
    assert [segment["customers"] for segment in body] == [2038, 980, 1320]
    assert [segment["sharePct"] for segment in body] == [46.98, 22.59, 30.43]
    assert [segment["revenue"] for segment in body] == [
        1248631.53,
        389084.99,
        7249492.37,
    ]
    assert [segment["revenueSharePct"] for segment in body] == [14.05, 4.38, 81.57]
    assert body[2]["name"] == "recent frequent high-value"
    assert body[2]["recency"]["mean"] == 29.6
    assert body[2]["stability"] == {"meanJaccard": 0.9897, "minJaccard": 0.9614}
    detail = client.get("/api/v1/segments/2")
    assert detail.status_code == 200
    assert detail.json() == body[2]


def test_customer_search_filter_and_detail(client: TestClient) -> None:
    search = client.get("/api/v1/customers", params={"search": "12346"}).json()
    assert search["total"] == 1
    assert search["items"][0]["customerId"] == 12346

    by_segment = client.get("/api/v1/customers", params={"search": "lapsed"}).json()
    assert by_segment["total"] == 980

    cluster_two = client.get("/api/v1/customers", params={"cluster": 2}).json()
    assert cluster_two["total"] == 1320
    assert all(item["cluster"] == 2 for item in cluster_two["items"])

    detail = client.get("/api/v1/customers/12346")
    assert detail.status_code == 200
    assert detail.json() == {
        "customerId": 12346,
        "recencyDays": 325,
        "frequency": 1,
        "monetary": 77183.6,
        "lineItems": 1,
        "firstPurchaseDate": "2011-01-18",
        "lastPurchaseDate": "2011-01-18",
        "cluster": 2,
        "segment": "recent frequent high-value",
    }
    assert client.get("/api/v1/customers/999999").status_code == 404


def test_customer_sorting_is_deterministic(client: TestClient) -> None:
    descending = client.get(
        "/api/v1/customers",
        params={"sortBy": "monetary", "sortDir": "desc", "pageSize": 200},
    ).json()
    values = [item["monetary"] for item in descending["items"]]
    assert values == sorted(values, reverse=True)
    assert values[0] == 280206.02

    ascending = client.get(
        "/api/v1/customers",
        params={"sortBy": "monetary", "sortDir": "asc", "pageSize": 25},
    ).json()
    assert [item["monetary"] for item in ascending["items"]] == sorted(
        item["monetary"] for item in ascending["items"]
    )

    ties = client.get(
        "/api/v1/customers",
        params={"sortBy": "frequency", "sortDir": "desc", "pageSize": 200},
    ).json()["items"]
    first_frequency = ties[0]["frequency"]
    ids_at_tie = [
        item["customerId"] for item in ties if item["frequency"] == first_frequency
    ]
    assert ids_at_tie == sorted(ids_at_tie)


def test_pagination_and_clamping(client: TestClient) -> None:
    page = client.get("/api/v1/customers", params={"page": 2, "pageSize": 25}).json()
    assert page["total"] == 4338
    assert page["page"] == 2
    assert page["pageSize"] == 25
    assert page["pageCount"] == 174
    assert len(page["items"]) == 25
    assert page["items"][0]["customerId"] != 12346

    last = client.get("/api/v1/customers", params={"page": 999, "pageSize": 25}).json()
    assert last["page"] == 174
    assert len(last["items"]) == 13


def test_stability_bundle_matches_report(client: TestClient) -> None:
    body = client.get("/api/v1/stability").json()
    report = body["report"]
    assert report["assessment"]["verdict"] == "stable"
    assert report["assessment"]["repetitionHealth"] == {
        "failed": 0,
        "degraded": 0,
        "recorded": 280,
        "expected": 280,
    }
    assert len(body["summary"]) == 8
    assert len(body["experiments"]) == 280
    assert len(body["clusterStability"]) == 24
    assert [band["name"] for band in body["bands"]] == [
        "single_invoice",
        "occasional_2_4",
        "regular_5_14",
        "frequent_15_plus",
    ]
    assert [band["customers"] for band in body["bands"]] == [1493, 1731, 924, 190]
    assert body["bandComposition"][2]["counts"] == [31, 10, 883]
    assert body["bandComposition"][3]["counts"] == [0, 0, 190]
    assert report["dataset"]["referenceCustomers"] == 4338
    assert body["experiments"][0]["experimentType"] == "seed"


def test_insights_are_measured_and_caveated(client: TestClient) -> None:
    body = client.get("/api/v1/insights").json()
    assert len(body) == 7
    by_id = {insight["id"]: insight for insight in body}
    assert by_id["revenue-concentration"]["statement"].endswith("(81.6%).")
    assert "1,493 customers (34.4%)" in by_id["single-invoice"]["statement"]
    assert "280 of 280 repetitions" in by_id["stability-result"]["statement"]
    assert by_id["stability-caveat"]["category"] == "caveat"
    assert "suggestedAction" not in by_id["frequency-spread"]


def test_methodology_matches_selected_model(client: TestClient) -> None:
    body = client.get("/api/v1/methodology").json()
    selected = body["selectedModel"]
    assert selected["algorithm"] == "kmeans"
    assert selected["nClusters"] == 3
    assert selected["randomState"] == 42
    assert selected["metrics"] == {
        "silhouette": 0.415654,
        "daviesBouldin": 0.824915,
        "calinskiHarabasz": 4393.726,
    }
    assert len(body["experiments"]) == 14
    assert sum(1 for row in body["experiments"] if row["eligible"]) == 9
    assert body["experiments"][1]["nClusters"] == 3
    assert body["experiments"][1]["meanRank"] == 1
    assert [row["inertia"] for row in body["experiments"][7:]] == [0.0] * 7
    assert body["quality"]["rowsIn"] == 541909
    assert body["quality"]["rowsOut"] == 392692
    assert body["quality"]["reconciled"] is True
    assert body["protocol"]["subsampleFractions"] == [0.8, 0.5]


def test_frontend_contract_fixtures_match(
    client: TestClient, project_root: Path
) -> None:
    """The authoritative TypeScript-facing payloads match the Phase 9 fixtures."""

    fixtures = project_root / "frontend" / "src" / "data" / "fixtures"

    def load(name: str):
        return json.loads((fixtures / f"{name}.json").read_text(encoding="utf-8"))

    dashboard = client.get("/api/v1/dashboard").json()
    assert dashboard == load("dashboard")

    segments = client.get("/api/v1/segments").json()
    assert segments == load("segments")

    insights = client.get("/api/v1/insights").json()
    assert insights == load("insights")

    methodology = client.get("/api/v1/methodology").json()
    assert methodology == load("methodology")

    stability = client.get("/api/v1/stability").json()
    assert stability == load("stability")

    meta = client.get("/api/v1/meta").json()
    fixture_meta = load("meta")
    for key in ("generatedAt", "mode", "modeLabel", "appVersion"):
        meta.pop(key)
        fixture_meta.pop(key)
    assert meta == fixture_meta

    customers = client.get("/api/v1/customers", params={"pageSize": 200}).json()
    assert customers["items"] == load("customers")[:200]
