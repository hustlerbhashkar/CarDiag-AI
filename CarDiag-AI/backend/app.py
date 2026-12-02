import hashlib
import hmac
import os
import secrets
import time
from collections import Counter
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError
from . import db, engine, schemas as sc, seed
from .pdf import render


@asynccontextmanager
async def lifespan(_):
    db.initialize()
    yield


app = FastAPI(
    title="CarDiag-AI",
    description="Explainable automotive expert system. Create a browser workspace via POST /api/workspace first. Mutations use same-origin JSON. Administrator credentials come from CARDIAG_ADMIN_PASSWORD.",
    version="1.0.0",
    lifespan=lifespan,
)


def fail(status, detail):
    raise HTTPException(status, detail)


def digest(t):
    return hashlib.sha256(t.encode()).hexdigest()


S = Depends(db.session)
SECURE = os.getenv("CARDIAG_SECURE_COOKIES", "0") == "1"


@app.middleware("http")
async def guard(request, call_next):
    if request.url.path.startswith("/api/") and request.method not in (
        "GET",
        "HEAD",
        "OPTIONS",
    ):
        origin = request.headers.get("origin")
        if origin and (
            urlsplit(origin).netloc != request.headers.get("host")
            or urlsplit(origin).scheme not in ("http", "https")
        ):
            return JSONResponse(
                {"detail": "Use the same origin as the application."}, 403
            )
        if "application/json" not in request.headers.get("content-type", ""):
            return JSONResponse({"detail": "Send application/json."}, 415)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["X-Frame-Options"] = "DENY"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(StaleDataError)
async def stale(_, exc):
    return JSONResponse(
        {"detail": "This consultation changed. Reload to continue."}, 409
    )


@app.exception_handler(IntegrityError)
async def conflict(_, exc):
    return JSONResponse(
        {"detail": "A record conflicts with existing data. Refresh and retry."}, 409
    )


def cookie(response, name, token, age):
    response.set_cookie(
        name,
        token,
        max_age=age,
        httponly=True,
        samesite="strict",
        secure=SECURE,
        path="/",
    )


def current(request: Request, s: Session = S):
    u = s.scalar(
        select(db.User).where(
            db.User.token_hash == digest(request.cookies.get("cardiag_session", ""))
        )
    )
    if not u:
        fail(401, "Open your workspace to continue.")
    return u


U = Depends(current)


def admin_ok(request, s, u):
    item = s.get(db.Setting, "admin_" + u.id)
    if not item:
        return False
    expiry, key = item.value.split("|", 1)
    return float(expiry) > time.time() and hmac.compare_digest(
        digest(request.cookies.get("cardiag_admin", "")), key
    )


def admin(request: Request, s: Session = S, u=U):
    if not admin_ok(request, s, u):
        fail(403, "Administrator sign-in required.")
    return u


A = Depends(admin)


@app.post("/api/workspace")
def workspace(request: Request, response: Response, s: Session = S):
    token = request.cookies.get("cardiag_session", "")
    u = s.scalar(select(db.User).where(db.User.token_hash == digest(token)))
    if not u:
        token = secrets.token_urlsafe(36)
        u = db.User(token_hash=digest(token))
        s.add(u)
        s.commit()
        cookie(response, "cardiag_session", token, 60 * 60 * 24 * 365)
    return {
        "admin": admin_ok(request, s, u),
        "systems": seed.SYSTEMS,
        "fuels": seed.FUELS,
    }


@app.post("/api/auth/login")
def login(payload: sc.Login, request: Request, response: Response, s: Session = S, u=U):
    password = os.getenv("CARDIAG_ADMIN_PASSWORD", "")
    if len(password) < 12:
        fail(
            503,
            "Set CARDIAG_ADMIN_PASSWORD to at least 12 characters on the server and restart it.",
        )
    addr = digest(request.client.host if request.client else "local")
    s.connection().exec_driver_sql("BEGIN IMMEDIATE")
    attempt = s.get(db.LoginAttempt, addr)
    if attempt and time.time() - attempt.since >= 900:
        s.delete(attempt)
        s.flush()
        attempt = None
    if attempt and attempt.count >= 8:
        fail(429, "Too many attempts. Try again in 15 minutes.")
    if not hmac.compare_digest(digest(password), digest(payload.password)):
        if attempt:
            attempt.count += 1
        else:
            s.add(db.LoginAttempt(addr=addr, count=1, since=time.time()))
        s.commit()
        fail(401, "Incorrect administrator password.")
    if attempt:
        s.delete(attempt)
    token = secrets.token_urlsafe(36)
    s.merge(
        db.Setting(key="admin_" + u.id, value=f"{time.time() + 3600}|{digest(token)}")
    )
    s.commit()
    cookie(response, "cardiag_admin", token, 3600)
    return {"admin": True}


@app.post("/api/auth/logout")
def logout(response: Response, s: Session = S, u=U):
    if item := s.get(db.Setting, "admin_" + u.id):
        s.delete(item)
        s.commit()
    response.delete_cookie("cardiag_admin", path="/")
    return {"admin": False}


def vehicle_info(v):
    return {k: x for k, x in db.record(v).items() if k != "owner"}


@app.get("/api/vehicles")
def vehicles(s: Session = S, u=U):
    return [
        vehicle_info(v)
        for v in s.scalars(
            select(db.Vehicle)
            .where(db.Vehicle.owner == u.id)
            .order_by(db.Vehicle.created.desc(), db.Vehicle.id)
        )
    ]


@app.post("/api/vehicles", status_code=201)
def add_vehicle(body: sc.VehicleIn, s: Session = S, u=U):
    v = db.Vehicle(owner=u.id, **body.model_dump())
    s.add(v)
    s.commit()
    return vehicle_info(v)


def own(s, model, uid, user):
    x = s.get(model, uid)
    if not x or x.owner != user.id:
        fail(404, "Record not found in this workspace.")
    return x


def state(s, c):
    v = s.get(db.Vehicle, c.vehicle_id)
    a = engine.analyse(c.kb, c.category, v.fuel, c.answers)
    symptoms = {x["key"]: x for x in c.kb["symptoms"]}
    q = symptoms.get(a["next_key"])
    if q:
        q = dict(
            q,
            goal=a["goal"],
            warnings={
                v: w for v in q["options"] if (w := engine.warnings(q["key"], v))
            },
        )
    eligible = engine.scoped(c.kb, a["facts"], c.category, v.fuel)
    keys = {k for r in eligible for k in r["conditions"] if k in symptoms}
    total = max(len(c.answers) + int(bool(q)), len(keys) + 1 + (c.category == "Other"))
    return {
        "id": c.id,
        "revision": c.revision,
        "category": c.category,
        "vehicle": vehicle_info(v),
        "answers": c.answers,
        "warnings": a["warnings"],
        "question": q,
        "complete": a["complete"],
        "stopped": a["stopped"],
        "progress": 100 if not q else min(95, round(100 * len(c.answers) / total)),
        "final": bool(s.get(db.Result, c.id)),
    }


def analyse(s, c):
    return engine.analyse(
        c.kb, c.category, s.get(db.Vehicle, c.vehicle_id).fuel, c.answers
    )


def writable(s, body, u):
    c = own(s, db.Consultation, body.id, u)
    if c.revision != body.revision:
        fail(409, "Outdated consultation. Reload to continue.")
    if s.get(db.Result, c.id):
        fail(409, "This report has been finalized.")
    return c


@app.post("/api/diagnosis/start", status_code=201)
def start(body: sc.Start, s: Session = S, u=U):
    own(s, db.Vehicle, body.vehicle_id, u)
    c = db.Consultation(
        owner=u.id,
        vehicle_id=body.vehicle_id,
        category=body.category,
        kb=db.catalog(s),
        answers=[],
    )
    s.add(c)
    s.commit()
    return state(s, c)


@app.post("/api/diagnosis/answer")
def answer(body: sc.Answer, s: Session = S, u=U):
    c = writable(s, body, u)
    q = state(s, c)["question"]
    if not q or q["key"] != body.key or body.value not in q["options"] + ["unknown"]:
        fail(422, "Answer the current question using one of its options.")
    c.answers = [
        *c.answers,
        dict(key=body.key, value=body.value, label=q["label"], goal=q["goal"]),
    ]
    s.commit()
    return state(s, c)


@app.post("/api/diagnosis/previous")
def previous(body: sc.Version, s: Session = S, u=U):
    c = writable(s, body, u)
    if not c.answers:
        fail(422, "Already at the first question.")
    c.answers = c.answers[:-1]
    s.commit()
    return state(s, c)


@app.get("/api/consultations/{uid}")
def resume(uid: str, s: Session = S, u=U):
    return state(s, own(s, db.Consultation, uid, u))


@app.post("/api/diagnosis/forward-chaining")
def forward(body: sc.Ref, s: Session = S, u=U):
    a = analyse(s, own(s, db.Consultation, body.id, u))
    return {k: a[k] for k in ["facts", "derived", "fired", "shortlist"]}


@app.post("/api/diagnosis/backward-chaining")
def backward(body: sc.Ref, s: Session = S, u=U):
    a = analyse(s, own(s, db.Consultation, body.id, u))
    return {k: a[k] for k in ["probes", "next_key", "goal", "missing"]}


def fetched_report(s, c):
    r = s.get(db.Result, c.id)
    if not r:
        fail(409, "Finish the consultation to generate a report.")
    return {**r.report, "trace": s.get(db.Trace, c.id).detail, "saved": c.saved}


@app.post("/api/diagnosis/final-result")
def finish(body: sc.Version, s: Session = S, u=U):
    c = own(s, db.Consultation, body.id, u)
    if s.get(db.Result, c.id):
        return fetched_report(s, c)
    if c.revision != body.revision:
        fail(409, "Outdated consultation. Reload to continue.")
    a = analyse(s, c)
    if not a["complete"]:
        fail(409, "Complete the outstanding question first.")
    names = {q["key"]: q["label"] for q in c.kb["symptoms"]}

    def evidence(d):
        return ", ".join(f"{names.get(k, k)} = {v}" for k, v in d.items())

    probes = []
    for t in a["probes"]:
        status = (
            "Fired"
            if t["code"] in a["fired"]
            else "Rejected"
            if t["conflicts"]
            else "Unverified"
        )
        probes.append(
            dict(
                **t,
                status=status,
                matched_text=evidence(t["matched"]),
                missing_text=evidence(t["missing"]),
                conflict_text=", ".join(
                    f"{names.get(k, k)} expected {v['expected']}, observed {v['observed']}"
                    for k, v in t["conflicts"].items()
                ),
            )
        )
    stages = []
    last_shortlist = []
    fuel = s.get(db.Vehicle, c.vehicle_id).fuel
    for index, answer in enumerate(c.answers, start=1):
        step = engine.analyse(c.kb, c.category, fuel, c.answers[:index])
        if step["shortlist"] != last_shortlist:
            last_shortlist = step["shortlist"]
            stages.append(
                {
                    "observation": answer["label"],
                    "value": answer["value"],
                    "hypotheses": last_shortlist,
                }
            )
    trace = dict(
        probes=probes,
        derived=a["derived"],
        fired=a["fired"],
        shortlist=a["shortlist"],
        stages=stages,
    )
    reason = (
        "The consultation stopped for an immediate safety hazard."
        if a["stopped"]
        else "The issue area is unknown, so the engine could not select a relevant subsystem."
        if c.category == "Other" and a["facts"].get(seed.OTHER_KEY) == "unknown"
        else "The knowledge base has no applicable rules for this subsystem and fuel type."
        if not a["scope_count"]
        else "Some required observations are unknown."
        if a["missing"]
        else "The observations contradict all applicable fault rules."
    )
    report = dict(
        id=c.id,
        created=db.now(),
        vehicle=vehicle_info(s.get(db.Vehicle, c.vehicle_id)),
        category=c.category,
        results=a["results"],
        title=a["results"][0]["name"] if a["results"] else engine.REASON_NONE,
        reason=reason if not a["results"] else "",
        warnings=a["warnings"],
        answers=c.answers,
        missing=[names.get(k, k) for k in a["missing"]],
        stopped=a["stopped"],
    )
    s.add_all([db.Result(id=c.id, report=report), db.Trace(id=c.id, detail=trace)])
    c.revision += 1
    s.commit()
    return fetched_report(s, c)


@app.post("/api/diagnosis/{uid}/save")
def save(uid: str, s: Session = S, u=U):
    c = own(s, db.Consultation, uid, u)
    fetched_report(s, c)
    c.saved = True
    s.commit()
    return {"saved": True}


def rows(s, user=None, saved=False):
    q = (
        select(db.Consultation, db.Result)
        .join(db.Result)
        .order_by(db.Result.created.desc(), db.Consultation.id.desc())
    )
    if user:
        q = q.where(db.Consultation.owner == user.id)
    if saved:
        q = q.where(db.Consultation.saved.is_(True))
    return [
        dict(
            id=c.id,
            title=r.report["title"],
            created=r.created,
            category=c.category,
            vehicle=r.report["vehicle"],
            confidence=r.report["results"][0]["confidence"]
            if r.report["results"]
            else None,
            saved=c.saved,
        )
        for c, r in s.execute(q)
    ]


@app.get("/api/diagnosis/history")
def history(s: Session = S, u=U):
    return rows(s, u, True)


@app.get("/api/diagnosis/{uid}/pdf")
def pdf(uid: str, s: Session = S, u=U):
    report = fetched_report(s, own(s, db.Consultation, uid, u))
    return Response(
        render(report),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="CarDiag-{uid[:8]}.pdf"'
        },
    )


@app.get("/api/diagnosis/{uid}")
def get_report(uid: str, s: Session = S, u=U):
    return fetched_report(s, own(s, db.Consultation, uid, u))


@app.delete("/api/diagnosis/{uid}")
def remove(uid: str, s: Session = S, u=U):
    c = own(s, db.Consultation, uid, u)
    s.delete(c)
    s.commit()
    return {"deleted": True}


def metrics(items):
    counts = Counter(r["title"] for r in items if r["confidence"])
    today = datetime.now(timezone.utc).date()
    days = [(today - timedelta(days=i)).isoformat() for i in reversed(range(7))]
    trend = Counter(r["created"][:10] for r in items)
    return dict(
        total=len(items),
        conclusive=sum(counts.values()),
        saved=sum(r["saved"] for r in items),
        recent=items[:8],
        frequent=counts.most_common(6),
        trend=[{"date": d, "sessions": trend[d]} for d in days],
    )


@app.get("/api/dashboard/stats")
def stats(s: Session = S, u=U):
    return metrics(rows(s, u))


@app.get("/api/knowledge-base")
def catalog(s: Session = S, u=U):
    return db.catalog(s)


@app.get("/api/knowledge-base/rules")
def rules(s: Session = S, u=U):
    return db.catalog(s)["rules"]


@app.get("/api/admin/sessions")
def admin_sessions(s: Session = S, auth=A):
    all_rows = rows(s)
    completed = {r["id"] for r in all_rows}
    for c in s.scalars(
        select(db.Consultation).order_by(db.Consultation.created.desc())
    ):
        if c.id not in completed:
            all_rows.append(
                dict(
                    id=c.id,
                    title="Consultation in progress",
                    created=c.created,
                    category=c.category,
                    vehicle=vehicle_info(s.get(db.Vehicle, c.vehicle_id)),
                    confidence=None,
                    saved=False,
                )
            )
    return {
        "sessions": sorted(all_rows, key=lambda r: r["created"], reverse=True),
        "stats": metrics([r for r in all_rows if r["id"] in completed]),
    }


@app.post("/api/knowledge-base/symptoms", status_code=201)
def add_symptom(body: sc.SymptomIn, s: Session = S, auth=A):
    if any(
        r.target == body.key
        for r in s.scalars(select(db.Rule).where(db.Rule.kind == "fact"))
    ):
        fail(422, "This name is a derived fact.")
    s.add(db.Symptom(**body.model_dump()))
    s.commit()
    return body


@app.post("/api/knowledge-base/faults", status_code=201)
def add_fault(body: sc.FaultIn, s: Session = S, auth=A):
    s.add(db.Fault(**body.model_dump()))
    s.commit()
    return body


def validate_rules(kb, rules):
    symptoms = {v["key"]: v for v in kb["symptoms"]}
    faults = {v["key"] for v in kb["faults"]}
    producers = {}
    for r in rules:
        if r["kind"] == "fact":
            if r["target"] in symptoms:
                fail(422, "Derived fact names must differ from observed symptom keys.")
            producers.setdefault(r["target"], []).append(r)
        elif r["target"] not in faults:
            fail(422, "Select an existing fault.")
    for r in rules:
        for k, v in r["conditions"].items():
            if k in (seed.SAFETY_KEY, seed.OTHER_KEY):
                fail(422, "Triage answers cannot be diagnostic premises.")
            if k in symptoms and v in symptoms[k]["options"]:
                continue
            if k in producers and v == "yes":
                if all(
                    any(
                        cat in p["categories"] and fuel in p["fuels"]
                        for p in producers[k]
                    )
                    for cat in r["categories"]
                    for fuel in r["fuels"]
                ):
                    continue
            fail(422, f"Unavailable premise or unsupported scope: {k} = {v}")

    def visit(k, path):
        if k in path:
            fail(422, "A derived fact depends on itself.")
        for r in producers.get(k, []):
            for child in r["conditions"]:
                if child in producers:
                    visit(child, path | {k})

    for k in producers:
        visit(k, set())


def write_rule(s, body, old=None):
    kb = db.catalog(s)
    rule = body.model_dump()
    validate_rules(kb, [r for r in kb["rules"] if r["code"] != body.code] + [rule])
    if old:
        for k, v in rule.items():
            setattr(old, k, v)
    else:
        s.add(db.Rule(**rule))
    s.commit()
    return rule


@app.post("/api/knowledge-base/rules", status_code=201)
def add_rule(body: sc.RuleIn, s: Session = S, auth=A):
    s.connection().exec_driver_sql("BEGIN IMMEDIATE")
    if s.get(db.Rule, body.code):
        fail(409, "That rule code already exists.")
    return write_rule(s, body)


@app.put("/api/knowledge-base/rules/{code}")
def edit_rule(code: str, body: sc.RuleIn, s: Session = S, auth=A):
    s.connection().exec_driver_sql("BEGIN IMMEDIATE")
    old = s.get(db.Rule, code)
    if not old:
        fail(404, "Rule not found.")
    if code != body.code:
        fail(422, "Keep the original rule code.")
    return write_rule(s, body, old)


@app.delete("/api/knowledge-base/rules/{code}")
def delete_rule(code: str, s: Session = S, auth=A):
    s.connection().exec_driver_sql("BEGIN IMMEDIATE")
    old = s.get(db.Rule, code)
    if not old:
        fail(404, "Rule not found.")
    kb = db.catalog(s)
    validate_rules(kb, [r for r in kb["rules"] if r["code"] != code])
    s.delete(old)
    s.commit()
    return {"deleted": True}


dist = db.ROOT / "frontend" / "dist"
if dist.exists():
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def site(path: str):
        if path.startswith("api/"):
            fail(404, "Unknown API endpoint.")
        if path in ("vehicle-scan.webp", "favicon.svg"):
            return FileResponse(dist / path)
        return FileResponse(dist / "index.html")
