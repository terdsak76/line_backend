from typing import Optional

from pydantic import BaseModel

class GPSData(BaseModel):
    driver_id: str
    lat: float
    lon: float
    speed: float
    accuracy: float
    timestamp: str

class LineUser(BaseModel):
    line_user_id: str

class JobResponse(BaseModel):
    dispatch_id: int
    action: str
    line_user_id: str

class JobStatusLog(BaseModel):
    id: int
    status:str
    line_user_id: str

class FuelLogRequest(BaseModel):
    line_user_id: str
    station_id: str
    station_name: str
    job_id: Optional[int] = None
    liters: float
    amount: float
