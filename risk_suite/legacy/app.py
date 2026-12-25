"""Local, single-user report viewer. No external API calls or arbitrary path inputs."""
import hashlib
import json
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from typing import Literal

from .checks import screen, audit

BASE=Path(__file__).resolve().parent
OUT=BASE.parent/"outputs"
SAMPLE=BASE/"examples"
app=FastAPI(title="Financial Risk Intelligence Platform",version="1.0")
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["127.0.0.1","localhost","testserver"])

def inputs():
    options={"revenue":("Infosys · Revenue example","india",SAMPLE/"infosys.json",SAMPLE/"revenue.json"),
             "future":("Infosys · FY2035 example","india",SAMPLE/"infosys.json",SAMPLE/"future.json")}
    for market,company,key in [("india","Infosys","infosys"),("us","Apple","apple")]:
        path=OUT/(key+"_analysis.json")
        if path.is_file():
            options[market]=(company+" · My report",market,path,OUT/(market+"_rag.json"))
    return options

def load(path):
    if path.stat().st_size>12000000:
        raise ValueError("Report exceeds 12 MB.")
    return json.loads(path.read_text(encoding="utf-8-sig"))

def snapshot(key):
    if key not in inputs():
        raise HTTPException(404,"Report unavailable.")
    label,market,path,rag=inputs()[key]
    try:
        summary=screen(load(path),market)
    except (OSError,ValueError,TypeError):
        raise HTTPException(422,"Check the analysis file, issuer and FY2024 filing reference.") from None
    try:
        detail=audit(load(rag) if rag.is_file() else None,market)
    except (OSError,ValueError,TypeError):
        detail=audit(None,market)
        detail.update(status="blocked",reason="Could not read the saved RAG file.")
    data=dict(key=key,label=label,market=market,summary=summary,evidence=detail,
              example=path.parent==SAMPLE)
    data["revision"]=hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
    return data

def db():
    folder=OUT/"workbench"
    folder.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(folder/"reviews.sqlite3")
    c.execute("CREATE TABLE IF NOT EXISTS reviews (id INTEGER PRIMARY KEY, revision TEXT, decision TEXT, note TEXT, saved TEXT)")
    c.row_factory=sqlite3.Row
    return c

def history(revision):
    with closing(db()) as c:
        return [dict(row) for row in c.execute("SELECT decision,note,saved FROM reviews WHERE revision=? ORDER BY id DESC LIMIT 20",(revision,))]

@app.middleware("http")
async def headers(request:Request,call_next):
    resp=await call_next(request)
    resp.headers["Cache-Control"]="no-store"
    resp.headers["X-Content-Type-Options"]="nosniff"
    resp.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
    return resp

@app.get("/")
def home():
    return FileResponse(BASE/"index.html")

@app.get("/health")
def health():
    return {"status":"ok","mode":"local"}

@app.get("/api/reports")
def reports():
    return [{"key":k,"label":v[0]} for k,v in inputs().items()]

@app.get("/api/reports/{key}")
def view(key:str):
    start=time.perf_counter()
    data=snapshot(key)
    data["history"]=history(data["revision"])
    data["read_ms"]=round((time.perf_counter()-start)*1000,2)
    return data

class Decision(BaseModel):
    revision:str=Field(min_length=64,max_length=64)
    decision:Literal["supported","needs_work","uncertain"]
    note:str=Field(min_length=1,max_length=1500)

@app.post("/api/reports/{key}/reviews")
def review(key:str, body:Decision, request:Request):
    if request.headers.get("x-review")!="local" or request.headers.get("sec-fetch-site","same-origin") not in ("same-origin","none"):
        raise HTTPException(403,"Use the local review form.")
    current=snapshot(key)
    if body.revision!=current["revision"]:
        raise HTTPException(409,"Source changed. Refresh and read the new evidence.")
    if current["evidence"]["status"]!="review" or not body.note.strip():
        raise HTTPException(422,"Only matched citations with a review note can be recorded.")
    now=datetime.now(timezone.utc).isoformat(timespec="seconds")
    with closing(db()) as c:
        c.execute("INSERT INTO reviews (revision,decision,note,saved) VALUES (?,?,?,?)",
                  (body.revision,body.decision,body.note.strip(),now))
        c.commit()
    return history(body.revision)
