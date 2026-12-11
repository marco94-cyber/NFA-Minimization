import unittest
from fastapi.testclient import TestClient
from app.main import app


class MinimizeApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_minimize_endpoint_returns_verified_quotient(self):
        health = self.client.get("/api/v1/health")
        self.assertEqual(health.json()["version"], "0.5.0")
        demo = self.client.get("/api/v1/demos/merge-demo")
        self.assertEqual(demo.status_code, 200)
        response = self.client.post(
            "/api/v1/nfas/minimize?include_trace=false&verify=true",
            json=demo.json()["nfa"],
        )
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertTrue(result["verification"]["passed"])
        self.assertEqual(result["statistics"]["working_state_count"], 5)
        self.assertEqual(result["statistics"]["minimized_state_count"], 4)
        self.assertEqual(result["state_mapping"]["p"], result["state_mapping"]["q"])

    def test_trace_limit_is_reported(self):
        demo = self.client.get("/api/v1/demos/merge-demo").json()
        response = self.client.post(
            "/api/v1/nfas/minimize?include_trace=true&max_trace_events=5&verify=false",
            json=demo["nfa"],
        )
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(len(result["trace"]), 5)
        self.assertTrue(result["trace_summary"]["truncated"])
        self.assertGreater(result["trace_summary"]["total_events"], 5)

    def test_random_test_endpoint_returns_reproducible_cases(self):
        demo = self.client.get("/api/v1/demos/basic-ending-a").json()
        payload = {"nfa": demo["nfa"], "count": 12, "min_length": 0, "max_length": 5, "seed": 17}
        first = self.client.post("/api/v1/nfas/generate-tests", json=payload)
        second = self.client.post("/api/v1/nfas/generate-tests", json=payload)
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(first.json(), second.json())
        self.assertEqual(len(first.json()["tests"]), 12)

    def test_invalid_trace_limit_is_rejected(self):
        demo = self.client.get("/api/v1/demos/merge-demo").json()
        response = self.client.post(
            "/api/v1/nfas/minimize?max_trace_events=500001",
            json=demo["nfa"],
        )
        self.assertEqual(response.status_code, 422)


    def test_minimize_endpoint_exposes_signature_analysis_and_toggle(self):
        from app.services.demos import DEMOS
        response = self.client.post(
            "/api/v1/nfas/minimize?use_signatures=true",
            json=DEMOS["merge-demo"]["nfa"].model_dump(),
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["signature_analysis"]["enabled"])
        self.assertGreaterEqual(len(body["signature_analysis"]["records"]), 1)

        response_without = self.client.post(
            "/api/v1/nfas/minimize?use_signatures=false",
            json=DEMOS["merge-demo"]["nfa"].model_dump(),
        )
        self.assertEqual(response_without.status_code, 200)
        self.assertFalse(response_without.json()["signature_analysis"]["enabled"])


if __name__ == "__main__":
    unittest.main()
