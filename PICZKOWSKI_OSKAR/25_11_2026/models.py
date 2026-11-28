
from pydantic import BaseModel, Field


class OrderCreateRequest(BaseModel):
    vehicle_id: int = Field(..., gt=0, description="ID of an existing vehicle")
    mechanic_id: int = Field(..., gt=0, description="ID of an active mechanic")
    description: str = Field(..., min_length=1, description="Description of the reported issue")


class OrderCreateResponse(BaseModel):
    id: int
    status: str = "received"
    message: str = "Service order created successfully"


class AddServiceRequest(BaseModel):
    service_id: int = Field(..., gt=0, description="ID of an existing service")
    hours_worked: float = Field(..., gt=0, description="Hours worked (must be > 0)")
    final_price: float = Field(..., ge=0, description="Total charged price (must be >= 0)")


class OrderServiceItem(BaseModel):
    service_id: int
    service_name: str
    hours_worked: float
    final_price: float


class OrderDetailsResponse(BaseModel):
    id: int
    vehicle_id: int
    mechanic_id: int
    received_at: str
    completed_at: str | None
    status: str
    description: str
    services: list[OrderServiceItem]
    total_price: float


class MessageResponse(BaseModel):
    message: str
