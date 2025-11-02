# schemas.py
from pydantic import BaseModel, Field, validator, EmailStr
from typing import Optional, List
from datetime import datetime
from enum import Enum
from uuid import UUID
from datetime import date, datetime
# Enums
class DealStageEnum(str, Enum):
    ongoing = "ongoing"
    accepted = "accepted"
    completed = "completed"
    cancelled = "cancelled"


class PlantedStatusEnum(str, Enum):
    planned = "planned"
    planted = "planted"
    harvested = "harvested"
    failed = "failed"


class ConversationRoleEnum(str, Enum):
    buyer = "buyer"
    seller = "seller"
    system = "system"


# Auth Schemas
class UserRegister(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    user_type: str = Field(..., pattern="^(farmer|buyer)$")  # "farmer" or "buyer"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user_type: str
    user_id: str


# Base Schemas
class FarmerBase(BaseModel):
    user_id: UUID
    full_name: str
    location: Optional[str] = None
    amount_of_land: Optional[float] = None
    date_of_birth: Optional[date] = None
    language: Optional[str] = None

class FarmerCreate(FarmerBase):
    pass

class FarmerResponse(FarmerBase):
    id: int
    created_at: Optional[datetime] = None

    class Config:
        orm_mode = True


class FarmerResponse(FarmerBase):
    id: int
    user_id: str
    created_at: datetime

    class Config:
        from_attributes = True

class BuyerBase(BaseModel):
    full_name: Optional[str] = None
    date_of_birth: Optional[datetime] = None

class FarmerUpdate(FarmerBase):
    """Schema for updating farmer profile"""
    pass
class BuyerUpdate(BuyerBase):
    """Schema for updating buyer profile"""
    pass


class BuyerResponse(BuyerBase):
    id: int
    user_id: str
    created_at: datetime

    class Config:
        from_attributes = True


# Land Schemas
class LandBase(BaseModel):
    location: Optional[str] = None
    area: Optional[float] = None
    type_of_soil: Optional[str] = None
    ph: Optional[int] = None


class LandCreate(LandBase):
    pass


class LandResponse(LandBase):
    id: int
    farmer_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class LandDetailResponse(LandResponse):
    planted_crops: List["PlantedCropResponse"] = []


# Planted Crop Schemas
class PlantedCropBase(BaseModel):
    crop: Optional[str] = None
    planted_at: Optional[datetime] = None
    status: Optional[PlantedStatusEnum] = None
    amount_of_land: Optional[float] = None


class PlantedCropCreate(PlantedCropBase):
    land_id: int


class PlantedCropResponse(PlantedCropBase):
    id: int
    land_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class PlantedCropDetailResponse(PlantedCropResponse):
    plant_lifecycle: List["PlantLifecycleResponse"] = []


# Plant Lifecycle Schemas
class PlantLifecycleBase(BaseModel):
    date: Optional[datetime] = None
    image: Optional[str] = None


class PlantLifecycleCreate(PlantLifecycleBase):
    planted_crop_id: int


class PlantLifecycleResponse(PlantLifecycleBase):
    id: int
    planted_crop_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Crop Listing Schemas
class CropListingBase(BaseModel):
    price: Optional[float] = None
    quantity: Optional[float] = None


class CropListingCreate(CropListingBase):
    planted_crop_id: int


class CropListingResponse(CropListingBase):
    id: int
    planted_crop_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Listing Deals Offers Schemas
class ListingDealsOffersBase(BaseModel):
    status: DealStageEnum = DealStageEnum.ongoing


class ListingDealsOffersCreate(ListingDealsOffersBase):
    listings_id: int


class ListingDealsOffersResponse(ListingDealsOffersBase):
    id: int
    buyer_id: int
    listings_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Listing Deals Schemas
class ListingDealsBase(BaseModel):
    amount: Optional[float] = None


class ListingDealsCreate(ListingDealsBase):
    listing_deals_offers: int


class ListingDealsResponse(ListingDealsBase):
    id: int
    listing_deals_offers: int
    created_at: datetime

    class Config:
        from_attributes = True


# Deals Conversation Schemas
class DealsConversationBase(BaseModel):
    text: Optional[str] = None
    role: Optional[ConversationRoleEnum] = None
    amount: Optional[float] = None


class DealsConversationCreate(DealsConversationBase):
    listing_deals_offers_id: int


class DealsConversationResponse(DealsConversationBase):
    id: int
    listing_deals_offers_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Update relationship forward references
LandDetailResponse.model_rebuild()
PlantedCropDetailResponse.model_rebuild()


# Additional request/response models
class UpdateCropStageRequest(BaseModel):
    new_stage: PlantedStatusEnum


class CropRecommendationRequest(BaseModel):
    land_id: int


class CropRecommendationResponse(BaseModel):
    name: str
    reason: str