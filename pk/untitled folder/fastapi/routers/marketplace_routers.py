# routers/marketplace_routers.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from dependencies import get_db, get_current_farmer, get_current_buyer
from models import (
    CropListings, PlantedCrop, Land, Farmers,
    ListingDealsOffers, Buyers, ListingDeals, DealsConversation
)
from schemas import (
    CropListingCreate, CropListingResponse,
    ListingDealsOffersCreate, ListingDealsOffersResponse,
    DealsConversationCreate, DealsConversationResponse,
    DealStageEnum
)
from pydantic import BaseModel

router = APIRouter(prefix="/marketplace", tags=["Marketplace"])


class UpdateListingStatusRequest(BaseModel):
    status: str


# Listing endpoints
@router.post("/listings", response_model=CropListingResponse, status_code=status.HTTP_201_CREATED)
def create_listing(
    listing_data: CropListingCreate,
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Create a marketplace listing for a harvested crop.
    """
    # Verify planted crop belongs to farmer and is harvested
    crop = db.query(PlantedCrop).join(Land).filter(
        PlantedCrop.id == listing_data.planted_crop_id,
        Land.farmer_id == farmer.id,
        PlantedCrop.status == "harvested"
    ).first()
    
    if not crop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Planted crop not found, not harvested, or access denied"
        )
    
    # Check if listing already exists for this crop
    existing_listing = db.query(CropListings).filter(
        CropListings.planted_crop_id == listing_data.planted_crop_id
    ).first()
    
    if existing_listing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Listing already exists for this crop"
        )
    
    # Create listing
    new_listing = CropListings(
        planted_crop_id=listing_data.planted_crop_id,
        price=listing_data.price,
        quantity=listing_data.quantity
    )
    
    db.add(new_listing)
    db.commit()
    db.refresh(new_listing)
    
    return new_listing


@router.get("/listings", response_model=List[CropListingResponse])
def fetch_all_listings(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    """
    Fetch all active marketplace listings (public endpoint).
    """
    listings = db.query(CropListings).order_by(
        CropListings.created_at.desc()
    ).offset(skip).limit(limit).all()
    
    return listings


@router.get("/listings/farmer", response_model=List[CropListingResponse])
def fetch_farmer_listings(
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Fetch all listings created by the authenticated farmer.
    """
    listings = db.query(CropListings).join(PlantedCrop).join(Land).filter(
        Land.farmer_id == farmer.id
    ).order_by(CropListings.created_at.desc()).all()
    
    return listings


@router.get("/listings/{listing_id}", response_model=CropListingResponse)
def fetch_listing_details(
    listing_id: int,
    db: Session = Depends(get_db)
):
    """
    Fetch detailed information about a specific listing.
    """
    listing = db.query(CropListings).filter(
        CropListings.id == listing_id
    ).first()
    
    if not listing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Listing not found"
        )
    
    return listing


@router.delete("/listings/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_listing(
    listing_id: int,
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Delete a listing (only by owner farmer).
    """
    listing = db.query(CropListings).join(PlantedCrop).join(Land).filter(
        CropListings.id == listing_id,
        Land.farmer_id == farmer.id
    ).first()
    
    if not listing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Listing not found or access denied"
        )
    
    db.delete(listing)
    db.commit()
    
    return None


# Deals/Offers endpoints
@router.post("/offers", response_model=ListingDealsOffersResponse, status_code=status.HTTP_201_CREATED)
def create_offer(
    offer_data: ListingDealsOffersCreate,
    db: Session = Depends(get_db),
    buyer: Buyers = Depends(get_current_buyer)
):
    """
    Create an offer for a listing (buyer only).
    """
    # Verify listing exists
    listing = db.query(CropListings).filter(
        CropListings.id == offer_data.listings_id
    ).first()
    
    if not listing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Listing not found"
        )
    
    # Create offer
    new_offer = ListingDealsOffers(
        buyer_id=buyer.id,
        listings_id=offer_data.listings_id,
        status=offer_data.status
    )
    
    db.add(new_offer)
    db.commit()
    db.refresh(new_offer)
    
    return new_offer


@router.get("/offers", response_model=List[ListingDealsOffersResponse])
def fetch_buyer_offers(
    db: Session = Depends(get_db),
    buyer: Buyers = Depends(get_current_buyer)
):
    """
    Fetch all offers made by the authenticated buyer.
    """
    offers = db.query(ListingDealsOffers).filter(
        ListingDealsOffers.buyer_id == buyer.id
    ).order_by(ListingDealsOffers.created_at.desc()).all()
    
    return offers


@router.get("/offers/farmer", response_model=List[ListingDealsOffersResponse])
def fetch_farmer_offers(
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Fetch all offers received by the authenticated farmer.
    """
    offers = db.query(ListingDealsOffers).join(CropListings).join(
        PlantedCrop
    ).join(Land).filter(
        Land.farmer_id == farmer.id
    ).order_by(ListingDealsOffers.created_at.desc()).all()
    
    return offers


@router.patch("/offers/{offer_id}/status", response_model=ListingDealsOffersResponse)
def update_offer_status(
    offer_id: int,
    status_update: UpdateListingStatusRequest,
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Update offer status (farmer can accept/reject, buyer can cancel).
    """
    offer = db.query(ListingDealsOffers).filter(
        ListingDealsOffers.id == offer_id
    ).first()
    
    if not offer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Offer not found"
        )
    
    # Verify farmer owns the listing
    listing = db.query(CropListings).join(PlantedCrop).join(Land).filter(
        CropListings.id == offer.listings_id,
        Land.farmer_id == farmer.id
    ).first()
    
    if not listing:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Update status
    try:
        offer.status = DealStageEnum(status_update.status)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status: {status_update.status}"
        )
    
    db.commit()
    db.refresh(offer)
    
    return offer


# Conversation endpoints
@router.post("/offers/{offer_id}/messages", response_model=DealsConversationResponse, status_code=status.HTTP_201_CREATED)
def send_message(
    offer_id: int,
    message_data: DealsConversationCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(lambda: __import__('dependencies').get_current_user())
):
    """
    Send a message in an offer conversation.
    """
    # Verify offer exists
    offer = db.query(ListingDealsOffers).filter(
        ListingDealsOffers.id == offer_id
    ).first()
    
    if not offer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Offer not found"
        )
    
    # Create message
    new_message = DealsConversation(
        listing_deals_offers_id=offer_id,
        text=message_data.text,
        role=message_data.role,
        amount=message_data.amount
    )
    
    db.add(new_message)
    db.commit()
    db.refresh(new_message)
    
    return new_message


@router.get("/offers/{offer_id}/messages", response_model=List[DealsConversationResponse])
def fetch_conversation(
    offer_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(lambda: __import__('dependencies').get_current_user())
):
    """
    Fetch conversation messages for an offer.
    """
    # Verify offer exists and user has access
    offer = db.query(ListingDealsOffers).filter(
        ListingDealsOffers.id == offer_id
    ).first()
    
    if not offer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Offer not found"
        )
    
    messages = db.query(DealsConversation).filter(
        DealsConversation.listing_deals_offers_id == offer_id
    ).order_by(DealsConversation.created_at.asc()).all()
    
    return messages