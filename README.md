# GreenSwap (technova-2025)

Swipe-to-swap marketplace for pre-loved items. Next.js frontend (`frontend/`), Flask API (`backend/`), MongoDB Atlas.

**Try it:** click **Try the demo** on the sign-in card, or sign in with `demo@greenswap.example` / `trygreenswap`.
The demo account is reset every night.

## Run locally

```bash
# backend (http://127.0.0.1:8000)
cd backend
cp .env.example .env        # fill in MONGO_URI and SECRET_KEY
pip install -r requirements.txt
python seed_demo.py         # optional: create the demo account + sample data
python app.py

# frontend (http://localhost:3000)
cd frontend
npm install
npm run dev
```

## Deploy

**Database (MongoDB Atlas):** under *Network Access*, allow `0.0.0.0/0`. Render's outgoing IPs aren't fixed.

**Backend → Render:** *New → Blueprint*, pick this repo (it reads `render.yaml`). When asked, set:
- `MONGO_URI`: the Atlas connection string
- `CORS_ORIGINS`: the frontend's URL, for example `https://your-app.vercel.app` (no trailing slash)

`SECRET_KEY` is generated for you. Free instances sleep after ~15 minutes idle, so the first request after that takes up to a minute.

**Frontend → Vercel:** *New Project*, import this repo, set **Root Directory** to `frontend`, and add the env var
`NEXT_PUBLIC_API_URL=https://<your-render-service>.onrender.com`.

**Demo account:**
1. Run `python seed_demo.py` once with `MONGO_URI` pointing at the production database.
2. Add `MONGO_URI` as a GitHub Actions secret. `.github/workflows/reset-demo.yml` then re-seeds the demo every night; you can also run it by hand from the *Actions* tab.

To change the demo login, set `DEMO_EMAIL` / `DEMO_PASSWORD` for the seed script and `NEXT_PUBLIC_DEMO_EMAIL` / `NEXT_PUBLIC_DEMO_PASSWORD` on Vercel.

**Images** are stored in MongoDB (GridFS), so they survive redeploys. If you have older images in `backend/uploads/`, run `python migrate_uploads.py` once to copy them into the database.
