"""Check the citation guard against known cases. This does not benchmark a language model."""
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import json
from .checks import audit


def cases():
    src=Path(__file__).parent/"examples"
    good=json.loads((src/"revenue.json").read_text(encoding="utf-8"))
    yield "Original revenue excerpt",good,"review"
    yield "No FY2035 claims",json.loads((src/"future.json").read_text()),"abstained"
    yield "No document",None,"no_document"
    for name,key,value in [
        ("Invented quote","quote","A fictional quote about a revenue guarantee."),
        ("Wrong passage","chunk_id","india-0166"),("Missing ID","chunk_id","india-9999"),
        ("Undersized quote","quote","Revenue"),
        ("Unsupported claim with genuine quote","text","The company earned all revenue from one customer.")]:
        d=deepcopy(good)
        d["answer"]["result"]["claims"][0][key]=value
        yield name,d,"review" if key=="text" else "blocked"
    for key,value in [("market","us"),("year",2022),("company","Other"),("location",""),
                      ("source_url","https://infosys.com.example.org/")]:
        d=deepcopy(good)
        d["evidence"][1][key]=value
        yield "Invalid "+key,d,"blocked"
    d=deepcopy(good)
    d["question"]="What was the FY2035 revenue?"
    yield "Forecast presented as historical",d,"blocked"
    d=deepcopy(good)
    d["evidence"].append(d["evidence"][0])
    yield "Duplicate chunk ID",d,"blocked"
    d=deepcopy(good)
    d["answer"]["result"]["status"]="insufficient_evidence"
    yield "Abstention with claims",d,"blocked"
    d=deepcopy(good)
    d["answer"]["status"]="failed"
    yield "Failed model response",d,"unavailable"


def run():
    results=[]
    for name,example,expected in cases():
        actual=audit(example,"india")["status"]
        results.append(dict(case=name,expected=expected,observed=actual,passed=expected==actual))
    return results


if __name__=="__main__":
    rows=run()
    passed=sum(row["passed"] for row in rows)
    root=Path(__file__).resolve().parents[1]/"outputs"/"workbench"
    root.mkdir(parents=True,exist_ok=True)
    path=root/datetime.now(timezone.utc).strftime("evaluation_%Y%m%d_%H%M%S_%f.json")
    path.write_text(json.dumps(rows,indent=2),encoding="utf-8")
    print(f"Guard behaviour: {passed}/{len(rows)} cases passed.")
    print("A real quote can accompany a false claim. Human review remains necessary.")
    print("Saved",path)
    raise SystemExit(0 if passed==len(rows) else 1)
