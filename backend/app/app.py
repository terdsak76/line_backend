from fastapi import FastAPI, HTTPException, Query, Request, Response, Depends,UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
import json
from datetime import datetime
import pytz
from pydantic import ValidationError

from sqlalchemy.orm import Session
from .database import SessionLocal
from .database import Base, engine
from .models import Driver,Job,GPSLog,FuelFilling,PodPhoto
from .schemas import GPSData, LineUser, JobResponse,JobStatusLog,FuelLogRequest

from linebot.v3.messaging import Configuration,ApiClient,MessagingApi,ReplyMessageRequest,TextMessage
import os
import uuid
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS


PROJECT_NAME: str = "Fleet Tracking API"
CHANNEL_ACCESS_TOKEN = "Y3iv2Tz5PVZMYiTCyEn8uDOLVuTHv777tWBPFFL54jLjzT4AxxAz5zf1Ve9VKzAuol2cUlXPCgK6+ncO2PmNKXr0NKYjBh0Mv04eWqXciDKHe2yeNrEZZMmxkvcllRQakg3X2Jhz5PNDVY/wOGqdQAdB04t89/1O/w1cDnyilFU="

UPLOAD_DIR = "uploads/photos"
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(title=PROJECT_NAME)
Base.metadata.create_all(bind=engine)
# Allow React/Vercel frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # production: replace with your domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


configuration = Configuration(
    access_token=CHANNEL_ACCESS_TOKEN
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_exif_data(image):
    exif_data = {}
    info = image._getexif()
    if info:
        for tag, value in info.items():
            tag_name = TAGS.get(tag, tag)
            exif_data[tag_name] = value
    return exif_data

def get_gps_info(exif_data):
    gps_info = {}
    if 'GPSInfo' not in exif_data:
        return None
    for key, val in exif_data['GPSInfo'].items():
        tag_name = GPSTAGS.get(key, key)
        gps_info[tag_name] = val
    return gps_info

def convert_to_decimal(degrees, minutes, seconds, direction):
    decimal = float(degrees) + float(minutes) / 60 + float(seconds) / 3600
    if direction in ['S', 'W']:
        decimal *= -1
    return decimal

def extract_gps(image_path):
    try:
        image = Image.open(image_path)
        exif_data = get_exif_data(image)
        gps_info = get_gps_info(exif_data)

        if not gps_info:
            return None, None

        lat = convert_to_decimal(
            gps_info['GPSLatitude'][0],
            gps_info['GPSLatitude'][1],
            gps_info['GPSLatitude'][2],
            gps_info['GPSLatitudeRef']
        )
        lon = convert_to_decimal(
            gps_info['GPSLongitude'][0],
            gps_info['GPSLongitude'][1],
            gps_info['GPSLongitude'][2],
            gps_info['GPSLongitudeRef']
        )
        return lat, lon

    except Exception as e:
        print(f"GPS extraction error: {e}")
        return None, None

with ApiClient(configuration) as api_client:
    messaging_api = MessagingApi(api_client)

    def update_dispatch_status(
            db: Session,
            dispatch_id: int,
            status: str,
            timestamp: datetime = None
    ):
        job = (
            db.query(Job)
            .filter(Job.id == dispatch_id)
            .first()
        )

        if not job:
            raise Exception(
                f"Dispatch {dispatch_id} not found"
            )

        job.status = status
        if status in ('Accepted', 'Rejected') and timestamp:
            job.responded_at = timestamp
        elif status == 'Started' and timestamp:
            job.started_at = timestamp
        elif status == 'Finished' and timestamp:
            job.finished_at = timestamp

        db.commit()
        db.refresh(job)
        updated_job = (
            db.query(Job)
            .filter(Job.id == dispatch_id)
            .first()
        )
        print("DB status after commit:", updated_job.status)

        return job

    @app.get("/")
    async def root():
        return {"message": "Welcome to the Fleet Tracking API"}

    @app.post("/line/webhook")
    async def webhook(request: Request):
        db = SessionLocal()
        body = await request.json()
        print(json.dumps(body, indent=2))

        for event in body["events"]:

            user_id = event["source"]["userId"]

            print(user_id)

            if event["type"] == "message":

                text = event["message"]["text"]

                if text.startswith("REGISTER"):
                    driver_code = text.split()[1]
                    driver_name = text.split()[2]

                    driver = Driver(
                        driver_code=driver_code,
                        line_user_id=user_id,
                        driver_name = driver_name
                    )

                    db.add(driver)
                    db.commit()

                    print("Driver registered")

                    print(driver_code)
                    print(user_id)

            if event["type"] == "postback":
                data = event["postback"]["data"]
                dispatch_id = int(
                    data.split("dispatch_id=")[1]
                )

                reply_token = event["replyToken"]
                job = db.query(Job).filter(Job.id == dispatch_id).first()

                if job.status in ["Accepted", "Rejected"]:
                    messaging_api.reply_message(
                        ReplyMessageRequest(
                            reply_token=reply_token,
                            messages=[
                                TextMessage(
                                    text=f"Job already {job.status} ❗"
                                )
                            ]
                        )
                    )
                    return

                message = ""
                if "action=accept" in data:

                    update_dispatch_status(
                        db,
                        dispatch_id=dispatch_id,
                        status="Accepted",
                        timestamp=datetime.now(pytz.timezone('Asia/Bangkok'))
                    )
                    message = "✅ Job accepted successfully."

                elif "action=reject" in data:


                    update_dispatch_status(
                        db,
                        dispatch_id=dispatch_id,
                        status="Rejected",
                        timestamp=datetime.now(pytz.timezone('Asia/Bangkok'))
                    )
                    message = "❌ Job rejected"

                messaging_api.reply_message(
                    ReplyMessageRequest(
                        reply_token=reply_token,
                        messages=[
                            TextMessage(
                                text=message
                            )
                        ]
                    )
                )

        return Response(content="OK", media_type="text/plain")


    @app.post("/gps")
    async def save_gps(request: Request, db: Session = Depends(get_db)):
        body = await request.json()
        print("--- RAW GPS BODY ---")
        print(json.dumps(body, indent=2))
        print("--------------------")

        try:
            data = GPSData(**body)
        except ValidationError as e:
            print(f"Pydantic validation failed: {e.json()}")
            raise HTTPException(status_code=400, detail=f"Invalid data format: {e.json()}")

        # Parse the ISO 8601 timestamp string from the device
        utc_dt = datetime.fromisoformat(data.timestamp.replace('Z', '+00:00'))

        # Convert to Bangkok timezone
        bangkok_tz = pytz.timezone('Asia/Bangkok')
        bangkok_dt = utc_dt.astimezone(bangkok_tz)

        gps = GPSLog(
            driver_id=data.driver_id,
            lat=data.lat,
            lon=data.lon,
            speed=data.speed,
            accuracy=data.accuracy,
            timestamp=bangkok_dt.isoformat()
        )
        try:
            db.add(gps)
            db.commit()
        except Exception as e:
            db.rollback()
            print(f"Database error: {e}")
            return {"success": False, "message": "Error saving GPS data."}

        db.refresh(gps)
        return {"success": True, "id": gps.id}


    @app.get("/gps/{driver_id}")
    def get_driver_logs(driver_id: str, db: Session = Depends(get_db)):
        logs = (
            db.query(GPSLog)
            .filter(GPSLog.driver_id == driver_id)
            .all()
        )
        return logs
    
    @app.post("/current_job")
    def get_current_job(line_user: LineUser, db: Session = Depends(get_db)):
        driver = db.query(Driver).filter(Driver.line_user_id == line_user.line_user_id).first()
        if not driver:
            raise HTTPException(status_code=404, detail="Driver not found")

        job = db.query(Job).filter(
            Job.assigned_driver == driver.driver_code,
            Job.status.in_(["Accepted", "Started"])
        ).first()
        if not job:
            raise HTTPException(status_code=404, detail="No accepted job found for this driver")
            
        return job

    @app.post("/pending_job")
    def get_pending_job(line_user: LineUser, db: Session = Depends(get_db)):
        print(f"Searching for pending job for line_user_id: {line_user.line_user_id}")
        driver = db.query(Driver).filter(Driver.line_user_id == line_user.line_user_id).first()
        if not driver:
            print("Driver not found in database.")
            raise HTTPException(status_code=404, detail="Driver not found")

        print(f"Found driver: {driver.driver_code}")
        job = db.query(Job).filter(Job.assigned_driver == driver.driver_code, Job.status == "Pending").first()
        if not job:
            print(f"No pending job found for driver: {driver.driver_code}")
            raise HTTPException(status_code=404, detail="No pending job found for this driver")

        print(f"Found pending job: {job.job_number}")
        return job

    @app.post("/job_response")
    def handle_job_response(response_data: JobResponse, db: Session = Depends(get_db)):
        driver = db.query(Driver).filter(Driver.line_user_id == response_data.line_user_id).first()
        if not driver:
            raise HTTPException(status_code=404, detail="Driver not found")

        job = db.query(Job).filter(Job.id == response_data.dispatch_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        if job.assigned_driver != driver.driver_code:
            raise HTTPException(status_code=403, detail="Job not assigned to this driver")

        if job.status in ["Accepted", "Rejected"]:
            raise HTTPException(status_code=400, detail=f"Job already {job.status}")

        new_status = ""
        if response_data.action == "accept":
            new_status = "Accepted"
        elif response_data.action == "reject":
            new_status = "Rejected"
        else:
            raise HTTPException(status_code=400, detail="Invalid action")

        try:
            update_dispatch_status(
                db,
                dispatch_id=response_data.dispatch_id,
                status=new_status,
                timestamp=datetime.now(pytz.timezone('Asia/Bangkok'))
            )
            return {"success": True, "message": f"Job {new_status.lower()}."}
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/log_job")
    def handle_start_job(response_data: JobStatusLog, db: Session = Depends(get_db)):
        driver = db.query(Driver).filter(Driver.line_user_id == response_data.line_user_id).first()
        if not driver:
            raise HTTPException(status_code=404, detail="Driver not found")

        job = db.query(Job).filter(Job.id == response_data.id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        if job.assigned_driver != driver.driver_code:
            raise HTTPException(status_code=403, detail="Job not assigned to this driver")

        new_status = ""
        if response_data.status == "start":
            new_status = "Started"
        elif response_data.status == "finish":
            new_status = "Finished"
        else:
            raise HTTPException(status_code=400, detail="Invalid action")

        try:
            update_dispatch_status(
                db,
                dispatch_id=response_data.id,
                status=new_status,
                timestamp=datetime.now(pytz.timezone('Asia/Bangkok'))
            )
            return {"success": True, "message": f"Job {new_status.lower()}."}
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=str(e))


    @app.post("/log_fuel")
    def log_fuel(data: FuelLogRequest, db: Session = Depends(get_db)):

        # Verify driver exists
        driver = db.query(Driver).filter(Driver.line_user_id == data.line_user_id).first()
        if not driver:
            raise HTTPException(status_code=404, detail="Driver not found")

        # Create fuel log
        fuel_log = FuelFilling(
            line_user_id=data.line_user_id,
            station_id=data.station_id,
            station_name=data.station_name,
            job_id=data.job_id,
            liters=data.liters,
            amount=data.amount,
            # created_at is auto-set by DB default
        )

        db.add(fuel_log)
        db.commit()
        db.refresh(fuel_log)

        return {"message": "Fuel log saved successfully", "id": fuel_log.id}


    @app.post("/upload_photo")
    async def upload_photo(
            file: UploadFile = File(...),
            line_user_id: str = Form(...),
            job_id: str = Form(None),
            db: Session = Depends(get_db)
    ):
        driver = db.query(Driver).filter(Driver.line_user_id == line_user_id).first()
        if not driver:
            raise HTTPException(status_code=404, detail="Driver not found")

        # Save file
        ext = os.path.splitext(file.filename)[1] or '.jpg'
        filename = f"{uuid.uuid4().hex}{ext}"
        file_path = os.path.join(UPLOAD_DIR, filename)

        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # Extract GPS from saved file
        latitude, longitude = extract_gps(file_path)
        print(f"Extracted GPS: {latitude}, {longitude}")

        # Save to DB
        photo = PodPhoto(
            line_user_id=line_user_id,
            job_id=int(job_id) if job_id else None,
            file_path=file_path,
            latitude=latitude,
            longitude=longitude,
        )
        db.add(photo)
        db.commit()
        db.refresh(photo)

        return {
            "message": "Photo uploaded",
            "id": photo.id,
            "file_path": file_path,
            "latitude": latitude,
            "longitude": longitude
        }