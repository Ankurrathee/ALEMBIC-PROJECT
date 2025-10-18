"""CRUD operations for the e-commerce app.

"""

from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session

from . import models, schemas
from .auth import hash_password, pwd_context


# User CRUD

def get_user(db: Session, user_id: int) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.user_id == user_id).first()


def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.email == email).first()


def get_users(db: Session, skip: int = 0, limit: int = 100, name: Optional[str] = None) -> List[models.User]:
    query = db.query(models.User)
    if name:
        query = query.filter(models.User.name.ilike(f"%{name}%"))
    return query.offset(skip).limit(limit).all()


def create_user(db: Session, user_in: schemas.UserCreate) -> models.User:
    hashed_password = hash_password(user_in.password)
    db_user = models.User(
        name=user_in.name,
        email=user_in.email,
        password_hash=hashed_password,
        phone=getattr(user_in, "phone", None),
        address=getattr(user_in, "address", None),
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def update_user(db: Session, user_id: int, user_update: schemas.UserUpdate) -> Optional[models.User]:
    db_user = get_user(db, user_id)
    if not db_user:
        return None

    update_data: Dict[str, Any] = user_update.dict(exclude_unset=True)

    # Handle password explicitly
    if "password" in update_data:
        new_password = update_data.pop("password")
        if new_password:
            db_user.password_hash = hash_password(new_password)

    allowed = {"name", "email", "phone", "address", "role"}
    for key, value in update_data.items():
        if key in allowed:
            setattr(db_user, key, value)

    db.commit()
    db.refresh(db_user)
    return db_user


def delete_user(db: Session, user_id: int) -> Optional[models.User]:
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    db.delete(db_user)
    db.commit()
    return db_user


# Category CRUD

def create_category(db: Session, category: schemas.CategoryBase) -> models.Category:
    db_cat = models.Category(
        category_name=category.category_name,
        description=getattr(category, "description", None),
    )
    db.add(db_cat)
    db.commit()
    db.refresh(db_cat)
    return db_cat


def get_category(db: Session, category_id: int) -> Optional[models.Category]:
    return db.query(models.Category).filter(models.Category.category_id == category_id).first()


def get_categories(db: Session, skip: int = 0, limit: int = 100) -> List[models.Category]:
    return db.query(models.Category).offset(skip).limit(limit).all()


def update_category(db: Session, category_id: int, update_data: Dict[str, Any]) -> Optional[models.Category]:
    db_cat = get_category(db, category_id)
    if not db_cat:
        return None
    for key, value in update_data.items():
        if hasattr(db_cat, key):
            setattr(db_cat, key, value)
    db.commit()
    db.refresh(db_cat)
    return db_cat


def delete_category(db: Session, category_id: int) -> Optional[models.Category]:
    db_cat = get_category(db, category_id)
    if not db_cat:
        return None
    db.delete(db_cat)
    db.commit()
    return db_cat



# Product CRUD

def create_product(db: Session, product: schemas.ProductBase) -> models.Product:
    db_product = models.Product(
        name=product.name,
        description=getattr(product, "description", None),
        price=product.price,
        stock_qty=product.stock_qty,
        category_id=product.category_id,
        brand=getattr(product, "brand", None),
    )
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product


def get_product(db: Session, product_id: int) -> Optional[models.Product]:
    return db.query(models.Product).filter(models.Product.product_id == product_id).first()


def get_products(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    category_id: Optional[int] = None,
    search: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
) -> List[models.Product]:
    query = db.query(models.Product)
    if category_id:
        query = query.filter(models.Product.category_id == category_id)
    if search:
        query = query.filter(models.Product.name.ilike(f"%{search}%"))
    if min_price is not None:
        query = query.filter(models.Product.price >= min_price)
    if max_price is not None:
        query = query.filter(models.Product.price <= max_price)
    return query.offset(skip).limit(limit).all()


def update_product(db: Session, product_id: int, update_data: Dict[str, Any]) -> Optional[models.Product]:
    db_product = get_product(db, product_id)
    if not db_product:
        return None
    for key, value in update_data.items():
        if hasattr(db_product, key):
            setattr(db_product, key, value)
    db.commit()
    db.refresh(db_product)
    return db_product


def delete_product(db: Session, product_id: int) -> Optional[models.Product]:
    db_product = get_product(db, product_id)
    if not db_product:
        return None
    db.delete(db_product)
    db.commit()
    return db_product


# Cart & CartItem CRUD

def get_or_create_cart(db: Session, user_id: int) -> models.Cart:
    cart = db.query(models.Cart).filter(models.Cart.user_id == user_id).first()
    if cart:
        return cart
    cart = models.Cart(user_id=user_id)
    db.add(cart)
    db.commit()
    db.refresh(cart)
    return cart


def get_cart(db: Session, cart_id: int) -> Optional[models.Cart]:
    return db.query(models.Cart).filter(models.Cart.cart_id == cart_id).first()


def get_cart_by_user(db: Session, user_id: int) -> Optional[models.Cart]:
    return db.query(models.Cart).filter(models.Cart.user_id == user_id).first()


def add_item_to_cart(db: Session, user_id: int, item: schemas.CartItemCreate) -> models.CartItem:
    cart = get_or_create_cart(db, user_id)
    existing = (
        db.query(models.CartItem)
        .filter(models.CartItem.cart_id == cart.cart_id, models.CartItem.product_id == item.product_id)
        .first()
    )
    if existing:
        existing.quantity += item.quantity
        db.commit()
        db.refresh(existing)
        return existing

    cart_item = models.CartItem(cart_id=cart.cart_id, product_id=item.product_id, quantity=item.quantity)
    db.add(cart_item)
    db.commit()
    db.refresh(cart_item)
    return cart_item


def update_cart_item(db: Session, cart_item_id: int, quantity: int) -> Optional[models.CartItem]:
    cart_item = db.query(models.CartItem).filter(models.CartItem.cart_item_id == cart_item_id).first()
    if not cart_item:
        return None
    cart_item.quantity = quantity
    db.commit()
    db.refresh(cart_item)
    return cart_item


def remove_cart_item(db: Session, cart_item_id: int) -> Optional[models.CartItem]:
    cart_item = db.query(models.CartItem).filter(models.CartItem.cart_item_id == cart_item_id).first()
    if not cart_item:
        return None
    db.delete(cart_item)
    db.commit()
    return cart_item


def clear_cart(db: Session, cart_id: int) -> None:
    db.query(models.CartItem).filter(models.CartItem.cart_id == cart_id).delete()
    db.commit()


def list_cart_items(db: Session, cart_id: int) -> List[models.CartItem]:
    return db.query(models.CartItem).filter(models.CartItem.cart_id == cart_id).all()

# Order & OrderItem CRUD

def create_order_from_cart(db: Session, user_id: int, shipping_address: Optional[str] = None) -> models.Order:
    
    cart = get_cart_by_user(db, user_id)
    if not cart:
        raise ValueError("Cart not found")

    cart_items = list_cart_items(db, cart.cart_id)
    if not cart_items:
        raise ValueError("Cart is empty")

    try:
        # Use explicit transaction block
        with db.begin():
            total_amount = 0.0
            order = models.Order(user_id=user_id, shipping_address=shipping_address or None)
            db.add(order)
            db.flush()  # populates order.order_id

            for ci in cart_items:
                product = get_product(db, ci.product_id)
                if not product:
                    raise ValueError(f"Product id {ci.product_id} not found")
                if product.stock_qty < ci.quantity:
                    raise ValueError(f"Not enough stock for product {product.name} (id={product.product_id})")

                unit_price = float(product.price)
                subtotal = unit_price * ci.quantity
                total_amount += subtotal

                order_item = models.OrderItem(
                    order_id=order.order_id,
                    product_id=product.product_id,
                    quantity=ci.quantity,
                    unit_price=unit_price,
                    subtotal=subtotal,
                )
                db.add(order_item)

                # Deduct stock
                product.stock_qty = product.stock_qty - ci.quantity
                db.add(product)

            order.total_amount = total_amount
            order.status = "placed"
            db.add(order)

            # Remove cart items
            db.query(models.CartItem).filter(models.CartItem.cart_id == cart.cart_id).delete()

        # transaction commits here
    except Exception:
        db.rollback()
        raise

    db.refresh(order)
    return order


def get_order(db: Session, order_id: int) -> Optional[models.Order]:
    return db.query(models.Order).filter(models.Order.order_id == order_id).first()


def list_orders_for_user(db: Session, user_id: int, skip: int = 0, limit: int = 100) -> List[models.Order]:
    return db.query(models.Order).filter(models.Order.user_id == user_id).offset(skip).limit(limit).all()


def update_order_status(db: Session, order_id: int, new_status: str) -> Optional[models.Order]:
    order = get_order(db, order_id)
    if not order:
        return None
    order.status = new_status
    db.commit()
    db.refresh(order)
    return order


def delete_order(db: Session, order_id: int) -> Optional[models.Order]:
    order = get_order(db, order_id)
    if not order:
        return None
    db.delete(order)
    db.commit()
    return order

# Payment CRUD

def create_payment(db: Session, payment: schemas.PaymentBase) -> models.Payment:
    db_payment = models.Payment(
        order_id=payment.order_id,
        payment_method=getattr(payment, "payment_method", None),
        amount=payment.amount,
        status=getattr(payment, "status", None),
        transaction_id=getattr(payment, "transaction_id", None),
    )
    db.add(db_payment)
    db.commit()
    db.refresh(db_payment)
    return db_payment


def get_payment(db: Session, payment_id: int) -> Optional[models.Payment]:
    return db.query(models.Payment).filter(models.Payment.payment_id == payment_id).first()


def get_payment_by_order(db: Session, order_id: int) -> Optional[models.Payment]:
    return db.query(models.Payment).filter(models.Payment.order_id == order_id).first()


def update_payment_status(db: Session, payment_id: int, status: str) -> Optional[models.Payment]:
    payment = get_payment(db, payment_id)
    if not payment:
        return None
    payment.status = status
    db.commit()
    db.refresh(payment)
    return payment


def delete_payment(db: Session, payment_id: int) -> Optional[models.Payment]:
    payment = get_payment(db, payment_id)
    if not payment:
        return None
    db.delete(payment)
    db.commit()
    return payment

# Review CRUD
def create_review(db: Session, review: schemas.ReviewBase) -> models.Review:
    db_review = models.Review(
        user_id=review.user_id,
        product_id=review.product_id,
        rating=review.rating,
        comment=getattr(review, "comment", None),
    )
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    return db_review


def get_review(db: Session, review_id: int) -> Optional[models.Review]:
    return db.query(models.Review).filter(models.Review.review_id == review_id).first()


def list_reviews_for_product(db: Session, product_id: int, skip: int = 0, limit: int = 100) -> List[models.Review]:
    return db.query(models.Review).filter(models.Review.product_id == product_id).offset(skip).limit(limit).all()


def delete_review(db: Session, review_id: int) -> Optional[models.Review]:
    review = get_review(db, review_id)
    if not review:
        return None
    db.delete(review)
    db.commit()
    return review


# Shipment CRUD

def create_shipment(db: Session, shipment: schemas.ShipmentBase) -> models.Shipment:
    db_ship = models.Shipment(
        order_id=shipment.order_id,
        courier_name=getattr(shipment, "courier_name", None),
        tracking_number=getattr(shipment, "tracking_number", None),
        status=getattr(shipment, "status", None),
        estimated_delivery=getattr(shipment, "estimated_delivery", None),
        delivered_at=getattr(shipment, "delivered_at", None),
    )
    db.add(db_ship)
    db.commit()
    db.refresh(db_ship)
    return db_ship


def get_shipment(db: Session, shipment_id: int) -> Optional[models.Shipment]:
    return db.query(models.Shipment).filter(models.Shipment.shipment_id == shipment_id).first()


def update_shipment_status(db: Session, shipment_id: int, status: str, tracking_number: Optional[str] = None) -> Optional[models.Shipment]:
    ship = get_shipment(db, shipment_id)
    if not ship:
        return None
    ship.status = status
    if tracking_number:
        ship.tracking_number = tracking_number
    db.commit()
    db.refresh(ship)
    return ship


def delete_shipment(db: Session, shipment_id: int) -> Optional[models.Shipment]:
    ship = get_shipment(db, shipment_id)
    if not ship:
        return None
    db.delete(ship)
    db.commit()
    return ship
