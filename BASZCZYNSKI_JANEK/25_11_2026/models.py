from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


class OrderCreateRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    vehicleId: int = Field(..., gt=0, alias="vehicle_id")
    mechanicId: int = Field(..., gt=0, alias="mechanic_id")
    description: str = Field(..., min_length=1)

    @field_validator("description")
    @classmethod
    def validateDescription(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("description must not be empty or whitespace")
        return cleaned


class AddServiceRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    serviceId: int = Field(..., gt=0, alias="service_id")
    hoursWorked: float = Field(..., gt=0, alias="hours_worked")
    finalPrice: float = Field(..., ge=0, alias="final_price")


class OrderServiceLineResponse(BaseModel):
    serviceId: int
    serviceName: str
    hoursWorked: float
    finalPrice: float


class OrderDetailsResponse(BaseModel):
    id: int
    vehicleId: int
    mechanicId: int
    receivedAt: str
    completedAt: Optional[str] = None
    status: str
    description: str
    customerName: str
    vehicleInfo: str
    mechanicName: str
    totalValue: float
    services: list[OrderServiceLineResponse]