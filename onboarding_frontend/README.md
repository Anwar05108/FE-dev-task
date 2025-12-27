# Prototype
- The prototype of this app is built using [Base44](https://base44.com/), a low-code platform for building web applications quickly.
- Tom Salvat (CEO, elelem.ai) is directly developing the frontend POC.
- The base44 app is synced to a [GitHub repository](https://github.com/base44dev/elelem-ai-bb43017c) for version control and collaboration.

## Configuration

### Backend URL

The backend URL is configured via environment variables. Create a `.env.local` file in the `onboarding_frontend` directory:

```bash
# Backend API URL
VITE_BACKEND_URL=http://localhost:8000

# Optional: Commit SHA for version tracking
# VITE_COMMIT_SHA=local
```

**Default**: If not set, the app defaults to `http://localhost:8000`.

**For production**: Set `VITE_BACKEND_URL` to your production backend URL when building:
```bash
VITE_BACKEND_URL=https://api.example.com npm run build
```

## Running the app

1. Start the backend server (see `../out/README.md`)
2. Create `.env.local` file with your backend URL (optional if using default `http://localhost:8000`)
3. Install dependencies and run:
```bash
npm install
npm run dev
```

## Building the app
```bash
npm run build
```
