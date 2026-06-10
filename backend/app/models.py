from sqlalchemy import Column,Integer,String,DateTime,Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
Base = declarative_base()

class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True)
    job_number = Column(String)
    customer_name = Column(String)
    pickup_location = Column(String)
    delivery_location = Column(String)
    status = Column(String)
    assigned_driver = Column(String)
    responded_at = Column(DateTime, nullable=True)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)

class Driver(Base):
    __tablename__ = "drivers"

    id = Column(Integer, primary_key=True)
    driver_code = Column(String(20), unique=True)
    driver_name = Column(String(100))
    line_user_id = Column(String(100), unique=True)
    created_at = Column(DateTime, server_default=func.now())


class GPSLog(Base):
    __tablename__ = "gps_logs"

    id = Column(Integer, primary_key=True, index=True)

    driver_id = Column(String, index=True)

    lat = Column(Float)
    lon = Column(Float)

    speed = Column(Float, nullable=True)

    accuracy = Column(Float, nullable=True)

    timestamp = Column(String)

class FuelFilling(Base):
    __tablename__ = "fuel_fillings"

    id = Column(Integer, primary_key=True)
    line_user_id = Column(String)
    station_id = Column(String)
    station_name = Column(String)
    job_id = Column(Integer, nullable=True)
    liters = Column(Float)
    amount = Column(Float)

class PodPhoto(Base):
    __tablename__ = "pod_photos"

    id = Column(Integer, primary_key=True, index=True)
    line_user_id = Column(String(100), nullable=False)
    job_id = Column(Integer, nullable=True)
    file_path = Column(String(500), nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
