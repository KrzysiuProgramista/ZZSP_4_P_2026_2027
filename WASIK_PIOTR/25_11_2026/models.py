from __future__ import annotations

from pydantic import BaseModel, Field


class OrderCreateRequest(BaseModel):
    vehicle_id: int = Field(..., gt=0, description="ID of the vehicle being serviced")
    mechanic_id: int = Field(..., gt=0, description="ID of the assigned mechanic")
    description: str = Field(..., min_length=1, max_length=1000, description="Problem description")


class OrderCreateResponse(BaseModel):
    id: int
    status: str


class AddServiceRequest(BaseModel):
    service_id: int = Field(..., gt=0, description="ID of the service to add")
    hours_worked: float = Field(..., gt=0, description="Hours worked on this service line (> 0)")
    final_price: float = Field(..., ge=0, description="Total price charged for this service line (>= 0)")


class ServiceLineResponse(BaseModel):
    service_id: int
    service_name: str
    base_price: float
    hours_worked: float
    final_price: float


class OrderDetailResponse(BaseModel):
    id: int
    vehicle_id: int
    mechanic_id: int
    received_at: str
    completed_at: str | None = None
    status: str
    description: str
    customer_id: int
    customer_name: str
    vehicle_summary: str
    mechanic_name: str
    services: list[ServiceLineResponse]
    total_hours: float
    total_price: float


class MessageResponse(BaseModel):
    message: str
    order_id: int
    status: str
