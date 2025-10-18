from fastapi.security import OAuth2PasswordRequestForm
from app.auth import verify_password, create_access_token
import app
from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
import models
from .database import get_db


@app.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Create token
    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}




@app.get("/users/me")
def read_users_me(email: str = Depends(verify_access_token)):
    return {"logged_in_as": email}
