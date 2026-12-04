import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import database
import main


SAMPLE_CUSTOMER = {
    "name": "Aarav Sharma",
    "phone": "+91 9876543210",
    "age": 35,
    "job": "technician",
    "marital": "married",
    "education": "university.degree",
    "default": "no",
    "housing": "yes",
    "loan": "no",
    "contact": "cellular",
    "month": "may",
    "day_of_week": "mon",
    "campaign": 2,
    "pdays": 999,
    "previous": 0,
    "poutcome": "nonexistent",
    "emp.var.rate": 1.1,
    "cons.price.idx": 93.994,
    "cons.conf.idx": -36.4,
    "euribor3m": 4.857,
    "nr_employed": 5191.0,
}


class TestCampaignPilotAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)

    def test_frontend_and_metadata_endpoints(self):
        self.assertEqual(self.client.get("/").json()["message"], "Welcome to CampaignPilot")
        self.assertEqual(self.client.get("/app").status_code, 200)
        self.assertEqual(self.client.get("/style.css").status_code, 200)
        self.assertEqual(self.client.get("/script.js").status_code, 200)

        info = self.client.get("/model-info")
        self.assertEqual(info.status_code, 200)
        self.assertEqual(info.json()["project_name"], "CampaignPilot")
        self.assertIn("duration", info.json()["excluded_features"])

        metrics = self.client.get("/model-metrics")
        self.assertEqual(metrics.status_code, 200)
        self.assertIn("accuracy", metrics.json())

        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertIn("status", health.json())

    def test_validation_and_error_handling(self):
        # Negative age violates Customer Field(ge=17, le=120)
        bad_customer = {**SAMPLE_CUSTOMER, "age": -5}
        res_age = self.client.post("/predict", json=bad_customer)
        self.assertEqual(res_age.status_code, 422)

        bad_job = {**SAMPLE_CUSTOMER, "job": "Technician"}
        res_job = self.client.post("/predict", json=bad_job)
        self.assertEqual(res_job.status_code, 422)

        # max_calls exceeding customer count must return HTTP 400
        res_cmp = self.client.post(
            "/compare-strategies",
            json={"customers": [SAMPLE_CUSTOMER], "max_calls": 5},
        )
        self.assertEqual(res_cmp.status_code, 400)

        res_sim = self.client.post(
            "/campaign-simulator",
            json={"customers": [SAMPLE_CUSTOMER], "max_calls": 5},
        )
        self.assertEqual(res_sim.status_code, 400)

        # Non-CSV upload rejected with HTTP 400
        res_upload = self.client.post(
            "/dataset/upload",
            files={"file": ("bad.txt", b"hello", "text/plain")},
        )
        self.assertEqual(res_upload.status_code, 400)

    def test_ml_scoring_endpoints(self):
        with (
            patch.object(database, "log_prediction"),
            patch.object(database, "log_predictions_batch") as mock_batch_log,
            patch.object(database, "log_simulation"),
        ):
            pred = self.client.post("/predict", json=SAMPLE_CUSTOMER)
            self.assertEqual(pred.status_code, 200)
            self.assertIn(pred.json()["prediction"], ("Yes", "No"))

            batch = [SAMPLE_CUSTOMER, {**SAMPLE_CUSTOMER, "age": 62, "job": "retired", "poutcome": "success"}]
            prio = self.client.post("/prioritize", json={"customers": batch})
            self.assertEqual(prio.status_code, 200)
            self.assertEqual(len(prio.json()["prioritized_customers"]), 2)

            sim = self.client.post("/campaign-simulator", json={"customers": batch, "max_calls": 1})
            self.assertEqual(sim.status_code, 200)
            self.assertEqual(sim.json()["customers_selected"], 1)

            cmp_res = self.client.post("/compare-strategies", json={"customers": batch, "max_calls": 1})
            self.assertEqual(cmp_res.status_code, 200)
            self.assertIn("estimated_difference", cmp_res.json())

        # A7: DB logging failure must not break /predict
        with patch.object(database, "log_prediction", side_effect=RuntimeError("MySQL down")):
            res_down = self.client.post("/predict", json=SAMPLE_CUSTOMER)
            self.assertEqual(res_down.status_code, 200)

    def test_encoded_numeric_features_present(self):
        # A2: Verify all 9 numeric model features are present and non-zero/exact in encoded input
        captured = {}
        orig_predict_proba = main.model.predict_proba

        def spy_predict_proba(df):
            captured["df"] = df
            return orig_predict_proba(df)

        with (
            patch.object(main.model, "predict_proba", side_effect=spy_predict_proba),
            patch.object(database, "log_prediction"),
        ):
            res = self.client.post("/predict", json=SAMPLE_CUSTOMER)
            self.assertEqual(res.status_code, 200)

        df = captured["df"]
        expected_numeric = {
            "age": 35,
            "campaign": 2,
            "pdays": 999,
            "previous": 0,
            "emp.var.rate": 1.1,
            "cons.price.idx": 93.994,
            "cons.conf.idx": -36.4,
            "euribor3m": 4.857,
            "nr.employed": 5191.0,
        }
        for col, val in expected_numeric.items():
            self.assertIn(col, df.columns)
            self.assertEqual(float(df.iloc[0][col]), float(val))

    def test_campaign_crud_routes(self):
        store: dict[int, dict] = {}

        def fake_create(data):
            row = {"id": 1, **data, "updated_at": "2026-11-30 11:00:00"}
            store[1] = row
            return row

        def fake_fetch():
            return list(store.values())

        def fake_update(cid, updates):
            if cid not in store:
                return None
            store[cid].update(updates)
            return store[cid]

        def fake_delete(cid):
            return store.pop(cid, None) is not None

        with (
            patch.object(database, "create_campaign", side_effect=fake_create),
            patch.object(database, "fetch_campaigns", side_effect=fake_fetch),
            patch.object(database, "update_campaign", side_effect=fake_update),
            patch.object(database, "delete_campaign", side_effect=fake_delete),
        ):
            # Create
            c_res = self.client.post(
                "/campaigns",
                json={"name": "Q4 Senior FD", "max_calls": 20},
            )
            self.assertEqual(c_res.status_code, 201)
            self.assertEqual(c_res.json()["campaign"]["name"], "Q4 Senior FD")

            # Read
            r_res = self.client.get("/campaigns")
            self.assertEqual(r_res.status_code, 200)
            self.assertEqual(len(r_res.json()["campaigns"]), 1)

            # Update
            u_res = self.client.put(
                "/campaigns/1",
                json={"tv_radio_spend": 200000},
            )
            self.assertEqual(u_res.status_code, 200)
            self.assertEqual(u_res.json()["campaign"]["tv_radio_spend"], 200000)

            # Delete
            d_res = self.client.delete("/campaigns/1")
            self.assertEqual(d_res.status_code, 200)
            self.assertEqual(
                self.client.delete("/campaigns/1").status_code,
                404,
            )

    def test_customer_crud_routes(self):
        leads: dict[int, dict] = {}

        def fake_create(data, segment_name=None):
            row = {"id": 101, "segment": segment_name or "Broad Retail", "segment_id": 4, **data}
            leads[101] = row
            return row

        def fake_fetch(segment="All", limit=500):
            return list(leads.values())

        def fake_update(cid, updates):
            if cid not in leads:
                return None
            leads[cid].update(updates)
            return leads[cid]

        def fake_delete(cid):
            return leads.pop(cid, None) is not None

        with (
            patch.object(database, "create_customer", side_effect=fake_create),
            patch.object(database, "fetch_customers", side_effect=fake_fetch),
            patch.object(database, "update_customer", side_effect=fake_update),
            patch.object(database, "delete_customer", side_effect=fake_delete),
        ):
            c_res = self.client.post(
                "/customers",
                json=SAMPLE_CUSTOMER,
            )
            self.assertEqual(c_res.status_code, 201)

            invalid_customer = {k: v for k, v in SAMPLE_CUSTOMER.items() if k != "name"}
            bad_res = self.client.post(
                "/customers",
                json=invalid_customer,
            )
            self.assertEqual(bad_res.status_code, 422)

            r_res = self.client.get("/customers")
            self.assertEqual(r_res.status_code, 200)
            self.assertEqual(r_res.json()["count"], 1)

            u_res = self.client.put(
                "/customers/101",
                json={"contact": "telephone"},
            )
            self.assertEqual(u_res.status_code, 200)
            self.assertEqual(u_res.json()["customer"]["contact"], "telephone")

            d_res = self.client.delete("/customers/101")
            self.assertEqual(d_res.status_code, 200)
            self.assertEqual(
                self.client.delete("/customers/101").status_code,
                404,
            )

    def test_rbi_rate_endpoint(self):
        res = self.client.get("/macro/rbi-rate")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("repo_rate", data)
        self.assertIsInstance(data["repo_rate"], (int, float))
        self.assertIn(data.get("source"), ("live-rbi", "fallback"))

    def test_model_comparison_and_validation_endpoints(self):
        comp_res = self.client.get("/model-comparison")
        self.assertEqual(comp_res.status_code, 200)
        models = comp_res.json()["models"]
        self.assertGreaterEqual(len(models), 3)

        sample_rows = [
            {**SAMPLE_CUSTOMER, "id": 1, "actual_outcome": 0},
            {**SAMPLE_CUSTOMER, "id": 2, "age": 65, "job": "retired", "poutcome": "success", "actual_outcome": 1},
        ]
        with patch.object(database, "fetch_customers", return_value=sample_rows):
            lift_res = self.client.get("/validation/lift-curve")
            self.assertEqual(lift_res.status_code, 200)
            lift_data = lift_res.json()
            self.assertEqual(lift_data["total_evaluated"], 2)
            self.assertEqual(len(lift_data["curve"]), 10)


if __name__ == "__main__":
    unittest.main()
