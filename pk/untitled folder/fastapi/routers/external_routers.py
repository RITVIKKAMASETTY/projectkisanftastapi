# routers/external_routers.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from dependencies import get_db, get_current_farmer
from models import Land, Farmers
import httpx
import os
from typing import Dict, Any
from pydantic import BaseModel

router = APIRouter(prefix="/external", tags=["External APIs"])


class ReverseGeocodeRequest(BaseModel):
    latitude: float
    longitude: float


class WeatherRequest(BaseModel):
    latitude: float
    longitude: float


class CropRecommendationRequest(BaseModel):
    land_id: int


@router.post("/reverse-geocode")
async def reverse_geocode(location_data: ReverseGeocodeRequest):
    """
    Get address from latitude and longitude using BigDataCloud API.
    """
    url = "https://api.bigdatacloud.net/data/reverse-geocode-client"
    params = {
        "latitude": location_data.latitude,
        "longitude": location_data.longitude
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, params=params, timeout=10.0)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Failed to fetch address: {str(e)}"
            )


@router.post("/weather")
async def get_weather(weather_data: WeatherRequest):
    """
    Get current weather and 5-day forecast using WeatherAPI.
    """
    api_key = os.getenv("WEATHER_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Weather API key not configured"
        )
    
    base_url = "http://api.weatherapi.com/v1"
    location = f"{weather_data.latitude},{weather_data.longitude}"
    
    async with httpx.AsyncClient() as client:
        try:
            # Get current weather
            current_response = await client.get(
                f"{base_url}/current.json",
                params={"key": api_key, "q": location},
                timeout=10.0
            )
            current_response.raise_for_status()
            current_weather = current_response.json()
            
            # Get forecast
            forecast_response = await client.get(
                f"{base_url}/forecast.json",
                params={"key": api_key, "q": location, "days": 5},
                timeout=10.0
            )
            forecast_response.raise_for_status()
            forecast_weather = forecast_response.json()
            
            return {
                "current": current_weather,
                "forecast": forecast_weather
            }
        except httpx.HTTPError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Failed to fetch weather data: {str(e)}"
            )


@router.post("/crop-recommendation")
async def get_crop_recommendation(
    recommendation_data: CropRecommendationRequest,
    db: Session = Depends(get_db),
    farmer: Farmers = Depends(get_current_farmer)
):
    """
    Get AI-powered crop recommendations based on land data and weather.
    """
    # Fetch land data
    land = db.query(Land).filter(
        Land.id == recommendation_data.land_id,
        Land.farmer_id == farmer.id
    ).first()
    
    if not land:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Land not found or access denied"
        )
    
    # Get weather data (simplified - you may want to get actual coordinates)
    # For now, using dummy coordinates - replace with actual location parsing
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Groq API key not configured"
        )
    
    # Construct prompt
    prompt = f"""
    You are an expert agricultural advisor.
    Based on the given data, respond ONLY with a valid JSON array of exactly 3 objects.
    Each object must have:
      - "name": the crop name
      - "reason": the reason for recommendation
    Do not include any text before or after the JSON.

    Data:
    Location: {land.location or "unknown"}
    Area: {land.area or 0} hectares
    Soil: {land.type_of_soil or "unknown"}
    pH: {land.ph or "unknown"}
    
    Provide 3 crop recommendations suitable for this land.
    """
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                    "max_tokens": 500
                },
                timeout=30.0
            )
            response.raise_for_status()
            
            data = response.json()
            raw_content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            
            # Parse JSON from response
            import json
            try:
                crops = json.loads(raw_content)
                return crops
            except json.JSONDecodeError:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="AI did not return valid JSON"
                )
            
        except httpx.HTTPError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Failed to get crop recommendations: {str(e)}"
            )