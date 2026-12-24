"""OSFI PC2 Analyst (unofficial). Adapted from ai_data_analyst in awesome-llm-apps, see NOTICE."""
import os
import re

import anthropic
import pandas as pd
import streamlit as st

from osfi_pc2.agent import ask
from osfi_pc2.config import DB_PATH, DEFAULT_MODEL, PRICES, ROW_CAP
from osfi_pc2.query import connect

NAMES = {"claude-haiku-5-5": "Haiku 5.5 (lowest cost)", "claude-sonnet-5-6": "Sonnet 5.6", "claude-opus-5-6": "Opus 5.6"}

st.set_page_config(page_title="OSFI PC2 Analyst (unofficial)", page_icon="📊")
st.title("OSFI PC2 Analyst")
st.caption("Unofficial. Public OSFI data: PC2 page 40.08, Summary of investments, Q2 and Q3 2026. Not affiliated with OSFI.")

if not DB_PATH.exists():
    st.error("The data isn't loaded yet. Run this first, then refresh the page:")
    st.code('python -m osfi_pc2.load "path to the PC2 Q2_Q3 CSV"', language="powershell")
    st.stop()

with st.sidebar:
    models = list(PRICES)
    model = st.selectbox("Claude model", models, index=models.index(DEFAULT_MODEL), format_func=NAMES.get)
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        st.success("Using the API key set on this computer.")
    else:
        key = st.text_input("Anthropic API key", type="password", help="Kept in memory for this session only. Never saved.")
    st.caption("Questions are billed to your Anthropic account.")

with st.form("ask"):
    question = st.text_area("Your question", placeholder="Which five Canadian insurers had the largest total investments in Q3 2026?")
    go = st.form_submit_button("Ask")

if go and not question.strip():
    st.warning("Please enter a question.")
elif go and not key:
    st.warning("Please enter your Anthropic API key in the sidebar.")
elif go:
    st.session_state.pop("answer", None)
    con = connect()
    try:
        with st.spinner("Querying the data..."):
            st.session_state.answer = ask(anthropic.Anthropic(api_key=key), con, question.strip(), model)
    except anthropic.AuthenticationError:
        st.error("Anthropic rejected the API key. Check it and try again.")
    except anthropic.RateLimitError:
        st.error("Anthropic's rate limit was reached. Wait a minute and try again.")
    except anthropic.APIStatusError as e:
        st.error(f"Anthropic returned an error ({e.status_code}): {e.message}")
    except anthropic.APIConnectionError:
        st.error("Could not reach Anthropic. Check your internet connection.")
    finally:
        con.close()

a = st.session_state.get("answer")
if a:
    st.subheader(a.question)
    if a.problem:
        st.warning(a.problem)
    if a.unsupported:
        st.warning("Check these figures. No query below returned them: " + ", ".join(a.unsupported).replace("$", "\\$"))
    # Escape $ so Streamlit doesn't read dollar amounts as maths
    st.markdown(re.sub(r"\\?\$", r"\\$", a.text))
    st.subheader("SQL used")
    if not a.queries:
        st.write("No SQL was run.")
    for i, q in enumerate(a.queries, 1):
        st.code(q.sql, language="sql")
        if q.error:
            st.error(f"Query {i} failed: {q.error}")
            continue
        if q.warning:
            st.warning(q.warning)
        st.dataframe(pd.DataFrame(q.rows, columns=q.columns), hide_index=True)
        if q.truncated:
            st.info(f"Only the first {ROW_CAP} rows are shown.")
    st.caption(f"{NAMES[a.model]} | {a.seconds:.1f} s | about US${a.cost_usd:.4f} | values in C$ thousands")
