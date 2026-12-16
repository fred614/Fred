# Fred

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from rail_data import RailData

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="Rail Board",
    version="2.0.0",
    description="Panneau ferroviaire français"
)

rail = RailData(
    api_url=os.getenv("RAIL_API_URL", "https://api.sncf.com/v1"),
    api_token=os.getenv("RAIL_API_TOKEN", "")
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health():
    return {"status": "ok", "application": "rail-board", "version": "2.0.0"}


@app.get("/api/stations")
async def stations(q: str = Query(min_length=2, max_length=80)):
    try:
        return await rail.search_stations(q)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@app.get("/api/board")
async def board(
    station_id: str,
    board_type: str = "departures",
    count: int = Query(default=15, ge=1, le=50)
):
    if board_type not in ("departures", "arrivals"):
        raise HTTPException(status_code=400, detail="Type de panneau invalide")

    try:
        return await rail.get_board(station_id, board_type, count)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))
