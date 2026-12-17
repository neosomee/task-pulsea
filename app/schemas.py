import re

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator


class PlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    visits_count: int | None
    duration_days: int
    price: int


class MembershipCreate(BaseModel):
    plan_id: int = Field(gt=0)


class MembershipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    client_id: int
    plan_id: int
    purchased_at: datetime
    expires_at: datetime
    remaining_visits: int | None
    plan: PlanResponse


class ClientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    phone: str
    active_membership: MembershipResponse | None = None


class VisitResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    client_id: int
    membership_id: int
    visited_at: datetime
    remaining_visits: int | None


class ClientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    phone: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Имя не может быть пустым")
        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        value = value.strip()

        if not re.fullmatch(r"\+?[0-9()\-\s]{7,20}", value):
            raise ValueError("Неверный формат телефона")

        if sum(character.isdigit() for character in value) < 7:
            raise ValueError("Неверный формат телефона")

        return "".join(
            character for character in value
            if character.isdigit() or character == "+"
        )
