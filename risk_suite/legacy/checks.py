"""Deterministic FY2024 checks. A matching quote still needs a human reader."""
import math
import re
from urllib.parse import urlsplit

ISSUERS = {"india": ("Infosys Limited", "FY2024 Ind AS", "infosys.com"),
           "us": ("Apple Inc.", "0000320193-24-000123", "sec.gov")}
METRICS = ["Revenue Growth (%)", "Net Profit Margin (%)", "Debt-to-Assets Ratio (%)",
           "Current Ratio (x)", "Operating Cash Flow Growth (%)"]


def number(v):
    return type(v) in (float,int) and abs(v) < 1e40 and math.isfinite(v)


def identity(name):
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def screen(report, market):
    company, ref, _ = ISSUERS[market]
    if (not isinstance(report,dict) or report.get("market") != market
            or identity(report.get("company")) != identity(company)
            or report.get("source_reference") != ref
            or not isinstance(report.get("financials"),dict)
            or not isinstance(report["financials"].get("2024"),dict)):
        raise ValueError("The report does not match the expected FY2024 issuer and filing.")
    metrics = report.get("metrics") or {}
    findings = report.get("risk_findings") or {}
    if not isinstance(metrics,dict) or not isinstance(findings,dict):
        raise ValueError("Invalid analysis format.")
    rows=[]
    for key in METRICS:
        m,f=metrics.get(key),findings.get(key)
        m=m if isinstance(m,dict) else {}
        f=f if isinstance(f,dict) else {}
        value=m.get("value") if m.get("status")=="analyzed" and number(m.get("value")) else None
        status={"review":"review","not_flagged":"clear"}.get(f.get("status"),"unknown")
        if value is None or ("value" in f and (not number(f["value"]) or f["value"] != value)):
            status="unknown"
        rows.append(dict(metric=key,value=value,status=status,rule=str(f.get("rule") or "Rule unavailable")))
    trend=[]
    for key,label in [("revenue","Revenue"),("net_profit","Net profit"),("operating_cash_flow","Operating cash flow")]:
        values=[]
        for year in ("2023","2024"):
            data=report["financials"].get(year)
            v=data.get(key) if isinstance(data,dict) else None
            values.append(v if number(v) else None)
        trend.append(dict(label=label,values=values))
    return dict(company=company,ref=ref,metrics=rows,trend=trend,
                unit=str(report.get("unit") or "reported units"),currency=str(report.get("currency") or ""))


def safe_source(url,market):
    try:
        u=urlsplit(url)
        domain=ISSUERS[market][2]
        return (u.scheme=="https" and u.hostname is not None and not u.username and not u.password
                and (u.hostname==domain or u.hostname.endswith("."+domain)))
    except (ValueError,TypeError,AttributeError):
        return False


def audit(rag, market):
    def stop(status,reason):
        return dict(status=status,reason=reason,question=q,claims=[],passages=[],hits=0,total=0)
    q=""
    if rag is None:
        return stop("no_document","Add a saved RAG report to review evidence.")
    if not isinstance(rag,dict) or rag.get("market")!=market:
        return stop("blocked","Market mismatch or invalid report.")
    q=rag.get("question")
    if not isinstance(q,str) or not q.strip():
        q=""
        return stop("blocked","Missing question.")
    answer=rag.get("answer")
    result=answer.get("result") if isinstance(answer,dict) else None
    if isinstance(answer,dict) and answer.get("status") in {"failed","skipped"}:
        return stop("unavailable","The saved generation failed or was skipped.")
    if not isinstance(result,dict):
        return stop("unavailable","No structured answer in this report.")
    claims=result.get("claims")
    if result.get("status")=="insufficient_evidence" and claims==[]:
        return stop("abstained","The saved response made no claims. No evidence was inferred.")
    if result.get("status")!="answered" or not isinstance(claims,list) or not claims:
        return stop("blocked","Inconsistent answer status or claims.")
    if set(re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)",q))-{"2024"}:
        return stop("blocked","The question includes a year outside this FY2024 exercise.")
    evidence=rag.get("evidence")
    if not isinstance(evidence,list) or not evidence:
        return stop("blocked","Answer has no evidence.")
    index={}
    for chunk in evidence:
        if not isinstance(chunk,dict) or not all(isinstance(chunk.get(k),str) and chunk[k].strip()
                   for k in ("id","company","source_url","location","text")):
            return stop("blocked","Missing evidence fields.")
        key=chunk["id"]
        if (key in index or not key.startswith(market+"-") or chunk.get("market")!=market
                or chunk.get("year")!=2024 or identity(chunk["company"])!=identity(ISSUERS[market][0])
                or not safe_source(chunk["source_url"],market)):
            return stop("blocked","Check the issuer, year, source domain and unique passage IDs.")
        index[key]={k:chunk[k] for k in ("id","location","source_url","text")}
    checks=[]
    for claim in claims:
        if not isinstance(claim,dict) or not all(isinstance(claim.get(k),str) and claim[k].strip()
                                                for k in ("chunk_id","text","quote")):
            return stop("blocked","Malformed claim.")
        key,quote=claim["chunk_id"],claim["quote"]
        reason=("Unknown passage" if key not in index else "Quote length outside 15–240" if not 15<=len(quote)<=240
                else "Quote absent" if quote not in index[key]["text"] else "Exact match")
        checks.append(dict(text=claim["text"],quote=quote,id=key,check=reason))
    hits=sum(r["check"]=="Exact match" for r in checks)
    ok=hits==len(checks)
    return dict(status="review" if ok else "blocked",question=q,claims=checks,passages=list(index.values()),
                hits=hits,total=len(checks),reason="Check whether each quote supports the claim." if ok
                else "At least one citation failed. Do not rely on this answer.")
