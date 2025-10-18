"""Main FastAPI application with routes wired to CRUD functions."""

from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from .auth import get_current_admin
from . import crud, models, schemas
from .database import get_db
from .auth import verify_password, create_access_token, get_current_user

app = FastAPI(title="FastAPI with PostgreSQL and Alembic")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



# Authentication: login

@app.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """
    OAuth2-compatible login, returns a JWT bearer token.
    form_data.username should be the user's email.
    """
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/users/me", response_model=schemas.UserSchema)
def read_users_me(current_user: models.User = Depends(get_current_user)):
    """Return the currently authenticated user."""
    return current_user

# User endpoints

@app.post("/users/", response_model=schemas.UserSchema, status_code=status.HTTP_201_CREATED)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """Create a new user (registration)."""
    db_user = crud.get_user_by_email(db, email=user.email)
    if db_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    return crud.create_user(db=db, user_in=user)




@app.get("/users/{user_id}", response_model=schemas.UserSchema)
def read_user(user_id: int, db: Session = Depends(get_db)):
    """Get a user by ID."""
    db_user = crud.get_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return db_user


@app.put("/users/{user_id}", response_model=schemas.UserSchema)
def update_user(user_id: int, user: schemas.UserUpdate, db: Session = Depends(get_db)):
    """Update a user by ID."""
    db_user = crud.get_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if user.email:
        existing_user = crud.get_user_by_email(db, email=user.email)
        if existing_user and existing_user.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered by another user")

    updated_user = crud.update_user(db, user_id=user_id, user_update=user)
    return updated_user


@app.delete("/users/{user_id}", response_model=schemas.UserSchema)
def delete_user(user_id: int, db: Session = Depends(get_db)):
    """Delete a user by ID."""
    db_user = crud.delete_user(db, user_id=user_id)
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return db_user

# Category endpoints




@app.get("/categories/", response_model=List[schemas.CategorySchema])
def read_categories(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_categories(db, skip=skip, limit=limit)


@app.get("/categories/{category_id}", response_model=schemas.CategorySchema)
def read_category(category_id: int, db: Session = Depends(get_db)):
    cat = crud.get_category(db, category_id)
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    return cat


@app.put("/categories/{category_id}", response_model=schemas.CategorySchema)
def update_category(category_id: int, category: schemas.CategoryBase, db: Session = Depends(get_db)):
    updated = crud.update_category(db, category_id, category.dict())
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    return updated


@app.delete("/categories/{category_id}", response_model=schemas.CategorySchema)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    deleted = crud.delete_category(db, category_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    return deleted

# Product endpoints


@app.get("/products/", response_model=List[schemas.ProductSchema], dependencies=[Depends(get_current_admin)])
def read_products(
    skip: int = 0,
    limit: int = 100,
    category_id: Optional[int] = None,
    search: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    db: Session = Depends(get_db),
):
    return crud.get_products(db, skip=skip, limit=limit, category_id=category_id, search=search, min_price=min_price, max_price=max_price)


@app.get("/products/{product_id}", response_model=schemas.ProductSchema)
def read_product(product_id: int, db: Session = Depends(get_db)):
    product = crud.get_product(db, product_id=product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product



# Cart endpoints

@app.post("/cart/{user_id}/add", response_model=schemas.CartItemSchema, dependencies=[Depends(get_current_user)])
def add_item_to_cart(user_id: int, item: schemas.CartItemCreate, db: Session = Depends(get_db)):
    return crud.add_item_to_cart(db=db, user_id=user_id, item=item)


@app.get("/cart/{user_id}", response_model=List[schemas.CartItemSchema],  dependencies=[Depends(get_current_user)])
def get_cart_items(user_id: int, db: Session = Depends(get_db)):
    cart = crud.get_cart_by_user(db, user_id)
    if not cart:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart not found")
    return crud.list_cart_items(db, cart.cart_id)


@app.put("/cart/item/{cart_item_id}", response_model=schemas.CartItemSchema,  dependencies=[Depends(get_current_user)])
def update_cart_item(cart_item_id: int, quantity: int, db: Session = Depends(get_db)):
    updated = crud.update_cart_item(db, cart_item_id=cart_item_id, quantity=quantity)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found")
    return updated


@app.delete("/cart/item/{cart_item_id}", response_model=schemas.CartItemSchema, dependencies=[Depends(get_current_user) ])  
def remove_cart_item(cart_item_id: int, db: Session = Depends(get_db)):
    deleted = crud.remove_cart_item(db, cart_item_id=cart_item_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found")
    return deleted



# Order endpoints

@app.post("/orders/{user_id}", response_model=schemas.OrderSchema)
def create_order(user_id: int, shipping: Optional[schemas.OrderCreate] = None, db: Session = Depends(get_db)):
    """
    Create an order from the user's cart.
    The server computes totals and validates stock.
    """
    try:
        shipping_address = shipping.shipping_address if shipping else None
        return crud.create_order_from_cart(db, user_id=user_id, shipping_address=shipping_address)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@app.get("/orders/{order_id}", response_model=schemas.OrderSchema)
def read_order(order_id: int, db: Session = Depends(get_db)):
    order = crud.get_order(db, order_id=order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


@app.get("/orders/user/{user_id}", response_model=List[schemas.OrderSchema])
def read_orders_for_user(user_id: int, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.list_orders_for_user(db, user_id=user_id, skip=skip, limit=limit)


@app.put("/orders/{order_id}/status", response_model=schemas.OrderSchema)
def update_order_status(order_id: int, new_status: str, db: Session = Depends(get_db)):
    updated = crud.update_order_status(db, order_id=order_id, new_status=new_status)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return updated


@app.delete("/orders/{order_id}", response_model=schemas.OrderSchema)
def delete_order(order_id: int, db: Session = Depends(get_db)):
    deleted = crud.delete_order(db, order_id=order_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return deleted



# Payment endpoints

@app.post("/payments/", response_model=schemas.PaymentSchema,  dependencies=[Depends(get_current_user)])
def create_payment(payment: schemas.PaymentBase, db: Session = Depends(get_db)):
    return crud.create_payment(db, payment)


@app.get("/payments/{payment_id}", response_model=schemas.PaymentSchema)
def get_payment(payment_id: int, db: Session = Depends(get_db)):
    pay = crud.get_payment(db, payment_id=payment_id)
    if not pay:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")
    return pay


@app.put("/payments/{payment_id}/status", response_model=schemas.PaymentSchema)
def update_payment(payment_id: int, status: str, db: Session = Depends(get_db)):
    updated = crud.update_payment_status(db, payment_id=payment_id, status=status)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")
    return updated


# Review endpoints

@app.post("/reviews/", response_model=schemas.ReviewSchema)
def create_review(review: schemas.ReviewBase, db: Session = Depends(get_db)):
    return crud.create_review(db, review)


@app.get("/reviews/product/{product_id}", response_model=List[schemas.ReviewSchema])
def read_reviews_for_product(product_id: int, db: Session = Depends(get_db)):
    return crud.list_reviews_for_product(db, product_id=product_id)


@app.delete("/reviews/{review_id}", response_model=schemas.ReviewSchema)
def delete_review(review_id: int, db: Session = Depends(get_db)):
    deleted = crud.delete_review(db, review_id=review_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    return deleted

# Shipment endpoints

@app.post("/shipments/", response_model=schemas.ShipmentSchema)
def create_shipment(shipment: schemas.ShipmentBase, db: Session = Depends(get_db)):
    return crud.create_shipment(db, shipment)


@app.get("/shipments/{shipment_id}", response_model=schemas.ShipmentSchema)
def get_shipment(shipment_id: int, db: Session = Depends(get_db)):
    ship = crud.get_shipment(db, shipment_id=shipment_id)
    if not ship:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shipment not found")
    return ship


@app.put("/shipments/{shipment_id}", response_model=schemas.ShipmentSchema)
def update_shipment(shipment_id: int, status: str, tracking_number: Optional[str] = None, db: Session = Depends(get_db)):
    updated = crud.update_shipment_status(db, shipment_id=shipment_id, status=status, tracking_number=tracking_number)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shipment not found")
    return updated






from app import admin as admin_router

app.include_router(admin_router.router, prefix="/admin", tags=["admin"])
