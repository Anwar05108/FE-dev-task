"""
Dummy Backend API Server for Onboarding Frontend
This server implements all the API endpoints as specified in the API contract.
"""
from fastapi import FastAPI, UploadFile, File, Query, Cookie, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import uuid
import secrets
from datetime import datetime
import csv
import io

app = FastAPI(title="Onboarding API", version="1.0.0")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage (in production, use a database)
sessions = {}  # {session_token: onboarding_id}
auth_tokens = {}  # {session_token: auth_token}
otp_storage = {}  # {email: otp_code}
onboarding_data = {}  # {onboarding_id: {user, client, business_logic, etc.}}


# Pydantic Models
class UserInfo(BaseModel):
    email: str
    firstname: str
    lastname: str
    password: str


class ClientInfo(BaseModel):
    website: str
    country: str
    about: Optional[str] = None


class GetStartedRequest(BaseModel):
    user: UserInfo
    client: ClientInfo


class Brand(BaseModel):
    name: str
    domain: str
    brand_name_variations: List[str] = []


class BusinessLogic(BaseModel):
    own_brand: Brand
    competitor_brands: List[Brand]


class OTPSendRequest(BaseModel):
    email: str


class OTPVerifyRequest(BaseModel):
    email: str
    otp: str


def generate_session_token() -> str:
    """Generate a secure session token"""
    return secrets.token_urlsafe(32)


def generate_auth_token() -> str:
    """Generate a secure auth token"""
    return secrets.token_urlsafe(32)


def generate_otp() -> str:
    """Generate a 6-digit OTP"""
    return str(secrets.randbelow(900000) + 100000)


def verify_session_token(session_token: Optional[str], onboarding_id: str) -> bool:
    """Verify session token is valid for the onboarding_id"""
    if not session_token:
        return False
    return sessions.get(session_token) == onboarding_id


def verify_auth_token(session_token: Optional[str], onboarding_id: str) -> bool:
    """Verify auth token is valid for the onboarding_id"""
    if not session_token:
        return False
    auth_token = auth_tokens.get(session_token)
    return auth_token is not None and sessions.get(session_token) == onboarding_id


async def _start_session(response: Response):
    """Internal function to start a new onboarding session"""
    onboarding_id = str(uuid.uuid4())
    session_token = generate_session_token()
    
    sessions[session_token] = onboarding_id
    onboarding_data[onboarding_id] = {
        "created_at": datetime.now().isoformat(),
        "status": "initialized"
    }
    
    # Set session_token cookie
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=False,  # Set to True in production with HTTPS
        samesite="lax",
        max_age=30 * 60  # 30 minutes
    )
    
    return {"onboarding_id": onboarding_id}


@app.get("/api/v1/session/start")
async def start_session_get(response: Response):
    """Start a new onboarding session (GET method)"""
    return await _start_session(response)


@app.post("/api/v1/session/start")
async def start_session_post(response: Response):
    """Start a new onboarding session (POST method)"""
    return await _start_session(response)


@app.post("/api/v1/user-verification/send-otp")
async def send_otp(
    request: OTPSendRequest,
    onboarding_id: str = Query(..., alias="onboardingId"),
    session_token: Optional[str] = Cookie(None)
):
    """Send OTP to user's email"""
    # Verify session token
    if not verify_session_token(session_token, onboarding_id):
        raise HTTPException(status_code=401, detail="Invalid or missing session token")
    
    # Generate and store OTP (in production, send via email service)
    otp_code = generate_otp()
    otp_storage[request.email] = otp_code
    
    # Store email in onboarding data
    if onboarding_id not in onboarding_data:
        onboarding_data[onboarding_id] = {}
    onboarding_data[onboarding_id]["email"] = request.email
    
    print(f"[DEBUG] OTP for {request.email}: {otp_code}")  # Log OTP for testing
    
    return {
        "success": True,
        "message": f"OTP sent to {request.email}"
    }


@app.post("/api/v1/user-verification/verify-otp")
async def verify_otp(
    request: OTPVerifyRequest,
    response: Response,
    onboarding_id: str = Query(..., alias="onboardingId"),
    session_token: Optional[str] = Cookie(None)
):
    """Verify OTP code"""
    # Verify session token
    if not verify_session_token(session_token, onboarding_id):
        raise HTTPException(status_code=401, detail="Invalid or missing session token")
    
    # Check OTP
    stored_otp = otp_storage.get(request.email)
    if not stored_otp or stored_otp != request.otp:
        return {
            "success": False,
            "message": "Invalid OTP. Please try again."
        }
    
    # OTP is valid - generate auth token
    auth_token = generate_auth_token()
    auth_tokens[session_token] = auth_token
    
    # Set auth_token cookie
    response.set_cookie(
        key="auth_token",
        value=auth_token,
        httponly=True,
        secure=False,  # Set to True in production with HTTPS
        samesite="lax",
        max_age=30 * 60  # 30 minutes
    )
    
    # Clear OTP after successful verification
    otp_storage.pop(request.email, None)
    
    return {
        "success": True,
        "message": "OTP verified successfully"
    }


@app.put("/api/v1/business-logic/csv-upload")
async def upload_csv(
    onboarding_id: str = Query(..., alias="onboardingId"),
    file: UploadFile = File(...),
    session_token: Optional[str] = Cookie(None)
):
    """Upload CSV file for keyword processing"""
    # Verify session and auth tokens
    if not verify_session_token(session_token, onboarding_id):
        raise HTTPException(status_code=401, detail="Invalid or missing session token")
    if not verify_auth_token(session_token, onboarding_id):
        raise HTTPException(status_code=401, detail="Invalid or missing auth token")
    
    # Validate file type
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV file")
    
    # Read and process CSV (in production, process and store)
    try:
        contents = await file.read()
        csv_text = contents.decode('utf-8')
        csv_reader = csv.reader(io.StringIO(csv_text))
        rows = list(csv_reader)
        
        # Store CSV data (in production, process and store properly)
        if onboarding_id not in onboarding_data:
            onboarding_data[onboarding_id] = {}
        onboarding_data[onboarding_id]["csv_data"] = {
            "filename": file.filename,
            "row_count": len(rows)
        }
        
        return {
            "success": True,
            "message": f"CSV file uploaded successfully ({len(rows)} rows)"
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error processing CSV file: {str(e)}")


@app.post("/api/v1/business-logic/get-started")
async def get_started(
    request: GetStartedRequest,
    onboarding_id: str = Query(..., alias="onboardingId"),
    session_token: Optional[str] = Cookie(None)
):
    """Process get-started request and return business logic"""
    # Verify session and auth tokens
    if not verify_session_token(session_token, onboarding_id):
        raise HTTPException(status_code=401, detail="Invalid or missing session token")
    if not verify_auth_token(session_token, onboarding_id):
        raise HTTPException(status_code=401, detail="Invalid or missing auth token")
    
    # Store request data
    if onboarding_id not in onboarding_data:
        onboarding_data[onboarding_id] = {}
    onboarding_data[onboarding_id]["user"] = request.user.dict()
    onboarding_data[onboarding_id]["client"] = request.client.dict()
    
    # Generate dummy business logic (in production, use AI/ML to analyze)
    # Extract domain from website
    website = request.client.website
    domain = website.replace("https://", "").replace("http://", "").split("/")[0]
    
    # Generate own brand
    own_brand = Brand(
        name=domain.split(".")[0].capitalize(),
        domain=domain,
        brand_name_variations=[domain.split(".")[0]]
    )
    
    # Generate dummy competitors based on country/domain
    competitor_brands = [
        Brand(
            name=f"Competitor {i+1}",
            domain=f"competitor{i+1}.com",
            brand_name_variations=[f"Comp{i+1}"]
        )
        for i in range(3)
    ]
    
    business_logic = BusinessLogic(
        own_brand=own_brand,
        competitor_brands=competitor_brands
    )
    
    # Store business logic
    onboarding_data[onboarding_id]["business_logic"] = business_logic.dict()
    
    return business_logic.dict()


@app.post("/api/v1/business-logic/confirm")
async def confirm_business_logic(
    business_logic: BusinessLogic,
    onboarding_id: str = Query(..., alias="onboardingId"),
    session_token: Optional[str] = Cookie(None)
):
    """Confirm business logic updates"""
    # Verify session and auth tokens
    if not verify_session_token(session_token, onboarding_id):
        raise HTTPException(status_code=401, detail="Invalid or missing session token")
    if not verify_auth_token(session_token, onboarding_id):
        raise HTTPException(status_code=401, detail="Invalid or missing auth token")
    
    # Update business logic
    if onboarding_id not in onboarding_data:
        onboarding_data[onboarding_id] = {}
    onboarding_data[onboarding_id]["business_logic"] = business_logic.dict()
    onboarding_data[onboarding_id]["status"] = "confirmed"
    
    return {
        "success": True,
        "message": "Business logic confirmed successfully"
    }


@app.put("/api/v1/complete-onboarding")
async def complete_onboarding(
    onboarding_id: str = Query(..., alias="onboardingId"),
    session_token: Optional[str] = Cookie(None)
):
    """Complete the onboarding process"""
    # Verify session and auth tokens
    if not verify_session_token(session_token, onboarding_id):
        raise HTTPException(status_code=401, detail="Invalid or missing session token")
    if not verify_auth_token(session_token, onboarding_id):
        raise HTTPException(status_code=401, detail="Invalid or missing auth token")
    
    # Mark onboarding as complete
    if onboarding_id not in onboarding_data:
        raise HTTPException(status_code=404, detail="Onboarding session not found")
    
    onboarding_data[onboarding_id]["status"] = "completed"
    onboarding_data[onboarding_id]["completed_at"] = datetime.now().isoformat()
    
    return {
        "success": True,
        "message": "Onboarding completed successfully"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "service": "onboarding-api"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

