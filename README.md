# ResolveAI — AI-Powered IT Support & Incident Resolution Agent

An independent Generative AI portfolio application for IT support operations. A React/Vite static site talks to a Python FastAPI API. Eight LangGraph nodes classify issues, retrieve approved runbooks, select cited steps, validate evidence and route uncertain cases to human review.

**Status: initial vertical slice.** Local demo, hosted configuration, provider adapters and test code are implemented; live builds, provider calls and hosted deployment require verification. See [implementation status](docs/IMPLEMENTATION_STATUS.md).

## Run locally (no paid services or AI keys)

1. Python 3.12 and Node 22 recommended.
2. In backend: create a venv, activate it, install requirements, copy .env.example to .env.
3. Run `uvicorn main:app --host 127.0.0.1 --port 8000`.
4. In frontend: copy .env.example to .env, run `npm install` then `npm run dev`.
5. Open http://localhost:5173. Choose employee, analyst or admin, then click Use demo password. Local-only synthetic accounts share the password shown by the form. Do not publicly host this mode.
6. Submit a ticket such as "VPN error 809 cannot connect VPN" and run AI analysis. Without AI credentials, the app uses an extractive runbook baseline, explicitly labeled.

## Tests
In backend: `pip install -r requirements-dev.txt`, `pytest -q`, `python evaluate.py`.
In frontend: `npm install`, `npm run build`.
A CI workflow runs these checks on push if Actions is enabled.

## Deployment
See [Render + Supabase setup](docs/DEPLOYMENT.md). Backend and frontend are separate Render services. Do not expose secrets in frontend variables. The schema must be applied before hosted startup. Supabase and NVIDIA hosted API free eligibility and quotas are account-dependent.

## Scope
Synthetic IT data only. No external command execution, remote access, password resets, real corporate integration or guarantee of hallucination-free output. Custom documents are retrieved for evidence and require human review; only preapproved built-in steps are eligible for automatic recommendations.

## NVIDIA Nemotron inference
Text: `nvidia/nemotron-3-ultra-550b-a55b`. Vision: `nvidia/nemotron-3.5-super-vl-120b-a12b`. Set `NVIDIA_API_KEY` on backend only. Production frontend defaults to https://ai-powered-it-support-incident.onrender.com. Gemini is optional for embeddings only.
