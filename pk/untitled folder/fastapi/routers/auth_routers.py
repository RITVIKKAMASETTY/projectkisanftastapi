# routers/auth_routers.py
from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.orm import Session
from dependencies import get_db, create_access_token, get_current_farmer, get_current_buyer, get_current_user
from models import Farmers, Buyers, Users
from schemas import (
    UserRegister, UserLogin, TokenResponse,
    FarmerUpdate, FarmerResponse,
    BuyerUpdate, BuyerResponse
)
from passlib.context import CryptContext
from datetime import timedelta
from typing import Dict

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):
    """
    Register a new user (farmer or buyer).
    
    Only collects:
    - email
    - username
    - password
    - user_type (farmer or buyer)
    
    Profile details can be updated later via PUT /auth/farmer/profile or PUT /auth/buyer/profile
    """
    # Validate user_type
    if user_data.user_type not in ["farmer", "buyer"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_type must be either 'farmer' or 'buyer'"
        )
    
    # Check if email already exists
    existing_email = db.query(Users).filter(Users.email == user_data.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check if username already exists
    existing_username = db.query(Users).filter(Users.username == user_data.username).first()
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    # Hash password
    hashed_password = hash_password(user_data.password)
    
    # Create user
    new_user = Users(
        email=user_data.email,
        username=user_data.username,
        password_hash=hashed_password,
        user_type=user_data.user_type
    )
    
    db.add(new_user)
    db.flush()  # Get the user_id before creating farmer/buyer
    
    # Create farmer or buyer profile
    if user_data.user_type == "farmer":
        new_farmer = Farmers(user_id=new_user.id)
        db.add(new_farmer)
    else:  # buyer
        new_buyer = Buyers(user_id=new_user.id)
        db.add(new_buyer)
    
    db.commit()
    db.refresh(new_user)
    
    # Create access token
    access_token = create_access_token(
        data={"sub": str(new_user.id), "user_type": user_data.user_type},
        expires_delta=timedelta(days=7)
    )
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user_type=user_data.user_type,
        user_id=str(new_user.id)
    )


@router.post("/login", response_model=TokenResponse)
def login(
    login_data: UserLogin,
    db: Session = Depends(get_db)
):
    """
    Login with email and password.
    
    Returns JWT token that should be used in subsequent requests.
    Add to Authorization header as: Bearer <token>
    """
    # Get user from database
    user = db.query(Users).filter(Users.email == login_data.email).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive"
        )
    
    # Verify password
    if not verify_password(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Create access token
    access_token = create_access_token(
        data={"sub": str(user.id), "user_type": user.user_type},
        expires_delta=timedelta(days=7)
    )
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user_type=user.user_type,
        user_id=str(user.id)
    )


@router.get("/me")
def get_current_user_info(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get basic info about currently authenticated user.
    Requires valid JWT token in Authorization header.
    """
    user = db.query(Users).filter(Users.id == current_user["user_id"]).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {
        "user_id": str(user.id),
        "email": user.email,
        "username": user.username,
        "user_type": user.user_type,
        "is_active": user.is_active,
        "created_at": user.created_at
    }


@router.get("/farmer/profile", response_model=FarmerResponse)
def get_farmer_profile(
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Get current farmer profile.
    Requires valid JWT token with farmer user_type.
    """
    return farmer


@router.put("/farmer/profile", response_model=FarmerResponse)
def update_farmer_profile(
    profile_data: FarmerUpdate,
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Update farmer profile with additional information.
    
    This is called after registration to add:
    - full_name
    - location
    - amount_of_land
    - date_of_birth
    - language
    
    Only updates fields that are provided (partial update).
    """
    # Update only provided fields
    update_data = profile_data.dict(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(farmer, field, value)
    
    db.commit()
    db.refresh(farmer)
    
    return farmer


@router.get("/buyer/profile", response_model=BuyerResponse)
def get_buyer_profile(
    buyer: Buyers = Depends(get_current_buyer)
):
    """
    Get current buyer profile.
    Requires valid JWT token with buyer user_type.
    """
    return buyer


@router.put("/buyer/profile", response_model=BuyerResponse)
def update_buyer_profile(
    profile_data: BuyerUpdate,
    db: Session = Depends(get_db),
    buyer: Buyers = Depends(get_current_buyer)
):
    """
    Update buyer profile with additional information.
    
    This is called after registration to add:
    - full_name
    - date_of_birth
    
    Only updates fields that are provided (partial update).
    """
    # Update only provided fields
    update_data = profile_data.dict(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(buyer, field, value)
    
    db.commit()
    db.refresh(buyer)
    
    return buyer


@router.post("/change-password")
def change_password(
    passwords: Dict[str, str] = Body(..., example={"old_password": "oldpass123", "new_password": "newpass123"}),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Change user password.
    Requires valid JWT token and correct old password.
    
    Body:
    {
        "old_password": "current_password",
        "new_password": "new_password"
    }
    """
    old_password = passwords.get("old_password")
    new_password = passwords.get("new_password")
    
    if not old_password or not new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both old_password and new_password are required"
        )
    
    if len(new_password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at least 6 characters long"
        )
    
    user = db.query(Users).filter(Users.id == current_user["user_id"]).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Verify old password
    if not verify_password(old_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid old password"
        )
    
    # Update password
    user.password_hash = hash_password(new_password)
    db.commit()
    
    return {"message": "Password changed successfully"}


@router.post("/logout")
def logout(current_user: dict = Depends(get_current_user)):
    """
    Logout endpoint (for consistency).
    
    Note: Since we're using JWT tokens, actual logout is handled client-side
    by deleting the token. This endpoint is just for documentation purposes.
    
    To logout:
    1. Delete the token from client storage
    2. Remove Authorization header from future requests
    """
    return {
        "message": "Logout successful. Please delete the token from client storage.",
        "user_id": str(current_user["user_id"])
    }