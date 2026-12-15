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
Set VITE_API_URL to actual HTTPS backend URL, VITE_SUPABASE_URL, and VITE_SUPABASE_PUBLISHABLE_KEY. Rebuild after changing these. Set backend CORS_ORIGINS to actual frontend HTTPS origin (no trailing slash).

## Optional AI
Set GEMINI_API_KEY and GEMINI_MODEL to an available multimodal model from your account; set GEMINI_EMBEDDING_MODEL to a supported model with 768 output dimensions if desired. Alternatively configure GROQ_API_KEY and GROQ_MODEL for text step selection. These are server secrets. No provider calls unless a user explicitly consents for the incident; admin must explicitly consent for external document indexing. Model availability and quotas change; check provider dashboard. Uploaded files and external AI content must be synthetic. AI errors escalate instead of inventing steps.

## Verification
Open /health, then sign in and create a synthetic incident. Run baseline without consent, test an unanswerable request, test phishing escalation, confirm employee cannot approve, and sign in as analyst to inspect review queue. Verify that tickets persist after a backend restart. Test screenshot and embedding providers only after configuring credentials. Free plan capacity and resource limits are not guaranteed.
