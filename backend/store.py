import os, json, uuid, math
from datetime import datetime, timezone
from sqlalchemy import create_engine, text, String, Integer, JSON, select, update
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from sqlalchemy.pool import StaticPool
from engine import embed, embedding_model, HASH, sanitize, INJECTION
def now(): return datetime.now(timezone.utc).isoformat()
def url():
    u=os.getenv("DATABASE_URL","sqlite:///./resolveai.db")
    if u.startswith("postgres://"): u="postgresql+psycopg://"+u[len("postgres://"):]
    elif u.startswith("postgresql://"): u="postgresql+psycopg://"+u[len("postgresql://"):]
    return u
URL=url()
POSTGRES=URL.startswith("postgresql")
options={"pool_pre_ping":True}
if URL.startswith("sqlite"): options["connect_args"]={"check_same_thread":False}
if URL=="sqlite://": options["poolclass"]=StaticPool
if POSTGRES: options.update(pool_size=3,max_overflow=1,connect_args={"connect_timeout":8,"prepare_threshold":None})
db=create_engine(URL,**options)
class Base(DeclarativeBase): pass
class Ticket(Base):
    __tablename__="resolve_tickets"
    id:Mapped[str]=mapped_column(String(36),primary_key=True)
    owner:Mapped[str]=mapped_column(String(128),index=True)
    version:Mapped[int]=mapped_column(Integer,default=1)
    payload:Mapped[dict]=mapped_column(JSON)
class Knowledge(Base):
    __tablename__="resolve_knowledge"
    id:Mapped[str]=mapped_column(String(64),primary_key=True)
    title:Mapped[str]=mapped_column(String(200))
    content:Mapped[str]
    status:Mapped[str]=mapped_column(String(20))
    embedding_model:Mapped[str|None]=mapped_column(String(200),nullable=True)
def initialize():
    if POSTGRES:
        with db.connect() as c: c.execute(text("select 1 from resolve_tickets limit 1")); c.execute(text("select embedding from resolve_knowledge limit 1"))
    else: Base.metadata.create_all(db)
def permitted(row,actor): return row.owner==actor["id"] or actor["role"] in ("analyst","admin")
def create_ticket(actor,payload,idempotency):
    id=str(uuid.uuid5(uuid.NAMESPACE_URL,actor["id"]+":"+idempotency))
    with Session(db) as s:
        old=s.get(Ticket,id)
        if old: return old.payload
        p={"id":id,"owner":actor["id"],"created_at":now(),"updated_at":now(),"status":"submitted","history":[],"runs":[],**payload}
        s.add(Ticket(id=id,owner=actor["id"],version=1,payload=p))
        try: s.commit()
        except Exception:
            s.rollback(); old=s.get(Ticket,id)
            if old: return old.payload
            raise
        return p
def get_ticket(id,actor):
    with Session(db) as s:
        r=s.get(Ticket,id)
        if not r or not permitted(r,actor): return None
        return r.payload,r.version
def list_tickets(actor):
    with Session(db) as s:
        q=select(Ticket)
        if actor["role"]=="employee": q=q.where(Ticket.owner==actor["id"])
        return sorted([r.payload for r in s.scalars(q.limit(500))],key=lambda x:x["created_at"],reverse=True)
def change(id,actor,expected,patch):
    with Session(db) as s:
        row=s.get(Ticket,id)
        if not row or not permitted(row,actor) or row.version!=expected: return None
        p={**row.payload,**patch,"updated_at":now()}
        res=s.execute(update(Ticket).where(Ticket.id==id,Ticket.version==expected).values(payload=p,version=expected+1))
        if res.rowcount!=1: s.rollback(); return None
        s.commit(); return p
def knowledge_list(include_drafts=False):
    with Session(db) as s:
        q=select(Knowledge)
        if not include_drafts: q=q.where(Knowledge.status=="approved")
        return [{"id":r.id,"title":r.title,"content":r.content,"status":r.status,"embedding_model":r.embedding_model} for r in s.scalars(q.limit(200))]
def add_knowledge(title,content):
    content=sanitize(content)
    if INJECTION.search(content): raise ValueError("Suspicious content")
    id="DOC-"+uuid.uuid4().hex
    with Session(db) as s:
        s.add(Knowledge(id=id,title=title,content=content,status="draft",embedding_model=None)); s.commit()
    return id
def approve_knowledge(id,semantic=False):
    with Session(db) as s:
        r=s.get(Knowledge,id)
        if not r: return False
        r.status="approved"
        if POSTGRES:
            model=embedding_model() if semantic else "hash-v1"
            v=embed(r.content,semantic)
            literal="["+",".join(map(str,v))+"]"
            s.execute(text("update resolve_knowledge set embedding=cast(:v as extensions.vector),embedding_model=:m where id=:id"),{"v":literal,"m":model,"id":id})
        s.commit(); return True
def search_knowledge(query,semantic=False):
    if POSTGRES:
        model=embedding_model() if semantic else "hash-v1"
        v=embed(query,semantic); literal="["+",".join(map(str,v))+"]"
        with db.connect() as c:
            rows=c.execute(text("select id,title,content,1-(embedding OPERATOR(extensions.<=>) cast(:v as extensions.vector)) as score from resolve_knowledge where status='approved' and embedding_model=:m and embedding is not null order by embedding OPERATOR(extensions.<=>) cast(:v as extensions.vector) limit 3"),{"v":literal,"m":model}).mappings()
            return [{"id":r["id"],"title":r["title"],"excerpt":r["content"][:1000],"score":float(r["score"]),"method":model,"steps":[]} for r in rows if r["score"] is not None and math.isfinite(r["score"]) and r["score"]>=(0.50 if semantic else 0.20)]
    docs=knowledge_list()
    if not docs: return []
    scores=(HASH.transform([d["content"] for d in docs]) @ HASH.transform([query]).T).toarray().ravel()
    return sorted([{"id":d["id"],"title":d["title"],"excerpt":d["content"][:1000],"score":float(v),"method":"lexical","steps":[]} for d,v in zip(docs,scores) if v>=0.20],key=lambda x:x["score"],reverse=True)[:3]
