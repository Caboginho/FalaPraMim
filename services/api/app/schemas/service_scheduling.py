from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class ServiceHoursDay(BaseModel):
    weekday: int = Field(ge=0, le=6, description="0=segunda-feira, 6=domingo")
    opens_minute: int = Field(ge=0, le=1425)
    closes_minute: int = Field(ge=15, le=1440)

    @model_validator(mode="after")
    def validate_window(self) -> ServiceHoursDay:
        if self.opens_minute >= self.closes_minute:
            raise ValueError("O fechamento precisa ocorrer depois da abertura")
        if self.opens_minute % 15 or self.closes_minute % 15:
            raise ValueError("Os horários precisam usar intervalos de 15 minutos")
        return self


class ServiceHoursReplace(BaseModel):
    days: list[ServiceHoursDay] = Field(max_length=7)

    @model_validator(mode="after")
    def validate_unique_weekdays(self) -> ServiceHoursReplace:
        weekdays = [day.weekday for day in self.days]
        if len(weekdays) != len(set(weekdays)):
            raise ValueError("Informe no máximo um período para cada dia da semana")
        return self


class ServiceHoursOut(ServiceHoursDay):
    id: str

    model_config = ConfigDict(from_attributes=True)


class ServiceCartItem(BaseModel):
    product_id: str
    quantity: int = Field(gt=0, le=20)


class AvailableSlotsRequest(BaseModel):
    date: date
    items: list[ServiceCartItem] = Field(min_length=1, max_length=10)


class AvailableSlotOut(BaseModel):
    starts_at: datetime
    ends_at: datetime
    timezone: str
    local_start_at: str


class ServiceAppointmentOut(BaseModel):
    id: str
    product_id: str
    starts_at: datetime
    ends_at: datetime
    timezone: str
    status: str

    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def local_start_at(self) -> str:
        from zoneinfo import ZoneInfo

        return self.starts_at.astimezone(ZoneInfo(self.timezone)).isoformat(
            timespec="minutes"
        )
