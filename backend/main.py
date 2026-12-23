"""SmartLab JSON API for web and mobile clients."""

from __future__ import annotations

import os
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.calculations import calculate_buffer, calculate_media, convert_units, simulate_growth

app = FastAPI(title="SmartLab API", version="1.0.0", description="Shared educational laboratory calculation service")
allowed_origins = [origin.strip() for origin in os.getenv("SMARTLAB_CORS_ORIGINS", "*").split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_methods=["GET", "POST"],
                   allow_headers=["Content-Type", "Authorization"])


class BufferRequest(BaseModel):
    target_ph: float = Field(ge=0, le=14)
    pka: float = Field(ge=0, le=14)
    concentration_mm: float = Field(gt=0)
    volume_ml: float = Field(gt=0)
    acid_mw: float = Field(gt=0)
    base_mw: float = Field(gt=0)


class ConversionRequest(BaseModel):
    category: str
    conversion: str
    value: float


class MediaRequest(BaseModel):
    concentration_g_l: float = Field(gt=0)
    volume_l: float = Field(gt=0)


class GrowthRequest(BaseModel):
    initial_od: float = Field(gt=0)
    maximum_od: float = Field(gt=0)
    growth_rate: float = Field(gt=0)
    duration_hours: float = Field(gt=0, le=240)
    interval_hours: float = Field(gt=0, le=24)
    glucose_g_l: float = Field(ge=0)


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "service": "smartlab-api"}


@app.post("/api/v1/calculations/buffer")
def buffer(request: BufferRequest) -> dict:
    return calculate_buffer(**request.dict())


@app.post("/api/v1/conversions")
def conversion(request: ConversionRequest) -> dict:
    try:
        return convert_units(**request.dict())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/v1/calculations/media")
def media(request: MediaRequest) -> dict:
    return calculate_media(**request.dict())


@app.post("/api/v1/calculations/growth")
def growth(request: GrowthRequest) -> dict:
    try:
        return simulate_growth(**request.dict())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
