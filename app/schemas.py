from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
import datetime

class UserBase(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    address: Optional[str] = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    password: Optional[str] = Field(None, min_length=6)



class UserSchema(UserBase):
    user_id: int
    created_at: datetime.datetime
    role: str

    model_config = {"from_attributes": True}


class CategoryBase(BaseModel):
    category_name: str
    description: Optional[str] = None


class CategorySchema(CategoryBase):
    category_id: int

    model_config = {"from_attributes": True}




class ProductBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    stock_qty: int
    category_id: Optional[int]
    brand: Optional[str] = None


class ProductSchema(ProductBase):
    product_id: int
    created_at: datetime.datetime

    model_config = {"from_attributes": True}




class OrderItemBase(BaseModel):
    product_id: int
    quantity: int
    unit_price: float
    subtotal: float


class OrderItemSchema(OrderItemBase):
    order_item_id: int

    model_config = {"from_attributes": True}


class OrderCreate(BaseModel):
    """Client provides only shipping address; server computes totals."""
    shipping_address: Optional[str] = None


class OrderSchema(BaseModel):
    order_id: int
    user_id: int
    order_date: datetime.datetime
    status: str
    total_amount: float
    shipping_address: Optional[str] = None
    order_items: List[OrderItemSchema] = []

    model_config = {"from_attributes": True}




class CartBase(BaseModel):
    user_id: int


class CartSchema(CartBase):
    cart_id: int
    created_at: Optional[datetime.datetime] = None

    model_config = {"from_attributes": True}


class CartItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0)


class CartItemSchema(BaseModel):
    cart_item_id: int
    cart_id: int
    product_id: int
    quantity: int

    model_config = {"from_attributes": True}



class PaymentBase(BaseModel):
    order_id: int
    payment_method: Optional[str] = None
    amount: float
    status: Optional[str] = None
    transaction_id: Optional[str] = None


class PaymentSchema(PaymentBase):
    payment_id: int
    created_at: Optional[datetime.datetime] = None

    model_config = {"from_attributes": True}




class ReviewBase(BaseModel):
    user_id: int
    product_id: int
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None


class ReviewSchema(ReviewBase):
    review_id: int
    created_at: Optional[datetime.datetime] = None

    model_config = {"from_attributes": True}




class ShipmentBase(BaseModel):
    order_id: int
    courier_name: Optional[str] = None
    tracking_number: Optional[str] = None
    status: Optional[str] = None
    estimated_delivery: Optional[datetime.datetime] = None
    delivered_at: Optional[datetime.datetime] = None


class ShipmentSchema(ShipmentBase):
    shipment_id: int

    model_config = {"from_attributes": True}
