"""Backend API tests for RAG Eval dashboard."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://eval-ragas-bench.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module", autouse=True)
def ensure_seed(client):
    # Idempotent seeding so tests have data
    r = client.post(f"{API}/seed", timeout=30)
    assert r.status_code == 200, f"seed failed: {r.status_code} {r.text}"


# ---------------- Root ----------------
class TestRoot:
    def test_root(self, client):
        r = client.get(f"{API}/", timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert "message" in data
        assert "RAG Eval" in data["message"]


# ---------------- Stats ----------------
class TestStats:
    def test_stats_shape(self, client):
        r = client.get(f"{API}/stats", timeout=15)
        assert r.status_code == 200
        data = r.json()
        for k in ["total_runs", "passed_runs", "failed_runs", "avg_metrics", "recent_runs", "total_datasets", "completed_runs"]:
            assert k in data, f"missing key {k}"
        assert isinstance(data["recent_runs"], list)
        assert isinstance(data["avg_metrics"], dict)
        # Sample data ensures >=2 runs
        assert data["total_runs"] >= 2
        assert data["total_datasets"] >= 1


# ---------------- Eval Runs ----------------
class TestEvalRuns:
    def test_list_runs(self, client):
        r = client.get(f"{API}/eval-runs", timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert len(data) >= 2
        # ensure no _id leakage
        for run in data:
            assert "_id" not in run
            assert "id" in run

    def test_get_run_detail(self, client):
        runs = client.get(f"{API}/eval-runs", timeout=15).json()
        run_id = runs[0]["id"]
        r = client.get(f"{API}/eval-runs/{run_id}", timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert data["id"] == run_id
        assert "metrics" in data
        assert "details" in data
        assert isinstance(data["details"], list)

    def test_get_run_404(self, client):
        r = client.get(f"{API}/eval-runs/nonexistent-id-xyz", timeout=15)
        assert r.status_code == 404

    def test_delete_run_404(self, client):
        r = client.delete(f"{API}/eval-runs/nonexistent-id-xyz", timeout=15)
        assert r.status_code == 404


# ---------------- Datasets ----------------
class TestDatasets:
    def test_list_datasets(self, client):
        r = client.get(f"{API}/datasets", timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        for ds in data:
            assert "_id" not in ds
            assert "id" in ds
            assert "name" in ds

    def test_create_get_delete_dataset(self, client):
        payload = {
            "name": "TEST_dataset_pytest",
            "items": [
                {"question": "q1", "ground_truth": "a1", "relevant_contexts": ["c1"]},
                {"question": "q2", "ground_truth": "a2", "relevant_contexts": ["c2"]},
            ],
        }
        r = client.post(f"{API}/datasets", json=payload, timeout=15)
        assert r.status_code == 200
        created = r.json()
        assert created["name"] == "TEST_dataset_pytest"
        assert created["count"] == 2
        ds_id = created["id"]

        # GET to verify persistence
        r = client.get(f"{API}/datasets/{ds_id}", timeout=15)
        assert r.status_code == 200
        fetched = r.json()
        assert fetched["name"] == "TEST_dataset_pytest"
        assert len(fetched["items"]) == 2

        # DELETE
        r = client.delete(f"{API}/datasets/{ds_id}", timeout=15)
        assert r.status_code == 200
        assert r.json().get("deleted") is True

        # GET should 404
        r = client.get(f"{API}/datasets/{ds_id}", timeout=15)
        assert r.status_code == 404

    def test_delete_dataset_404(self, client):
        r = client.delete(f"{API}/datasets/nonexistent-xyz", timeout=15)
        assert r.status_code == 404


# ---------------- Config ----------------
class TestConfig:
    def test_get_config(self, client):
        r = client.get(f"{API}/config", timeout=15)
        assert r.status_code == 200
        data = r.json()
        for k in ["faithfulness_min", "answer_relevancy_min", "context_recall_min", "context_precision_min", "hallucination_rate_max"]:
            assert k in data
            assert isinstance(data[k], (int, float))

    def test_update_config_persists(self, client):
        new_cfg = {
            "faithfulness_min": 0.9,
            "answer_relevancy_min": 0.85,
            "context_recall_min": 0.78,
            "context_precision_min": 0.77,
            "hallucination_rate_max": 0.12,
        }
        r = client.put(f"{API}/config", json=new_cfg, timeout=15)
        assert r.status_code == 200
        assert r.json()["faithfulness_min"] == 0.9

        # GET to verify persistence
        r = client.get(f"{API}/config", timeout=15)
        data = r.json()
        assert data["faithfulness_min"] == 0.9
        assert data["answer_relevancy_min"] == 0.85
        assert data["hallucination_rate_max"] == 0.12

        # Reset to defaults
        defaults = {
            "faithfulness_min": 0.85,
            "answer_relevancy_min": 0.80,
            "context_recall_min": 0.75,
            "context_precision_min": 0.75,
            "hallucination_rate_max": 0.15,
        }
        client.put(f"{API}/config", json=defaults, timeout=15)


# ---------------- Seed idempotency ----------------
class TestSeed:
    def test_seed_idempotent(self, client):
        r1 = client.post(f"{API}/seed", timeout=30)
        r2 = client.post(f"{API}/seed", timeout=30)
        assert r1.status_code == 200
        assert r2.status_code == 200
        # second call should report already seeded
        assert "already" in r2.json().get("message", "").lower() or "seeded" in r2.json().get("message", "").lower()


# ---------------- Demo RAG ----------------
class TestDemoRAG:
    def test_demo_status(self, client):
        r = client.get(f"{API}/demo/status", timeout=15)
        assert r.status_code == 200
        data = r.json()
        for k in ["available", "llm_available", "mode", "documents", "model", "embeddings", "vector_store"]:
            assert k in data, f"missing key {k}"
        assert data["available"] is True
        assert data["documents"] == 8
        assert isinstance(data["mode"], str)

    def test_demo_query_returns_answer_and_contexts(self, client):
        r = client.post(f"{API}/demo/query", json={"question": "What is RAG and what are its key components?"}, timeout=60)
        assert r.status_code == 200
        data = r.json()
        assert "answer" in data and "contexts" in data
        assert isinstance(data["contexts"], list)
        assert len(data["contexts"]) == 3
        assert isinstance(data["answer"], str) and len(data["answer"]) > 0

    def test_demo_query_python(self, client):
        r = client.post(f"{API}/demo/query", json={"question": "Who created Python?"}, timeout=60)
        assert r.status_code == 200
        data = r.json()
        assert len(data["contexts"]) == 3
        # Keyword fallback should bring up the python doc as top context
        joined = " ".join(data["contexts"]).lower()
        assert "python" in joined

    def test_demo_seed_dataset_idempotent(self, client):
        r1 = client.post(f"{API}/demo/seed-dataset", timeout=30)
        r2 = client.post(f"{API}/demo/seed-dataset", timeout=30)
        assert r1.status_code == 200
        assert r2.status_code == 200
        d1, d2 = r1.json(), r2.json()
        # Both should have a dataset_id; second should report already exists
        assert "dataset_id" in d1 and "dataset_id" in d2
        assert d1["dataset_id"] == d2["dataset_id"]
        assert "already" in d2.get("message", "").lower()

    def test_demo_dataset_visible_in_listing(self, client):
        # ensure seeded
        client.post(f"{API}/demo/seed-dataset", timeout=30)
        r = client.get(f"{API}/datasets", timeout=15)
        assert r.status_code == 200
        names = [d["name"] for d in r.json()]
        assert "Demo RAG Pipeline (8 docs)" in names
