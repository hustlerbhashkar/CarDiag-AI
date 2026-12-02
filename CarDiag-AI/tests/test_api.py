"""Exercise the real HTTP routes using an isolated SQLite database."""

import os, secrets, tempfile, unittest
from fastapi.testclient import TestClient
from backend import db
from backend.app import app
from sqlalchemy import create_engine, event


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.original_engine = db.engine
        db.engine = create_engine(
            "sqlite:///" + cls.directory.name + "/test.sqlite3",
            connect_args={"check_same_thread": False},
        )
        event.listen(db.engine, "connect", db.configure)
        db.DB.configure(bind=db.engine)
        cls.password = secrets.token_urlsafe(20)
        cls.previous = os.environ.get("CARDIAG_ADMIN_PASSWORD")
        os.environ["CARDIAG_ADMIN_PASSWORD"] = cls.password

    @classmethod
    def tearDownClass(cls):
        db.engine.dispose()
        db.engine = cls.original_engine
        db.DB.configure(bind=db.engine)
        cls.directory.cleanup()
        if cls.previous is None:
            os.environ.pop("CARDIAG_ADMIN_PASSWORD")
        else:
            os.environ["CARDIAG_ADMIN_PASSWORD"] = cls.previous

    def setUp(self):
        self.c = self.enterContext(TestClient(app))
        self.c.post("/api/workspace", json={}).raise_for_status()
        self.v = self.req(
            "POST",
            "/vehicles",
            dict(
                manufacturer="Demo",
                model="Compact",
                year=2020,
                fuel="Petrol",
                transmission="Manual",
                km=45000,
            ),
        )

    def req(self, method, path, data=None):
        r = self.c.request(
            method,
            "/api" + path,
            **({"json": data if data is not None else {}} if method != "GET" else {}),
        )
        self.assertLess(r.status_code, 300, r.text)
        return r.json()

    def admin(self):
        self.req("POST", "/auth/login", {"password": self.password})

    def start(self, category="Cooling"):
        return self.req(
            "POST",
            "/diagnosis/start",
            {"category": category, "vehicle_id": self.v["id"]},
        )

    def answer(self, state, value):
        return self.req(
            "POST",
            "/diagnosis/answer",
            dict(
                id=state["id"],
                revision=state["revision"],
                key=state["question"]["key"],
                value=value,
            ),
        )

    def complete(self, state, values):
        for _ in range(30):
            if state["complete"]:
                break
            k = state["question"]["key"]
            state = self.answer(
                state, values.get(k, "none" if k == "immediate_hazard" else "unknown")
            )
        self.assertTrue(state["complete"])
        return self.req(
            "POST",
            "/diagnosis/final-result",
            dict(id=state["id"], revision=state["revision"]),
        )

    def test_report_save_pdf_delete_and_stats(self):
        r = self.complete(
            self.start(), {"engine_overheats": "yes", "coolant_level": "low"}
        )
        uid = r["id"]
        self.assertEqual(r["trace"]["fired"], ["R4"])
        self.assertEqual(r["results"][0]["cf"], 0.82)
        self.assertTrue(any(a["goal"] for a in r["answers"]))
        self.assertEqual(self.req("GET", "/diagnosis/history"), [])
        for _ in range(2):
            self.req("POST", f"/diagnosis/{uid}/save")
        self.assertEqual(len(self.req("GET", "/diagnosis/history")), 1)
        self.assertEqual(self.req("GET", "/dashboard/stats")["total"], 1)
        pdf = self.c.get(f"/api/diagnosis/{uid}/pdf")
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(pdf.headers["content-type"], "application/pdf")
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        self.req("DELETE", f"/diagnosis/{uid}")
        self.assertEqual(self.req("GET", "/dashboard/stats")["total"], 0)
        self.assertEqual(self.c.get(f"/api/diagnosis/{uid}").status_code, 404)

    def test_rewind_and_stale_answer(self):
        initial = self.start()
        a = self.answer(initial, "none")
        b = self.answer(a, "yes")
        wrong = self.c.post(
            "/api/diagnosis/answer",
            json=dict(
                id=b["id"], revision=a["revision"], key="engine_overheats", value="no"
            ),
        )
        self.assertEqual(wrong.status_code, 409)
        earlier = self.req(
            "POST", "/diagnosis/previous", dict(id=b["id"], revision=b["revision"])
        )
        self.assertEqual(earlier["question"]["key"], "engine_overheats")
        finished = self.answer(earlier, "no")
        self.assertTrue(finished["complete"])
        self.assertEqual(finished["warnings"], [])

    def test_permissions_and_validation(self):
        other = TestClient(app)
        other.post("/api/workspace", json={})
        self.assertEqual(
            other.post(
                "/api/diagnosis/start",
                json=dict(category="Braking", vehicle_id=self.v["id"]),
            ).status_code,
            404,
        )
        state = self.start()
        self.assertEqual(
            other.get("/api/consultations/" + state["id"]).status_code, 404
        )
        self.assertEqual(self.c.get("/api/admin/sessions").status_code, 403)
        self.assertEqual(
            self.c.post("/api/vehicles", json=dict(fuel="invalid")).status_code, 422
        )
        self.assertEqual(
            self.c.post(
                "/api/workspace", json={}, headers={"Origin": "https://other.invalid"}
            ).status_code,
            403,
        )
        other.close()

    def test_admin_mutations_and_snapshot(self):
        before = self.start("Performance")
        self.admin()
        self.req(
            "POST",
            "/knowledge-base/symptoms",
            dict(
                key="demo_measurement",
                label="Service reading",
                question="Was the stored reading flagged?",
                options=["yes", "no"],
            ),
        )
        self.req(
            "POST",
            "/knowledge-base/faults",
            dict(
                key="demo_fault",
                name="Service reading exception",
                system="Performance",
                severity="Routine",
                explanation="The recorded reading was flagged.",
                advice="Ask the service technician to review the record.",
            ),
        )
        rule = dict(
            code="T99",
            categories=["Performance"],
            fuels=["Petrol"],
            conditions={"demo_measurement": "yes"},
            kind="fault",
            target="demo_fault",
            cf=0.65,
        )
        self.req("POST", "/knowledge-base/rules", rule)
        rule["cf"] = 0.71
        self.req("PUT", "/knowledge-base/rules/T99", rule)
        after = self.start("Performance")
        self.req("DELETE", "/knowledge-base/rules/T99")
        self.assertNotIn(
            "T99", [r["code"] for r in self.req("GET", "/knowledge-base/rules")]
        )
        result = self.complete(after, {"demo_measurement": "yes"})
        self.assertEqual(result["results"][0]["cf"], 0.71)
        original = self.complete(before, {"demo_measurement": "yes"})
        self.assertFalse(original["results"])
        self.assertTrue(self.req("GET", "/admin/sessions")["sessions"])
        self.req("POST", "/auth/logout")
        self.assertEqual(self.c.get("/api/admin/sessions").status_code, 403)

    def test_early_finish_and_hazard(self):
        state = self.start()
        self.assertEqual(
            self.c.post(
                "/api/diagnosis/final-result",
                json=dict(id=state["id"], revision=state["revision"]),
            ).status_code,
            409,
        )
        safe = self.complete(state, {"immediate_hazard": "smoke or fire"})
        self.assertTrue(safe["stopped"] and safe["warnings"])
        self.assertFalse(safe["results"])

    def test_reasoning_endpoints(self):
        s = self.answer(self.answer(self.start(), "none"), "yes")
        f = self.req("POST", "/diagnosis/forward-chaining", {"id": s["id"]})
        b = self.req("POST", "/diagnosis/backward-chaining", {"id": s["id"]})
        self.assertIn("Coolant Leak / Radiator Fault", f["shortlist"])
        self.assertEqual(b["next_key"], "coolant_level")

    def test_admin_rule_dependency_validation(self):
        self.admin()
        self.assertEqual(
            self.c.request(
                "DELETE", "/api/knowledge-base/rules/I1", json={}
            ).status_code,
            422,
        )
        r = dict(
            code="T98",
            categories=["Battery"],
            fuels=["Petrol"],
            conditions={"weak_12v_supply": "yes"},
            kind="fact",
            target="weak_12v_supply",
            cf=0.8,
        )
        self.assertEqual(
            self.c.post("/api/knowledge-base/rules", json=r).status_code, 422
        )
        r["conditions"] = {"battery_voltage": "out of range"}
        self.assertEqual(
            self.c.post("/api/knowledge-base/rules", json=r).status_code, 422
        )

    def test_static_build(self):
        import re

        page = self.c.get("/")
        self.assertEqual(page.status_code, 200)
        for asset in re.findall(r'(?:href|src)="(/assets/[^"]+)"', page.text):
            self.assertEqual(self.c.get(asset).status_code, 200)
        self.assertEqual(
            self.c.get("/vehicle-scan.webp").headers["content-type"], "image/webp"
        )
