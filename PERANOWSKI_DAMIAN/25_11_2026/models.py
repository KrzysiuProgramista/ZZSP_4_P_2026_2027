from typing import List, Optional
from pydantic import BaseModel, Field


class OrderCreate(BaseModel):
    vehicle_id: int = Field(..., gt=0)
    mechanic_id: int = Field(..., gt=0)
    description: str = Field(..., min_length=1)


class OrderServiceCreate(BaseModel):
    service_id: int = Field(..., gt=0)
    hours_worked: float = Field(..., gt=0)
    final_price: float = Field(..., ge=0)


class OrderCreatedResponse(BaseModel):
    id: int
    message: str


class MessageResponse(BaseModel):
    message: str


class OrderServiceItem(BaseModel):
    service_id: int
    service_name: str
    hours_worked: float
    final_price: float


class OrderDetailResponse(BaseModel):
    id: int
    vehicle_id: int
    mechanic_id: int
    received_at: str
    completed_at: Optional[str]
    status: str
    description: str
    services: List[OrderServiceItem]