# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import auth_routers, land_routers, crop_routers, marketplace_routers, external_routers
import os

app = FastAPI(
    title="Farm Management API",
    description="API for managing farms, crops, and marketplace",
    version="1.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_routers.router)
app.include_router(land_routers.router)
app.include_router(crop_routers.router)
app.include_router(marketplace_routers.router)
app.include_router(external_routers.router)


@app.get("/")
def read_root():
    return {
        "message": "Farm Management API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)