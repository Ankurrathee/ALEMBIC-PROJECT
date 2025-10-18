from fastapi import APIRouter, Depends, HTTPException, status
from .auth import get_current_user
from .models import User

def admin_required(current_user: User = Depends(get_current_user)):
    if not current_user or current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    return current_user

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(admin_required)]  # protects all admin routes
)



from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from . import crud, models, schemas
from .database import get_db
from .auth import get_current_user

router = APIRouter()


def admin_required(current_user: models.User = Depends(get_current_user)) -> models.User:
    """
    Dependency to ensure the current user is an admin.
    Raises 403 if not.
    """
    if not current_user or (getattr(current_user, "role", None) != "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin privileges required")
    return current_user



# Users (admin actions)


@router.get("/users", response_model=List[schemas.UserSchema], dependencies=[Depends(admin_required)])
def admin_list_users(skip: int = 0, limit: int = 200, name: Optional[str] = None, db: Session = Depends(get_db)):
    """List all users (admin only). Optional name filter."""
    return crud.get_users(db, skip=skip, limit=limit, name=name)


@router.get("/users/{user_id}", response_model=schemas.UserSchema, dependencies=[Depends(admin_required)])
def admin_get_user(user_id: int, db: Session = Depends(get_db)):
    u = crud.get_user(db, user_id=user_id)
    if not u:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return u


@router.put("/users/{user_id}/role", response_model=schemas.UserSchema, dependencies=[Depends(admin_required)])
def admin_update_user_role(user_id: int, role: str, db: Session = Depends(get_db)):
    """
    Promote/demote user by setting role (e.g., 'admin'|'customer'|'staff').
    Uses crud.update_user by passing only allowed field.
    """
    user = crud.get_user(db, user_id=user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    updated = crud.update_user(db, user_id=user_id, user_update=schemas.UserUpdate(**{"name": user.name, "email": user.email, "password": None, "phone": user.phone, "address": user.address,}))  # keep shape
    # Directly set role (we bypassed update_user allowed set), safer to set explicitly:
    user.role = role
    db.commit()
    db.refresh(user)
    return user


@router.delete("/users/{user_id}", response_model=schemas.UserSchema, dependencies=[Depends(admin_required)])
def admin_delete_user(user_id: int, db: Session = Depends(get_db)):
    """Permanently delete a user (admin only)."""
    deleted = crud.delete_user(db, user_id=user_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return deleted



# Products & Categories (admin actions)


@router.post("/products", response_model=schemas.ProductSchema, status_code=status.HTTP_201_CREATED, dependencies=[Depends(admin_required)])
def admin_create_product(product: schemas.ProductBase, db: Session = Depends(get_db)):
    return crud.create_product(db=db, product=product)


@router.put("/products/{product_id}", response_model=schemas.ProductSchema, dependencies=[Depends(admin_required)])
def admin_update_product(product_id: int, product: schemas.ProductBase, db: Session = Depends(get_db)):
    updated = crud.update_product(db, product_id=product_id, update_data=product.dict())
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return updated


@router.delete("/products/{product_id}", response_model=schemas.ProductSchema, dependencies=[Depends(admin_required)])
def admin_delete_product(product_id: int, db: Session = Depends(get_db)):
    deleted = crud.delete_product(db, product_id=product_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return deleted


@router.post("/categories", response_model=schemas.CategorySchema, status_code=status.HTTP_201_CREATED, dependencies=[Depends(admin_required)])
def admin_create_category(category: schemas.CategoryBase, db: Session = Depends(get_db)):
    return crud.create_category(db=db, category=category)


@router.put("/categories/{category_id}", response_model=schemas.CategorySchema, dependencies=[Depends(admin_required)])
def admin_update_category(category_id: int, category: schemas.CategoryBase, db: Session = Depends(get_db)):
    updated = crud.update_category(db, category_id, category.dict())
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    return updated


@router.delete("/categories/{category_id}", response_model=schemas.CategorySchema, dependencies=[Depends(admin_required)])
def admin_delete_category(category_id: int, db: Session = Depends(get_db)):
    deleted = crud.delete_category(db, category_id=category_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    return deleted



# Orders (admin actions)


@router.get("/orders", response_model=List[schemas.OrderSchema], dependencies=[Depends(admin_required)])
def admin_list_orders(skip: int = 0, limit: int = 200, status: Optional[str] = None, db: Session = Depends(get_db)):
    """
    List all orders. Optional filter by status.
    """
    query = db.query(models.Order)
    if status:
        query = query.filter(models.Order.status == status)
    return query.offset(skip).limit(limit).all()


@router.get("/orders/{order_id}", response_model=schemas.OrderSchema, dependencies=[Depends(admin_required)])
def admin_get_order(order_id: int, db: Session = Depends(get_db)):
    order = crud.get_order(db, order_id=order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


@router.put("/orders/{order_id}/status", response_model=schemas.OrderSchema, dependencies=[Depends(admin_required)])
def admin_update_order_status(order_id: int, new_status: str, db: Session = Depends(get_db)):
    updated = crud.update_order_status(db, order_id=order_id, new_status=new_status)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return updated


@router.delete("/orders/{order_id}", response_model=schemas.OrderSchema, dependencies=[Depends(admin_required)])
def admin_delete_order(order_id: int, db: Session = Depends(get_db)):
    deleted = crud.delete_order(db, order_id=order_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return deleted



# Payments & Refunds


@router.get("/payments", response_model=List[schemas.PaymentSchema], dependencies=[Depends(admin_required)])
def admin_list_payments(skip: int = 0, limit: int = 200, db: Session = Depends(get_db)):
    return db.query(models.Payment).offset(skip).limit(limit).all()


@router.get("/payments/{payment_id}", response_model=schemas.PaymentSchema, dependencies=[Depends(admin_required)])
def admin_get_payment(payment_id: int, db: Session = Depends(get_db)):
    p = crud.get_payment(db, payment_id=payment_id)
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")
    return p


@router.put("/payments/{payment_id}/status", response_model=schemas.PaymentSchema, dependencies=[Depends(admin_required)])
def admin_update_payment_status(payment_id: int, status: str, db: Session = Depends(get_db)):
    updated = crud.update_payment_status(db, payment_id=payment_id, status=status)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")
    return updated



# Shipments


@router.post("/shipments", response_model=schemas.ShipmentSchema, status_code=status.HTTP_201_CREATED, dependencies=[Depends(admin_required)])
def admin_create_shipment(shipment: schemas.ShipmentBase, db: Session = Depends(get_db)):
    return crud.create_shipment(db, shipment)


@router.put("/shipments/{shipment_id}", response_model=schemas.ShipmentSchema, dependencies=[Depends(admin_required)])
def admin_update_shipment(shipment_id: int, status: str, tracking_number: Optional[str] = None, db: Session = Depends(get_db)):
    updated = crud.update_shipment_status(db, shipment_id=shipment_id, status=status, tracking_number=tracking_number)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shipment not found")
    return updated



# Inventory / Stock adjustments


@router.post("/products/{product_id}/adjust-stock", response_model=schemas.ProductSchema, dependencies=[Depends(admin_required)])
def admin_adjust_stock(product_id: int, delta: int, db: Session = Depends(get_db)):
    """
    Adjust stock by delta (positive or negative). Returns updated product.
    """
    product = crud.get_product(db, product_id=product_id)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    # prevent negative stock
    new_qty = (product.stock_qty or 0) + delta
    if new_qty < 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Resulting stock would be negative")
    product.stock_qty = new_qty
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.get("/products/low-stock", response_model=List[schemas.ProductSchema], dependencies=[Depends(admin_required)])
def admin_low_stock(threshold: int = 5, db: Session = Depends(get_db)):
    return db.query(models.Product).filter(models.Product.stock_qty <= threshold).all()



# Lightweight analytics / metrics

@router.get("/metrics", dependencies=[Depends(admin_required)])
def admin_metrics(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Return a small dashboard: user count, order count, total revenue, pending shipments, low stock count.
    """
    total_users = db.query(func.count(models.User.user_id)).scalar() or 0
    total_orders = db.query(func.count(models.Order.order_id)).scalar() or 0
    total_revenue = db.query(func.coalesce(func.sum(models.Order.total_amount), 0.0)).scalar() or 0.0
    pending_shipments = db.query(func.count(models.Shipment.shipment_id)).filter(models.Shipment.status == "pending").scalar() or 0
    low_stock_count = db.query(func.count(models.Product.product_id)).filter(models.Product.stock_qty <= 5).scalar() or 0

    return {
        "total_users": total_users,
        "total_orders": total_orders,
        "total_revenue": float(total_revenue),
        "pending_shipments": pending_shipments,
        "low_stock_count": low_stock_count,
    }
