# Deploy on free tiers

## Supabase
- Create a free project. Open SQL Editor and execute backend/schema.sql. Review existing extensions; SQL assumes vector is installed in the extensions schema.
- Under Authentication create individually authorized test users. Disable open signup if possible. Copy their UUIDs for ADMIN_IDS and ANALYST_IDS. All other authenticated users are employees. The initial analyst scope includes all demo tickets.
- Obtain project URL and publishable key, plus the session pooler PostgreSQL URI (port 5432; SSL required). Store the database URI only on the backend. Use a dedicated restricted role for a real deployment, not a privileged shared database account. Never put the password in GitHub.
- Set the backend environment variables from backend/.env.example; hosted mode requires APP_MODE=hosted, ALLOW_LOCAL_DEMO=false, DATABASE_URL, SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, CORS_ORIGINS. Set ADMIN_IDS and ANALYST_IDS to comma-separated UUIDs. Use sslmode=require in the URI.

## Render backend
New Web Service → repository → root directory backend → Python → Free plan.
Build: pip install -r requirements.txt
Start: uvicorn main:app --host 0.0.0.0 --port $PORT
Health check: /health
Set the variables above. The backend rejects hosted mode without PostgreSQL or Supabase, and rejects local demo credentials on Render. If backend sleeps, allow time for the first request; no artificial keepalive.

## Render static frontend
New Static Site → same repository → root directory frontend.
Build: npm install && npm run build
Publish directory: dist
Add rewrite /* to /index.html.
Set VITE_API_URL to https://ai-powered-it-support-incident.onrender.com (or your actual HTTPS backend URL), VITE_SUPABASE_URL, and VITE_SUPABASE_PUBLISHABLE_KEY. Rebuild after changing these. Set backend CORS_ORIGINS to actual frontend HTTPS origin (no trailing slash).

## NVIDIA AI
Set NVIDIA_API_KEY on the backend only. NVIDIA_TEXT_MODEL defaults to nvidia/nemotron-3-ultra-550b-a55b; NVIDIA_VISION_MODEL defaults to nvidia/nemotron-3.5-super-vl-120b-a12b. Both use https://integrate.api.nvidia.com/v1/chat/completions. Generate a key at https://build.nvidia.com/. Hosted API eligibility, quotas and model availability depend on your account. Gemini/Groq are no longer used for generation. Optional GEMINI_API_KEY and GEMINI_EMBEDDING_MODEL remain solely for semantic embeddings (768 dimensions); omit both for the local lexical baseline. No provider calls without explicit consent; use synthetic data only. Failed AI calls abstain or require analyst review. The backend root now provides status and links to /health, /docs and /api/config. No GPU instance required for hosted inference.


## Verification
Open /health, then sign in and create a synthetic incident. Run baseline without consent, test an unanswerable request, test phishing escalation, confirm employee cannot approve, and sign in as analyst to inspect review queue. Verify that tickets persist after a backend restart. Test NVIDIA text and screenshot calls and optional embedding provider only after configuring credentials. Free plan capacity and resource limits are not guaranteed.
