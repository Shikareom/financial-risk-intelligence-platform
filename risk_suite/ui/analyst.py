"""Second UI, using the same FastAPI endpoints and the same review history."""

import streamlit as st
import httpx

st.set_page_config(page_title="Financial Risk Intelligence Platform", layout="wide")


def api(route, body=None):
    try:
        with httpx.Client(
            base_url="http://127.0.0.1:8787", timeout=15, trust_env=False
        ) as c:
            r = (
                c.get(route)
                if body is None
                else c.post(route, json=body, headers={"X-Review": "local"})
            )
            if r.is_error:
                st.error(r.json().get("detail", "Check report format."))
                st.stop()
            return r.json()
    except httpx.HTTPError:
        st.error("Start python -m risk_suite serve --tools in the first terminal.")
        st.stop()


st.title("Financial Risk Intelligence Platform")
st.caption("FY2024 · Single analyst workspace")
options = {r["label"]: r["key"] for r in api("/api/reports")}
key = options[st.sidebar.selectbox("Report", list(options))]
st.sidebar.link_button("Open project tools", "http://127.0.0.1:8787")
path = "/api/reports/" + key
d = api(path)
s = d["summary"]
e = d["evidence"]
st.subheader(s["company"])
if d["example"]:
    st.info("Worked example. Select My report for your own files.")
overview, evidence, log, quality = st.tabs(
    ["Screen", "Evidence", "Decisions", "Operations"]
)
with overview:
    for col, x in zip(st.columns(5), s["metrics"]):
        col.metric(x["metric"], "—" if x["value"] is None else str(x["value"]))
        col.caption(x["status"])
    st.dataframe(s["metrics"], hide_index=True)
    st.caption("Anomaly model · " + d["anomaly_status"])
    st.bar_chart(
        {
            "Measure": [r["label"] for r in s["trend"]],
            "FY2023": [r["values"][0] for r in s["trend"]],
            "FY2024": [r["values"][1] for r in s["trend"]],
        },
        x="Measure",
        stack=False,
    )
    st.caption(s["currency"] + " · " + s["unit"])
with evidence:
    st.text(e["question"])
    st.info(e["reason"])
    for claim in e["claims"]:
        st.text(claim["text"])
        st.code(claim["quote"], language=None, wrap_lines=True)
        st.text(claim["id"] + " · " + claim["check"])
    for chunk in e["passages"]:
        with st.expander(chunk["id"] + " · " + chunk["location"]):
            st.text(chunk["text"])
            st.link_button("Open filing", chunk["source_url"])
    if e["status"] == "review":
        with st.form(d["revision"], clear_on_submit=True):
            decision = st.selectbox(
                "Decision", ["uncertain", "supported", "needs_work"]
            )
            note = st.text_area("Evidence and reasoning", max_chars=1500)
            if st.form_submit_button("Save review"):
                if note.strip():
                    api(
                        path + "/reviews",
                        dict(decision=decision, note=note, revision=d["revision"]),
                    )
                    st.rerun()
                else:
                    st.warning("Provide a reason.")
with log:
    if d["history"]:
        st.dataframe(d["history"], hide_index=True)
    else:
        st.caption("No decisions recorded for this revision.")
with quality:
    st.json(api("/api/operations"))
    st.json(api("/api/evaluation"), expanded=False)
