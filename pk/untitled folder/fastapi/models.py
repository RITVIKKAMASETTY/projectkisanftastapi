# models.py
from enum import Enum
import uuid
from sqlalchemy import (
    BigInteger,
    Column,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.types import Enum as SQLEnum

Base = declarative_base()


# -------------------------
# Python Enums for user-defined PG enums
# -------------------------
class DealStage(Enum):
    ongoing = "ongoing"
    accepted = "accepted"
    completed = "completed"
    cancelled = "cancelled"


class PlantedStatus(Enum):
    planned = "planned"
    planted = "planted"
    harvested = "harvested"
    failed = "failed"


class ConversationRole(Enum):
    buyer = "buyer"
    seller = "seller"
    system = "system"


# -------------------------
# Models
# -------------------------
class Users(Base):
    """
    User authentication table.
    This is separate from farmers and buyers tables.
    Stores email, username, password hash for authentication.
    """
    __tablename__ = "users"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    email = Column(String, unique=True, nullable=False, index=True)
    username = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    user_type = Column(String, nullable=False)  # 'farmer' or 'buyer'
    is_active = Column(Boolean, default=True)

    def __repr__(self):
        return f"<Users(id={self.id}, email={self.email}, user_type={self.user_type})>"


class Buyers(Base):
    """
    Buyer profile table.
    Linked to Users table via user_id.
    Contains buyer-specific information.
    """
    __tablename__ = "buyers"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, unique=True)
    full_name = Column(String, nullable=True)
    date_of_birth = Column(DateTime, nullable=True)

    # Relationships
    listing_deals_offers = relationship("ListingDealsOffers", back_populates="buyer")

    def __repr__(self):
        return f"<Buyers(id={self.id}, full_name={self.full_name})>"


class Farmers(Base):
    """
    Farmer profile table.
    Linked to Users table via user_id.
    Contains farmer-specific information like location and total land.
    """
    __tablename__ = "farmers"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    location = Column(String, nullable=True)
    amount_of_land = Column(Float, nullable=True)
    full_name = Column(String, nullable=True)
    date_of_birth = Column(DateTime, nullable=True)
    language = Column(Text, nullable=True)

    # Relationships
    lands = relationship("Land", back_populates="farmer", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Farmers(id={self.id}, full_name={self.full_name})>"


class Land(Base):
    """
    Individual land parcel table.
    Each farmer can have multiple land parcels.
    Contains information about area, location, soil type, etc.
    """
    __tablename__ = "land"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    farmer_id = Column(BigInteger, ForeignKey("farmers.id", ondelete="CASCADE"), nullable=True)
    area = Column(Float, nullable=True)
    location = Column(String, nullable=True)
    type_of_soil = Column(String, nullable=True)
    ph = Column(SmallInteger, nullable=True)

    # Relationships
    farmer = relationship("Farmers", back_populates="lands")
    planted_crops = relationship("PlantedCrop", back_populates="land", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Land(id={self.id}, farmer_id={self.farmer_id}, location={self.location})>"


class PlantedCrop(Base):
    """
    Planted crop/planting table.
    Tracks individual crops planted on a land parcel.
    Includes planting date, crop type, status, and area used.
    """
    __tablename__ = "planted_crop"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    land_id = Column(BigInteger, ForeignKey("land.id", ondelete="CASCADE"), nullable=True)
    crop = Column(String, nullable=True)
    planted_at = Column(DateTime, nullable=True)
    status = Column(SQLEnum(PlantedStatus, name="planted_status"), nullable=True)
    amount_of_land = Column(Float, nullable=True)

    # Relationships
    land = relationship("Land", back_populates="planted_crops")
    plant_lifecycle = relationship("PlantLifecycle", back_populates="planted_crop", cascade="all, delete-orphan")
    crop_listings = relationship("CropListings", back_populates="planted_crop", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<PlantedCrop(id={self.id}, crop={self.crop}, status={self.status})>"


class PlantLifecycle(Base):
    """
    Plant lifecycle tracking table.
    Stores images and dates for tracking crop growth over time.
    """
    __tablename__ = "plant_lifecycle"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    planted_crop_id = Column(BigInteger, ForeignKey("planted_crop.id", ondelete="CASCADE"), nullable=True)
    date = Column(DateTime, nullable=True)
    image = Column(String, nullable=True)

    # Relationships
    planted_crop = relationship("PlantedCrop", back_populates="plant_lifecycle")

    def __repr__(self):
        return f"<PlantLifecycle(id={self.id}, planted_crop_id={self.planted_crop_id})>"


class CropListings(Base):
    """
    Marketplace crop listings table.
    Lists harvested crops available for sale.
    """
    __tablename__ = "crop_listings"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    planted_crop_id = Column(BigInteger, ForeignKey("planted_crop.id", ondelete="CASCADE"), nullable=True)
    price = Column(Float, nullable=True)
    quantity = Column(Float, nullable=True)

    # Relationships
    planted_crop = relationship("PlantedCrop", back_populates="crop_listings")
    listing_deals_offers = relationship("ListingDealsOffers", back_populates="listing", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<CropListings(id={self.id}, price={self.price}, quantity={self.quantity})>"


class ListingDealsOffers(Base):
    """
    Offers/deals table for marketplace listings.
    Tracks buyer offers on crop listings with status.
    """
    __tablename__ = "listing_deals_offers"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    buyer_id = Column(BigInteger, ForeignKey("buyers.id", ondelete="CASCADE"), nullable=True)
    listings_id = Column(BigInteger, ForeignKey("crop_listings.id", ondelete="CASCADE"), nullable=True)
    status = Column(SQLEnum(DealStage, name="deal_stages"), nullable=False, server_default="ongoing")

    # Relationships
    buyer = relationship("Buyers", back_populates="listing_deals_offers")
    listing = relationship("CropListings", back_populates="listing_deals_offers")
    listing_deals = relationship("ListingDeals", back_populates="offers_parent", cascade="all, delete-orphan")
    conversation = relationship("DealsConversation", back_populates="offers_parent", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<ListingDealsOffers(id={self.id}, status={self.status})>"


class ListingDeals(Base):
    """
    Individual deal amounts within an offer.
    Tracks negotiated amounts for deals.
    """
    __tablename__ = "listing_deals"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    listing_deals_offers = Column(BigInteger, ForeignKey("listing_deals_offers.id", ondelete="CASCADE"), nullable=True)
    amount = Column(Float, nullable=True)

    # Relationships
    offers_parent = relationship("ListingDealsOffers", back_populates="listing_deals")

    def __repr__(self):
        return f"<ListingDeals(id={self.id}, amount={self.amount})>"


class DealsConversation(Base):
    """
    Conversation/messaging table for deals.
    Stores messages between buyers and sellers during negotiations.
    """
    __tablename__ = "deals_conversation"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    listing_deals_offers_id = Column(BigInteger, ForeignKey("listing_deals_offers.id", ondelete="CASCADE"), nullable=True)
    text = Column(Text, nullable=True)
    role = Column(SQLEnum(ConversationRole, name="conversation_role"), nullable=True)
    amount = Column(Float, nullable=True)

    # Relationships
    offers_parent = relationship("ListingDealsOffers", back_populates="conversation")

    def __repr__(self):
        return f"<DealsConversation(id={self.id}, role={self.role})>"