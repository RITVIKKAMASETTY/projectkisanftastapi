# routers/land_routers.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from dependencies import get_db, get_current_farmer
from models import Land, Farmers, PlantedCrop
from schemas import LandCreate, LandResponse, LandDetailResponse

router = APIRouter(prefix="/lands", tags=["Lands"])


@router.post("", response_model=LandResponse, status_code=status.HTTP_201_CREATED)
def add_land(
    land_data: LandCreate,
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Add a new land for the authenticated farmer.
    """
    new_land = Land(
        farmer_id=farmer.id,
        location=land_data.location,
        area=land_data.area,
        type_of_soil=land_data.type_of_soil,
        ph=land_data.ph
    )
    
    db.add(new_land)
    db.commit()
    db.refresh(new_land)
    
    return new_land


@router.get("", response_model=List[LandResponse])
def fetch_lands(
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Fetch all lands for the authenticated farmer.
    """
    lands = db.query(Land).filter(
        Land.farmer_id == farmer.id
    ).order_by(Land.created_at.desc()).all()
    
    return lands


@router.get("/{land_id}", response_model=LandDetailResponse)
def fetch_land_details(
    land_id: int,
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Fetch detailed information about a specific land.
    """
    land = db.query(Land).filter(
        Land.id == land_id,
        Land.farmer_id == farmer.id
    ).first()
    
    if not land:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Land not found or access denied"
        )
    
    return land


@router.delete("/{land_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_land(
    land_id: int,
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Delete a land (soft delete recommended in production).
    """
    land = db.query(Land).filter(
        Land.id == land_id,
        Land.farmer_id == farmer.id
    ).first()
    
    if not land:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Land not found or access denied"
        )
    
    # Check if there are any planted crops
    has_crops = db.query(PlantedCrop).filter(
        PlantedCrop.land_id == land_id
    ).first()
    
    if has_crops:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete land with existing planted crops"
        )
    
    db.delete(land)
    db.commit()
    
    return None