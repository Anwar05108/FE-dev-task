# Dummy Backend API Server

This is a dummy backend server that implements all the API endpoints required by the onboarding frontend application.

## Installation

1. Make sure you have Python 3.8+ installed
2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Running the Server

Start the server with:

```bash
python main.py
```

Or using uvicorn directly:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The server will start on `http://localhost:8000`

## API Endpoints

All endpoints follow the API contract specified in the main README.md:

- `POST /api/v1/session/start` - Start a new onboarding session
- `POST /api/v1/user-verification/send-otp` - Send OTP to user's email
- `POST /api/v1/user-verification/verify-otp` - Verify OTP code
- `PUT /api/v1/business-logic/csv-upload` - Upload CSV file
- `POST /api/v1/business-logic/get-started` - Get business logic analysis
- `POST /api/v1/business-logic/confirm` - Confirm business logic
- `PUT /api/v1/complete-onboarding` - Complete onboarding
- `GET /health` - Health check endpoint

## Testing OTP

When you send an OTP, the code will be printed to the console. Use that code to verify.

Example:
```
[DEBUG] OTP for user@example.com: 123456
```

## Notes

- This is a dummy backend for development/testing purposes only
- All data is stored in-memory and will be lost when the server restarts
- OTP codes are printed to console instead of being sent via email
- CORS is enabled for localhost development
- Session and auth tokens are stored in cookies

## Frontend Configuration

Make sure your frontend's `.env` file has:

```
VITE_BACKEND_URL=http://localhost:8000
```

