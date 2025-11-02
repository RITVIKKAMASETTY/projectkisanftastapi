# routers/crop_routers.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from dependencies import get_db, get_current_farmer
from models import PlantedCrop, Land, Farmers, PlantLifecycle
from schemas import (
    PlantedCropCreate, PlantedCropResponse, PlantedCropDetailResponse,
    UpdateCropStageRequest, PlantLifecycleCreate, PlantLifecycleResponse
)

router = APIRouter(prefix="/crops", tags=["Crops"])


@router.post("", response_model=PlantedCropResponse, status_code=status.HTTP_201_CREATED)
def add_planted_crop(
    crop_data: PlantedCropCreate,
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Add a new planted crop (planting).
    """
    # Verify land belongs to farmer
    land = db.query(Land).filter(
        Land.id == crop_data.land_id,
        Land.farmer_id == farmer.id
    ).first()
    
    if not land:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Land not found or access denied"
        )
    
    # Create new planted crop
    new_crop = PlantedCrop(
        land_id=crop_data.land_id,
        crop=crop_data.crop,
        planted_at=crop_data.planted_at,
        status=crop_data.status,
        amount_of_land=crop_data.amount_of_land
    )
    
    db.add(new_crop)
    db.commit()
    db.refresh(new_crop)
    
    return new_crop


@router.get("", response_model=List[PlantedCropResponse])
def fetch_planted_crops(
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer),
    exclude_harvested: bool = True
):
    """
    Fetch all planted crops for the authenticated farmer.
    By default excludes harvested crops.
    """
    query = db.query(PlantedCrop).join(Land).filter(
        Land.farmer_id == farmer.id
    )
    
    if exclude_harvested:
        query = query.filter(PlantedCrop.status != "harvested")
    
    crops = query.order_by(PlantedCrop.planted_at.desc()).all()
    
    return crops


@router.get("/harvested", response_model=List[PlantedCropResponse])
def fetch_harvested_crops(
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Fetch all harvested crops for the authenticated farmer.
    """
    crops = db.query(PlantedCrop).join(Land).filter(
        Land.farmer_id == farmer.id,
        PlantedCrop.status == "harvested"
    ).order_by(PlantedCrop.created_at.desc()).all()
    
    return crops


@router.get("/{crop_id}", response_model=PlantedCropDetailResponse)
def fetch_crop_details(
    crop_id: int,
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Fetch detailed information about a specific planted crop.
    """
    crop = db.query(PlantedCrop).join(Land).filter(
        PlantedCrop.id == crop_id,
        Land.farmer_id == farmer.id
    ).first()
    
    if not crop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Planted crop not found or access denied"
        )
    
    return crop


@router.patch("/{crop_id}/stage", response_model=PlantedCropResponse)
def update_crop_stage(
    crop_id: int,
    stage_data: UpdateCropStageRequest,
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Update the status/stage of a planted crop.
    """
    # Verify crop belongs to farmer's land
    crop = db.query(PlantedCrop).join(Land).filter(
        PlantedCrop.id == crop_id,
        Land.farmer_id == farmer.id
    ).first()
    
    if not crop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Planted crop not found or access denied"
        )
    
    # Update stage
    crop.status = stage_data.new_stage
    db.commit()
    db.refresh(crop)
    
    return crop


@router.post("/{crop_id}/lifecycle", response_model=PlantLifecycleResponse, status_code=status.HTTP_201_CREATED)
def add_lifecycle_entry(
    crop_id: int,
    lifecycle_data: PlantLifecycleCreate,
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Add a lifecycle entry (with image) for a planted crop.
    """
    # Verify crop belongs to farmer
    crop = db.query(PlantedCrop).join(Land).filter(
        PlantedCrop.id == crop_id,
        Land.farmer_id == farmer.id
    ).first()
    
    if not crop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Planted crop not found or access denied"
        )
    
    # Create lifecycle entry
    new_entry = PlantLifecycle(
        planted_crop_id=crop_id,
        date=lifecycle_data.date,
        image=lifecycle_data.image
    )
    
    db.add(new_entry)
    db.commit()
    db.refresh(new_entry)
    
    return new_entry


@router.get("/{crop_id}/lifecycle", response_model=List[PlantLifecycleResponse])
def fetch_lifecycle_entries(
    crop_id: int,
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Fetch all lifecycle entries for a planted crop.
    """
    # Verify crop belongs to farmer
    crop = db.query(PlantedCrop).join(Land).filter(
        PlantedCrop.id == crop_id,
        Land.farmer_id == farmer.id
    ).first()
    
    if not crop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Planted crop not found or access denied"
        )
    
    entries = db.query(PlantLifecycle).filter(
        PlantLifecycle.planted_crop_id == crop_id
    ).order_by(PlantLifecycle.date.desc()).all()
    
    return entries