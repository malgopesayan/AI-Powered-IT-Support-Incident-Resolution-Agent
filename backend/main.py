from dotenv import load_dotenv
load_dotenv()
import os, io, base64, uuid, time, threading, logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request, UploadFile, File, Form, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from PIL import Image, ImageOps
from pypdf import PdfReader
from auth import MODE, DEMO, demo_login, current, require
from store import initialize, POSTGRES, create_ticket, list_tickets, get_ticket, change, now, knowledge_list, add_knowledge, approve_knowledge
from engine import run, sanitize, vision_ready, text_ready, text_model, vision_model, embedding_model, VERSION
from fastapi.responses import HTMLResponse
from knowledge import RUNBOOKS
LIMIT=threading.BoundedSemaphore(2)
@asynccontextmanager
async def lifespan(app):
    if MODE=="hosted" and (not POSTGRES or not os.getenv("SUPABASE_URL") or not os.getenv("SUPABASE_PUBLISHABLE_KEY")): raise RuntimeError("Hosted mode requires Supabase and PostgreSQL")
    if DEMO and os.getenv("RENDER"): raise RuntimeError("Fixed local demo accounts must not be deployed publicly")
    initialize(); yield
app=FastAPI(title="ResolveAI",version=VERSION,lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in os.getenv("CORS_ORIGINS","http://localhost:5173").split(",") if x.strip()],allow_methods=["GET","POST"],allow_headers=["Authorization","Content-Type","Idempotency-Key"])
@app.middleware("http")
async def headers(request,call_next):
    if int(request.headers.get("content-length","0") or 0)>5_000_000:
        from fastapi.responses import JSONResponse
        return JSONResponse({"detail":"Request too large"},status_code=413)
    r=await call_next(request); r.headers["X-Content-Type-Options"]="nosniff"; r.headers["Cache-Control"]="no-store"; return r
class Login(BaseModel):
    role:str
    password:str
class NewTicket(BaseModel):
    title:str=Field(min_length=3,max_length=120)
    description:str=Field(min_length=8,max_length=4000)
    affected:int=Field(default=1,ge=1,le=100000)
class Review(BaseModel):
    decision:str
    note:str=Field(min_length=3,max_length=1000)
class Approval(BaseModel):
    consent:bool=False
def ticket(id,a):
    r=get_ticket(id,a)
    if not r: raise HTTPException(404,"Ticket not found")
    return r
@app.get("/",response_class=HTMLResponse,include_in_schema=False)
def root():
    return """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ResolveAI API</title><style>body{margin:0;background:#0b1020;color:#e7edf8;font:16px system-ui;display:grid;min-height:100vh;place-items:center}main{max-width:600px;margin:24px;padding:32px;border:1px solid #26344b;border-radius:18px;background:#141d30}h1{margin:0 0 12px}p{color:#a9b8d1;line-height:1.6}a{display:inline-block;margin:8px 10px 0 0;padding:10px 14px;background:#263b74;color:#e7edf8;border-radius:8px;text-decoration:none}.ok{color:#64d8b2;font-weight:bold}</style></head><body><main><p class="ok">● API running</p><h1>ResolveAI Backend</h1><p>IT Support &amp; Incident Resolution Agent. FastAPI · LangGraph · NVIDIA Nemotron · PostgreSQL / pgvector.</p><p>The frontend is hosted separately as a static site. Use the links below for API status and documentation.</p><a href="/health">Health check</a><a href="/docs">Swagger API</a><a href="/api/config">Configuration</a></main></body></html>"""
@app.get("/health")
def health(): return {"status":"ok","mode":MODE}
@app.get("/api/config")
def config(): return {"mode":MODE,"demo_login":DEMO,"database":"postgresql" if POSTGRES else "sqlite","llm":text_ready(),"vision":vision_ready(),"semantic_embeddings":bool(embedding_model()),"version":VERSION,"llm_provider":"NVIDIA NIM","text_model":text_model(),"vision_model":vision_model(),"embedding_provider":"Gemini" if embedding_model() else "local lexical"}
@app.post("/api/auth/demo")
def login(body:Login): return {"access_token":demo_login(body.role,body.password)}
@app.get("/api/me")
def me(a=Depends(current)): return a
@app.get("/api/tickets")
def tickets(a=Depends(current)): return list_tickets(a)
@app.post("/api/tickets",status_code=201)
def create(body:NewTicket,a=Depends(current),idempotency_key:str=Header(max_length=100)):
    if not idempotency_key.strip(): raise HTTPException(400,"Idempotency key required")
    return create_ticket(a,{"title":sanitize(body.title),"description":sanitize(body.description),"affected":body.affected},idempotency_key)
@app.get("/api/tickets/{id}")
def detail(id:str,a=Depends(current)): return ticket(id,a)[0]
def prepare_image(file):
    if not file: return ""
    data=file.file.read(3_000_001)
    if len(data)>3_000_000: raise HTTPException(413,"Screenshot exceeds 3 MB")
    try:
        with Image.open(io.BytesIO(data)) as im:
            if im.format not in ("JPEG","PNG","WEBP") or im.width*im.height>12_000_000: raise ValueError()
            im=ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((1280,1280))
            b=io.BytesIO(); im.save(b,"JPEG",quality=80); return base64.b64encode(b.getvalue()).decode()
    except Exception: raise HTTPException(400,"Invalid screenshot")
@app.post("/api/tickets/{id}/run")
def execute(id:str,consent:bool=Form(False),screenshot:UploadFile|None=File(None),a=Depends(current)):
    p,v=ticket(id,a)
    if p["status"] in ("running","resolved"): raise HTTPException(409,"Ticket is running or resolved")
    if len(p["runs"])>=10: raise HTTPException(429,"Ticket run limit reached")
    image=prepare_image(screenshot)
    if not LIMIT.acquire(blocking=False): raise HTTPException(429,"AI busy; retry shortly")
    try:
        if not change(id,a,v,{"status":"running","run_started":now()}): raise HTTPException(409,"Ticket changed")
        start=time.perf_counter()
        try:
            result=run(p["title"]+" "+p["description"],p["affected"],consent,image)
            result["status"]=result.get("status","review_pending")
        except Exception:
            logging.warning("Workflow failed; ticket sent to review")
            result={"status":"review_pending","reason":"Workflow failed; analyst review required","steps":[],"sources":[],"trace":[],"mode":"failed"}
        result.update(id=str(uuid.uuid4()),created_at=now(),latency_ms=round((time.perf_counter()-start)*1000),actor=a["id"])
        updated=change(id,a,v+1,{"status":result["status"],"runs":p["runs"]+[result],"history":p["history"]+[{"at":now(),"actor":a["id"],"event":result["status"]}]})
        if not updated: raise HTTPException(409,"Ticket changed during run")
        return updated
    finally: LIMIT.release()
@app.post("/api/tickets/{id}/review")
def review(id:str,b:Review,a=Depends(current)):
    p,v=ticket(id,a)
    if b.decision=="confirm":
        if p["owner"]!=a["id"] or p["status"] not in ("recommendation_ready","approved"): raise HTTPException(403,"Cannot confirm this ticket")
        status="resolved"
    else:
        require(a,"analyst","admin")
        if b.decision not in ("approve","escalate","reject","recover"): raise HTTPException(400,"Invalid decision")
        if b.decision=="recover":
            if p["status"]!="running": raise HTTPException(409,"No interrupted run")
            from datetime import datetime,timezone
            if (datetime.now(timezone.utc)-datetime.fromisoformat(p["run_started"])).total_seconds()<120: raise HTTPException(409,"Run may still be active")
            status="review_pending"
        else:
            if p["status"] not in ("review_pending","recommendation_ready","escalated"): raise HTTPException(409,"Ticket not reviewable")
            status={"approve":"approved","reject":"review_pending","escalate":"escalated"}[b.decision]
            if b.decision=="approve" and (not p["runs"] or not p["runs"][-1].get("approved")): raise HTTPException(409,"No validated recommendation; escalate or reject")
    out=change(id,a,v,{"status":status,"history":p["history"]+[{"at":now(),"actor":a["id"],"event":status,"note":sanitize(b.note)}]})
    if not out: raise HTTPException(409,"Ticket changed")
    return out
@app.get("/api/knowledge")
def knowledge(a=Depends(current)):
    return [{"id":i,"title":t,"content":"\n".join(s),"status":"approved","embedding_model":"lexical"} for i,t,k,s in RUNBOOKS]+knowledge_list(a["role"]!="employee")
@app.post("/api/knowledge",status_code=201)
def upload(file:UploadFile=File(...),title:str=Form(min_length=3,max_length=200),a=Depends(current)):
    require(a,"analyst","admin")
    raw=file.file.read(3_000_001)
    if len(raw)>3_000_000: raise HTTPException(413,"Document exceeds 3 MB")
    try:
        name=(file.filename or "").lower()
        if name.endswith(".pdf"):
            pdf=PdfReader(io.BytesIO(raw))
            if len(pdf.pages)>30: raise ValueError()
            content="\n".join(p.extract_text() or "" for p in pdf.pages)
        elif name.endswith((".txt",".md")): content=raw.decode("utf-8")
        else: raise ValueError()
        if not content.strip() or len(content)>15000: raise ValueError()
        id=add_knowledge(sanitize(title),content)
    except Exception: raise HTTPException(400,"Invalid, unsupported or suspicious document")
    return {"id":id,"status":"draft"}
@app.post("/api/knowledge/{id}/approve")
def approve(id:str,b:Approval,a=Depends(current)):
    require(a,"admin")
    try: ok=approve_knowledge(id,bool(b.consent and embedding_model()))
    except Exception: raise HTTPException(503,"Indexing failed")
    if not ok: raise HTTPException(404,"Document not found")
    return {"id":id,"status":"approved"}
@app.get("/api/analytics")
def analytics(a=Depends(current)):
    rows=list_tickets(a); runs=[r for p in rows for r in p["runs"]]; cats={}
    for p in rows:
        if p["runs"]:
            c=p["runs"][-1].get("category","Unknown"); cats[c]=cats.get(c,0)+1
    lat=sorted(r["latency_ms"] for r in runs)
    return {"tickets":len(rows),"runs":len(runs),"resolved":sum(p["status"]=="resolved" for p in rows),"pending":sum(p["status"]=="review_pending" for p in rows),"escalated":sum(p["status"]=="escalated" for p in rows),"categories":cats,"median_latency_ms":lat[len(lat)//2] if lat else None,"scope":"up to 500 accessible tickets"}
