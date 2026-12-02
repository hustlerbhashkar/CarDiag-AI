from datetime import date
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator
from .seed import FUELS, SYSTEMS

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=90)
]
Key = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,49}$")]
Code = Annotated[str, StringConstraints(pattern=r"^[A-Z][A-Z0-9_]{0,23}$")]
SessionID = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}$")]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class VehicleIn(Input):
    manufacturer: Name
    model: Name
    year: int = Field(ge=1886, le=date.today().year + 1)
    fuel: Literal["Petrol", "Diesel", "CNG", "Electric", "Hybrid"]
    transmission: Literal["Manual", "Automatic"]
    km: int = Field(ge=0, le=9999999)


class Start(Input):
    vehicle_id: SessionID
    category: Name

    @field_validator("category")
    @classmethod
    def category_exists(cls, v):
        if v not in SYSTEMS:
            raise ValueError("Select a listed subsystem")
        return v


class Ref(Input):
    id: SessionID


class Version(Ref):
    revision: int = Field(ge=1)


class Answer(Version):
    key: Key
    value: Name


class Login(Input):
    password: str = Field(min_length=1, max_length=256)


class SymptomIn(Input):
    key: Key
    label: Name
    question: str = Field(min_length=3, max_length=280)
    options: list[Name] = Field(min_length=2, max_length=12)
    hint: str = Field(
        default="Use a previous observation or choose Unknown.", max_length=360
    )

    @field_validator("options")
    @classmethod
    def valid_options(cls, v):
        if len(set(v)) != len(v) or "unknown" in [s.lower() for s in v]:
            raise ValueError("Options must be distinct; Unknown is added automatically")
        return v


class FaultIn(Input):
    key: Key
    name: Name
    system: Name
    severity: Literal["Routine", "Prompt inspection", "Urgent"]
    explanation: str = Field(min_length=4, max_length=1000)
    advice: str = Field(min_length=4, max_length=1000)

    @field_validator("system")
    @classmethod
    def valid_system(cls, v):
        if v not in SYSTEMS:
            raise ValueError("Unknown subsystem")
        return v


class RuleIn(Input):
    code: Code
    categories: list[Name] = Field(min_length=1, max_length=9)
    fuels: list[Name] = Field(min_length=1, max_length=5)
    conditions: dict[Key, Name] = Field(min_length=1, max_length=12)
    kind: Literal["fault", "fact"]
    target: Key
    cf: float = Field(ge=0, le=1, allow_inf_nan=False)

    @field_validator("categories", "fuels")
    @classmethod
    def allowed(cls, v, info):
        allowed = FUELS if info.field_name == "fuels" else SYSTEMS[:-1]
        if len(set(v)) != len(v) or any(x not in allowed for x in v):
            raise ValueError("Unknown or repeated scope")
        return v
