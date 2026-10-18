"""Minimal demo UI for the Contract Intelligence API.

    uv sync --group demo
    uv run streamlit run frontend/app.py

Talks to the running API over HTTP only (GET /health, POST /ask); it imports nothing from
contract_intel, so it cannot change any result. The API address comes from
CONTRACT_INTEL_API (default http://localhost:8000). Contract lists show the 20 dev contracts
only; example questions are from the dev gold set (frontend/examples.json).
"""

from __future__ import annotations

import html
import os
from pathlib import Path
from typing import Any

import httpx
import streamlit as st
from helpers import (
    MODES,
    build_payload,
    citation_rows,
    closest_rows,
    dev_contracts,
    footer_text,
    load_examples,
    portfolio_rows,
    status_badge,
)

API = os.environ.get("CONTRACT_INTEL_API", "http://localhost:8000")
ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = dev_contracts(ROOT / "data" / "manifest.csv")
TITLES = dict(CONTRACTS)
EXAMPLES = load_examples(Path(__file__).with_name("examples.json"))


@st.cache_data(ttl=30)
def health() -> dict[str, Any]:
    try:
        r = httpx.get(f"{API}/health", timeout=5)
        r.raise_for_status()
        data: dict[str, Any] = r.json()
        return data
    except httpx.HTTPError as err:
        return {"status": "unreachable", "error": str(err)}


def ask(payload: dict[str, Any]) -> dict[str, Any]:
    r = httpx.post(f"{API}/ask", json=payload, timeout=180)
    if r.status_code != 200:
        raise RuntimeError(f"API {r.status_code}: {r.json().get('detail', r.text)}")
    data: dict[str, Any] = r.json()
    return data


def label(cid: str) -> str:
    return f"{cid} · {TITLES.get(cid, '')}"


def mark(text: str) -> str:
    return f"<mark>{html.escape(text)}</mark>"


st.set_page_config(page_title="Contract Intelligence demo", layout="wide")

# Sidebar: API health and versions
with st.sidebar:
    st.header("API")
    h = health()
    st.write(f"Status: **{h.get('status')}**  \n{API}")
    if h.get("status") == "ok":
        v = h.get("versions") or {}
        models = v.get("models") or {}
        st.write(
            f"Index loaded: {h.get('index_loaded')} ({(h.get('index') or {}).get('chunks')} chunks)"
        )
        st.write(f"Register rows: {h.get('register_rows')}")
        st.caption(
            f"git {str(v.get('git_sha', ''))[:7]} · parser {v.get('parser_version')}  \n"
            f"generator {models.get('generator')}  \nembedding {models.get('embedding')}"
        )
    else:
        st.error(h.get("error") or "The API is not ready.")

st.title("Contract Intelligence")
st.caption("Answers cite the exact clause, or say the evidence is insufficient.")

mode = st.radio("Mode", list(MODES), format_func=MODES.__getitem__, horizontal=True, key="mode")
if st.session_state.get("last_mode") != mode:  # reset inputs when the mode changes
    st.session_state["last_mode"] = mode
    st.session_state["question"] = ""
    st.session_state.pop("response", None)

st.write("Examples (dev gold):")
cols = st.columns(3)
for i, ex in enumerate(EXAMPLES[mode]):
    if cols[i].button(ex["question"][:80], key=f"ex_{mode}_{i}", use_container_width=True):
        st.session_state["question"] = ex["question"]
        for slot, cid in zip(("c1", "c2"), ex["contract_ids"], strict=False):
            st.session_state[f"{mode}_{slot}"] = cid
        st.session_state.pop("response", None)

ids = [c for c, _ in CONTRACTS]
chosen: list[str] = []
if mode == "single":
    chosen = [st.selectbox("Contract", ids, format_func=label, key="single_c1")]
elif mode == "compare":
    a, b = st.columns(2)
    first = a.selectbox("First contract", ids, format_func=label, key="compare_c1")
    second = b.selectbox(
        "Second contract", [c for c in ids if c != first], format_func=label, key="compare_c2"
    )
    chosen = [first, second]

question = st.text_area("Question", key="question", height=80)
if st.button("Ask", type="primary", key="ask"):
    try:
        payload = build_payload(mode, question, chosen)
        with st.spinner("Retrieving and answering..."):
            st.session_state["response"] = ask(payload)
    except (ValueError, RuntimeError, httpx.HTTPError) as err:
        st.session_state.pop("response", None)
        st.error(str(err))

resp = st.session_state.get("response")
if resp:
    st.divider()
    text, color = status_badge(resp["status"])
    st.badge(text, color=color)
    if resp.get("abstained"):
        st.error(
            "The system abstained: the evidence it found does not answer this question."
            + (f" {resp['missing_information']}" if resp.get("missing_information") else "")
        )
        if resp.get("closest_clauses"):
            st.write("Closest clauses:")
            st.table(closest_rows(resp))
    else:
        st.subheader("Answer")
        st.write(resp["answer"])
        if resp.get("missing_information"):
            st.info(f"Missing: {resp['missing_information']}")

    rows = citation_rows(resp)
    if rows:
        st.subheader("Citations")
        for r in rows:
            st.markdown(
                f"**{html.escape(r['clause_id'])}** · {html.escape(r['heading'])}"
                f"<br>{mark(r['quote'])}",
                unsafe_allow_html=True,
            )

    if resp.get("route") == "portfolio":
        st.subheader("Register")
        p = resp.get("portfolio") or {}
        if p.get("template"):
            t = p["template"]
            st.caption(
                f"Query: {t['field']} {t['operator']} {t.get('value') or ''}"
                f" (split {p.get('split')})"
            )
        elif p.get("rejected_template"):
            st.caption(
                f"No query template fits: {', '.join(p['rejected_template'].get('reasons', []))}"
            )
        prow = portfolio_rows(resp)
        if prow:
            st.dataframe(prow, use_container_width=True, hide_index=True)

    st.divider()
    st.caption(footer_text(resp))
