import unittest
from backend import engine, seed

KB = {"rules": seed.RULES, "faults": seed.FAULTS, "symptoms": seed.SYMPTOMS}


def run(category, observations, fuel="Petrol", kb=KB):
    answers = []
    # Use the interactive advisor, so a rule must be reachable by its actual questions.
    for _ in range(len(kb["symptoms"]) + 2):
        result = engine.analyse(kb, category, fuel, answers)
        key = result["next_key"]
        if key is None:
            return result
        assert key not in [a["key"] for a in answers]
        value = observations.get(key, "none" if key == seed.SAFETY_KEY else "unknown")
        answers.append({"key": key, "value": value})
    raise AssertionError("Consultation did not terminate")


class EngineTests(unittest.TestCase):
    def test_unknown_versus_contradiction(self):
        a = run("Cooling", {"engine_overheats": "yes"})
        self.assertFalse(a["results"])
        self.assertIn("coolant_level", a["missing"])
        b = run("Cooling", {"engine_overheats": "no"})
        self.assertFalse(b["results"])
        self.assertFalse(b["missing"])

    def test_derived_battery_proof(self):
        a = run(
            "Battery",
            {
                "battery_voltage": "low",
                "dashboard_lights": "dim",
                "clicking_sound": "yes",
            },
        )
        f = a["results"][0]
        self.assertEqual(f["key"], "battery")
        self.assertAlmostEqual(f["cf"], 0.648)
        self.assertCountEqual(a["fired"], ["I1", "R11"])
        self.assertEqual(
            next(t for t in a["probes"] if t["code"] == "R11")["path"], ["I1", "R11"]
        )

    def test_hazards_stop(self):
        for value in [
            "smoke or fire",
            "brake failure",
            "severe overheating",
            "strong fuel fumes",
        ]:
            a = run("Engine", {seed.SAFETY_KEY: value})
            self.assertTrue(a["warnings"] and a["complete"] and a["stopped"])
            self.assertFalse(a["results"])

    def test_ev_scope(self):
        a = run(
            "Starting", {"engine_cranks": "no", "dashboard_lights": "off"}, "Electric"
        )
        self.assertFalse(a["results"])
        self.assertNotIn("engine_cranks", a["facts"])

    def test_other_category(self):
        a = run(
            "Other",
            {
                seed.OTHER_KEY: "Cooling",
                "engine_overheats": "yes",
                "coolant_level": "low",
            },
        )
        self.assertEqual(a["results"][0]["key"], "coolant")

    def test_overlap_and_independent_support(self):
        def path(code, cf, keys):
            return {"code": code, "cf": cf, "matched": dict.fromkeys(keys, "yes")}

        score, used = engine.combine(
            [path("A", 0.7, ["a"]), path("B", 0.65, ["a", "b"]), path("C", 0.5, ["c"])]
        )
        self.assertAlmostEqual(score, 0.85)
        self.assertEqual(used, ["A", "C"])

    def test_alternative_derived_rule_backtracks(self):
        original = next(r for r in seed.RULES if r["code"] == "I1")
        extra = dict(
            original,
            code="I2",
            conditions={"check_engine_light": "on", "engine_performance": "reduced"},
        )
        kb = dict(KB, rules=KB["rules"] + [extra])
        a = run(
            "Battery",
            {
                "battery_voltage": "unknown",
                "check_engine_light": "on",
                "engine_performance": "reduced",
                "clicking_sound": "yes",
            },
            kb=kb,
        )
        self.assertIn("R11", a["fired"])
        self.assertIn("I2", a["fired"])

    def test_two_distinct_supported_faults(self):
        facts = {
            "brake_pedal": "spongy",
            "brake_fluid_level": "low",
            "unusual_noise": "squealing",
            "noise_source": "brakes",
        }
        a = run("Braking", facts)
        self.assertEqual([f["key"] for f in a["results"]], ["brake_leak", "pads"])


def regression(rule):
    def test(self):
        result = run(rule["categories"][0], rule["conditions"])
        self.assertIn(rule["code"], result["fired"])
        self.assertIn(rule["target"], [f["key"] for f in result["results"]])

    return test


for rule in seed.RULES[:10]:
    setattr(EngineTests, "test_synopsis_" + rule["code"], regression(rule))
