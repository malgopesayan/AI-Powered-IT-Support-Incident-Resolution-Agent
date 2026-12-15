import os, secrets, time, hmac, threading
import httpx
from fastapi import Header, HTTPException
MODE=os.getenv("APP_MODE","demo")
DEMO=MODE=="demo" and os.getenv("ALLOW_LOCAL_DEMO","false").lower()=="true"
TOKENS={}
LOCK=threading.Lock()
def demo_login(role,password):
    if not DEMO or not hmac.compare_digest(password,"ResolveDemo123!") or role not in ("employee","analyst","admin"):
        raise HTTPException(401,"Invalid demo credentials")
    token=secrets.token_urlsafe(32)
    with LOCK:
        for k in list(TOKENS):
            if TOKENS[k][1]<time.time(): TOKENS.pop(k,None)
        if len(TOKENS)>=100: raise HTTPException(429,"Demo session limit")
        TOKENS[token]=({"id":"demo-"+role,"role":role},time.time()+3600)
    return token
def current(authorization:str=Header(default="")):
    if not authorization.startswith("Bearer "): raise HTTPException(401,"Authentication required")
    t=authorization[7:]
    if DEMO:
        with LOCK: entry=TOKENS.get(t)
        if not entry or entry[1]<time.time(): raise HTTPException(401,"Session expired")
        return entry[0]
    if MODE!="hosted": raise HTTPException(503,"Authentication not configured")
    try:
        r=httpx.get(os.environ["SUPABASE_URL"].rstrip("/")+"/auth/v1/user",headers={"apikey":os.environ["SUPABASE_PUBLISHABLE_KEY"],"Authorization":"Bearer "+t},timeout=8)
        if r.status_code!=200: raise HTTPException(401,"Invalid session")
        id=r.json()["id"]
    except HTTPException: raise
    except Exception: raise HTTPException(503,"Authentication service unavailable")
    admin=[x.strip() for x in os.getenv("ADMIN_IDS","").split(",")]; analysts=[x.strip() for x in os.getenv("ANALYST_IDS","").split(",")]
    return {"id":id,"role":"admin" if id in admin else "analyst" if id in analysts else "employee"}
def require(actor,*roles):
    if actor["role"] not in roles: raise HTTPException(403,"Insufficient permissions")
