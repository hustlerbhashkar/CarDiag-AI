"""Pure inference functions. They accept a knowledge snapshot and have no database or UI dependency."""

from collections import defaultdict
from .seed import SAFETY_KEY, OTHER_KEY

FIRE = "Stop as soon as safely possible. Switch off, get everyone out and move well away from the vehicle and traffic. Call local emergency services. Leave the bonnet closed."
BRAKES = "Stop driving as soon as it is safe. Keep the vehicle parked and arrange recovery for a professional brake inspection."
HEAT = "Stop safely and switch off the engine. Do not open a hot radiator or coolant cap. Arrange roadside assistance."
FUMES = "Switch off when safe and avoid restarting. Move away from strong fuel fumes and contact roadside assistance or emergency services if there is immediate danger."
REASON_NONE = "No conclusive diagnosis reached"


def warnings(key, value):
    if key == SAFETY_KEY:
        return {
            "smoke or fire": FIRE,
            "brake failure": BRAKES,
            "severe overheating": HEAT,
            "strong fuel fumes": FUMES,
        }.get(value)
    if (key, value) in {("brake_pedal", "spongy"), ("brake_fluid_level", "low")}:
        return BRAKES
    if (key, value) == ("engine_overheats", "yes"):
        return HEAT
    if (key, value) == ("fuel_smell", "yes"):
        return FUMES
    if key == "exhaust_smoke_color" and value in {"black", "other"}:
        return "If smoke is entering the cabin, is coming from the body of the vehicle, or a fire is suspected, stop safely, evacuate and call emergency services."
    return None


def scoped(kb, facts, category, fuel):
    actual = facts.get(OTHER_KEY) if category == "Other" else category
    applicable = [
        r for r in kb["rules"] if actual in r["categories"] and fuel in r["fuels"]
    ]
    relevant = [r for r in applicable if r["kind"] == "fault"]
    # Keep only intermediate rules that feed a reachable diagnostic goal.
    while True:
        needed = {key for r in relevant for key in r["conditions"]}
        helpers = [
            r
            for r in applicable
            if r["kind"] == "fact" and r["target"] in needed and r not in relevant
        ]
        if not helpers:
            return relevant
        relevant.extend(helpers)


def forward(facts, rules):
    memory = {k: v for k, v in facts.items() if v != "unknown"}
    fired, derived = [], {}
    while True:
        added = False
        for r in rules:
            if r["code"] in fired or not all(
                memory.get(k) == v for k, v in r["conditions"].items()
            ):
                continue
            fired.append(r["code"])
            if r["kind"] == "fact":
                memory[r["target"]] = "yes"
                derived[r["target"]] = "yes"
            added = True
        if not added:
            break
    # Propagate partial support from observations toward goals without adding it
    # to working memory. A partially supported premise can never fire a rule.
    supported = set(memory.items())
    while True:
        previous_size = len(supported)
        for r in rules:
            premises = r["conditions"]
            if any(k in memory and memory[k] != v for k, v in premises.items()):
                continue
            if any(pair in supported for pair in premises.items()):
                if r["kind"] == "fact":
                    supported.add((r["target"], "yes"))
        if len(supported) == previous_size:
            break
    candidates = {
        r["code"]
        for r in rules
        if r["kind"] == "fault"
        and any(pair in supported for pair in r["conditions"].items())
        and all(k not in memory or memory[k] == v for k, v in r["conditions"].items())
    }
    return fired, derived, candidates


def rule_order(r):
    return (int(r["code"][1:]) if r["code"][1:].isdigit() else 100000, r["code"])


def inspect_rule(rule, facts, producers, stack=()):
    """Prove each AND premise, exploring alternative producers of a derived fact."""
    leaves, missing, conflicts, chain = {}, {}, {}, []
    score = 1.0
    for key, expected in rule["conditions"].items():
        if key not in producers:
            seen = facts.get(key)
            if seen == expected:
                leaves[key] = expected
            elif seen is None or seen == "unknown":
                missing[key] = expected
            else:
                conflicts[key] = {"expected": expected, "observed": seen}
            continue
        if key in stack or expected != "yes":
            conflicts[key] = {"expected": expected, "observed": "unprovable"}
            continue
        alternatives = [
            inspect_rule(p, facts, producers, stack + (key,)) for p in producers[key]
        ]
        best = min(
            alternatives,
            key=lambda t: (
                bool(t["conflicts"]),
                bool(t["missing"]),
                any(facts.get(k) == "unknown" for k in t["missing"]),
                -t["cf"] if not t["missing"] else -len(t["matched"]),
                -t["cf"],
            ),
        )
        leaves.update(best["matched"])
        missing.update(best["missing"])
        conflicts.update(best["conflicts"])
        chain.extend(best["path"])
        score = min(score, best["cf"])
    return {
        "code": rule["code"],
        "target": rule["target"],
        "matched": leaves,
        "missing": missing,
        "conflicts": conflicts,
        "path": list(dict.fromkeys(chain + [rule["code"]])),
        "cf": round(score * rule["cf"], 5),
    }


def level(cf):
    return "High" if cf >= 0.80 else "Medium" if cf >= 0.60 else "Low"


def combine(proofs):
    """Greedily select strongest paths with disjoint observations; overlapping paths cannot inflate CF."""
    ordered = sorted(proofs, key=lambda t: (-t["cf"], -len(t["matched"]), t["code"]))
    used, accepted, score = set(), [], 0.0
    for p in ordered:
        if used.isdisjoint(p["matched"]):
            score += (1 - score) * p["cf"]
            accepted.append(p["code"])
            used.update(p["matched"])
    return round(score, 4), accepted


def analyse(kb, category, fuel, answers):
    facts = {a["key"]: a["value"] for a in answers}
    rules = sorted(scoped(kb, facts, category, fuel), key=rule_order)
    fired, derived, candidate_codes = forward(facts, rules)
    producers = defaultdict(list)
    for r in rules:
        if r["kind"] == "fact":
            producers[r["target"]].append(r)
    probes = [inspect_rule(r, facts, producers) for r in rules]
    fault_ids = {r["code"] for r in rules if r["kind"] == "fault"}
    viable = [t for t in probes if t["code"] in fault_ids and not t["conflicts"]]
    shortlist = [t for t in viable if t["code"] in candidate_codes and t["matched"]]
    groups = defaultdict(list)
    for t in shortlist:
        if t["code"] in fired and not t["missing"]:
            groups[t["target"]].append(t)
    faults = {f["key"]: f for f in kb["faults"]}
    results = []
    for target, proofs in groups.items():
        cf, used = combine(proofs)
        results.append(
            dict(
                **faults[target],
                cf=cf,
                confidence=level(cf),
                rules=[t["code"] for t in proofs],
                counted=used,
                specificity=max(len(t["matched"]) for t in proofs),
            )
        )
    results.sort(key=lambda x: (-x["cf"], -x["specificity"], x["name"]))
    hazards = list(dict.fromkeys(w for k, v in facts.items() if (w := warnings(k, v))))
    stopped = facts.get(SAFETY_KEY) not in (None, "none", "unknown")
    next_key, target = None, None
    if SAFETY_KEY not in facts:
        next_key = SAFETY_KEY
    elif category == "Other" and OTHER_KEY not in facts and not stopped:
        next_key = OTHER_KEY
    elif not stopped:
        candidates = []
        for t in viable:
            keys = [k for k in t["missing"] if k not in facts]
            # Asking around an unknown required premise cannot complete this proof.
            if not keys or any(
                k in facts and facts[k] == "unknown" for k in t["missing"]
            ):
                continue
            if results and t["code"] not in candidate_codes:
                if not any(
                    f["system"] == faults[t["target"]]["system"] for f in results
                ):
                    continue
            coverage = len(t["matched"]) / (len(t["matched"]) + len(t["missing"]))
            candidates.append((t, keys, coverage))
        if candidates:
            focused = [c for c in candidates if c[0]["code"] in candidate_codes]
            if focused:
                best = max(
                    focused, key=lambda c: (c[2], len(c[0]["matched"]), c[0]["cf"])
                )
            else:
                # Shared opening questions eliminate several incompatible goals at once.
                counts = {
                    k: sum(c[1][0] == k for c in candidates)
                    for _, ks, _ in candidates
                    for k in ks
                }
                best = max(candidates, key=lambda c: counts[c[1][0]])
            next_key = best[1][0]
            if best[0]["matched"]:
                target = faults[best[0]["target"]]["name"]
    missing = {k: v for t in viable for k, v in t["missing"].items()}
    return dict(
        facts=facts,
        derived=derived,
        fired=fired,
        probes=probes,
        shortlist=list(dict.fromkeys(faults[t["target"]]["name"] for t in shortlist)),
        results=results,
        warnings=hazards,
        stopped=stopped,
        next_key=next_key,
        goal=target,
        missing=sorted(missing),
        scope_count=len(rules),
        complete=next_key is None,
    )
