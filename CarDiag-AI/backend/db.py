import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from sqlalchemy import JSON, ForeignKey, create_engine, event, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from . import seed

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("CARDIAG_DATA_DIR", ROOT / "data"))
DATA.mkdir(parents=True, exist_ok=True)
engine = create_engine(
    "sqlite:///" + str((DATA / "cardiag.sqlite3").resolve()),
    connect_args={"check_same_thread": False, "timeout": 20},
)


@event.listens_for(engine, "connect")
def configure(conn, _):
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=20000")


DB = sessionmaker(engine, expire_on_commit=False)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def uid():
    return uuid4().hex


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    token_hash: Mapped[str] = mapped_column(unique=True)
    created: Mapped[str] = mapped_column(default=now)


class Vehicle(Base):
    __tablename__ = "vehicles"
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    owner: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    manufacturer: Mapped[str]
    model: Mapped[str]
    year: Mapped[int]
    fuel: Mapped[str]
    transmission: Mapped[str]
    km: Mapped[int]
    created: Mapped[str] = mapped_column(default=now)


class Symptom(Base):
    __tablename__ = "symptoms"
    key: Mapped[str] = mapped_column(primary_key=True)
    label: Mapped[str]
    question: Mapped[str]
    hint: Mapped[str]
    options: Mapped[list] = mapped_column(JSON)


class Fault(Base):
    __tablename__ = "faults"
    key: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    system: Mapped[str]
    severity: Mapped[str]
    explanation: Mapped[str]
    advice: Mapped[str]


class Rule(Base):
    __tablename__ = "rules"
    code: Mapped[str] = mapped_column(primary_key=True)
    categories: Mapped[list] = mapped_column(JSON)
    fuels: Mapped[list] = mapped_column(JSON)
    conditions: Mapped[dict] = mapped_column(JSON)
    kind: Mapped[str]
    target: Mapped[str]
    cf: Mapped[float]


class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(primary_key=True)
    value: Mapped[str]


class Consultation(Base):
    __tablename__ = "diagnostic_sessions"
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    owner: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    vehicle_id: Mapped[str] = mapped_column(ForeignKey("vehicles.id"))
    category: Mapped[str]
    created: Mapped[str] = mapped_column(default=now)
    kb: Mapped[dict] = mapped_column(JSON)
    answers: Mapped[list] = mapped_column(JSON, default=list)
    revision: Mapped[int] = mapped_column(default=1)
    saved: Mapped[bool] = mapped_column(default=False)
    __mapper_args__ = {"version_id_col": revision}


class Result(Base):
    __tablename__ = "diagnosis_results"
    id: Mapped[str] = mapped_column(
        ForeignKey("diagnostic_sessions.id", ondelete="CASCADE"), primary_key=True
    )
    created: Mapped[str] = mapped_column(default=now)
    report: Mapped[dict] = mapped_column(JSON)


class Trace(Base):
    __tablename__ = "reasoning_traces"
    id: Mapped[str] = mapped_column(
        ForeignKey("diagnostic_sessions.id", ondelete="CASCADE"), primary_key=True
    )
    detail: Mapped[dict] = mapped_column(JSON)


class LoginAttempt(Base):
    __tablename__ = "login_throttle"
    addr: Mapped[str] = mapped_column(primary_key=True)
    count: Mapped[int]
    since: Mapped[float]


def record(row):
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}


def catalog(s):
    return {
        k: [record(row) for row in s.scalars(select(cls).order_by(pk))]
        for k, cls, pk in [
            ("symptoms", Symptom, Symptom.key),
            ("faults", Fault, Fault.key),
            ("rules", Rule, Rule.code),
        ]
    }


def initialize():
    Base.metadata.create_all(engine)
    with DB.begin() as s:
        s.connection().exec_driver_sql("BEGIN IMMEDIATE")
        if not s.get(Setting, "seed_version"):
            for model, rows in [
                (Symptom, seed.SYMPTOMS),
                (Fault, seed.FAULTS),
                (Rule, seed.RULES),
            ]:
                s.add_all([model(**row) for row in rows])
            s.add(Setting(key="seed_version", value="1"))


def session():
    with DB() as s:
        yield s
