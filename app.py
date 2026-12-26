"""OSFI PC2 Analyst (unofficial). Adapted from ai_data_analyst in awesome-llm-apps, see NOTICE."""
import os
import re
from contextlib import closing

import anthropic
import pandas as pd
import streamlit as st

from osfi_pc2.agent import ask
from osfi_pc2.browse import (HIGH_IS_FIRST, balance_by_quarter, balance_choices, by_quarter, choices, compare_choices, compare_insurers,
                             earlier_names, income_by_quarter, measures, ratios_by_quarter)
from osfi_pc2.config import DEFAULT_MODEL, FREE_MAX_LENGTH, FREE_PER_DAY, FREE_PER_VISIT, PRICES, ROW_CAP, data_path, is_web
from osfi_pc2.dictionary import IBC_PAPER, PERIODS, RATIOS
from osfi_pc2.examples import load_examples, open_example
from osfi_pc2.query import connect, for_reader
from osfi_pc2.quota import left_today, take_one

NAMES = {"claude-haiku-5-5": "Haiku 5.5 (lowest cost)", "claude-sonnet-5-6": "Sonnet 5.6", "claude-opus-5-6": "Opus 5.6"}

st.set_page_config(page_title="OSFI PC2 Analyst (unofficial)", page_icon="📊", layout="wide")
st.title("OSFI PC2 Analyst")
st.caption("Unofficial. Public OSFI data from return PC2, Q1 2023 to Q3 2026: investments (page 40.08), and balance sheets "
           "and income statements of Canadian insurers (pages 92.10 to 92.42), with ratios worked out from them. Not affiliated with OSFI. "
           "Contains information licensed under the [Open Government Licence - Canada](https://open.canada.ca/en/open-government-licence-canada).")


def is_current():
    """False for a missing database, or one built before the app covered ratios."""
    if not data_path().exists():
        return False
    with closing(connect()) as con:
        return bool(con.execute("SELECT count(*) FROM information_schema.tables WHERE table_name = 'company_ratios'").fetchone()[0])


if not is_current():
    st.error("The data isn't loaded yet, or is from an older version. Run this first, then refresh the page:")
    st.code("python -m osfi_pc2.fetch", language="powershell")
    st.write("It downloads OSFI's file (about 1.2 GB) and loads it. If you already have the CSV, this is quicker:")
    st.code('python -m osfi_pc2.load --force "path to the full PC2 CSV"', language="powershell")
    st.stop()


def demo_key():
    """The owner's key for a few free questions a day, from the web server's secrets. None anywhere else."""
    if not is_web():
        return None
    try:
        return str(st.secrets.get("DEMO_API_KEY") or "").strip() or None
    except FileNotFoundError:       # no secrets are set
        return None


free_key = demo_key()

with st.sidebar:
    models = list(PRICES)
    model = st.selectbox("Claude model", models, index=models.index(DEFAULT_MODEL), format_func=NAMES.get)
    key = None if is_web() else os.environ.get("ANTHROPIC_API_KEY")     # a key on the web server would let visitors spend its owner's money
    if key:
        st.success("Using the API key set on this computer.")
    else:
        key = st.text_input("Anthropic API key", type="password", help="Kept in memory for this session only. Never saved.")
    st.caption("Questions asked with your key are billed to your Anthropic account." if free_key else "Questions are billed to your Anthropic account.")
    if is_web():
        st.caption(("A few questions a day need no key, and always use Haiku 5.5. With your own key you can ask more and choose the model. " if free_key else "Only your own questions need a key. ") + "The ready-made answers and the two tables are free. Your key passes through this app's server to reach Anthropic, "
                   "so if you'd rather not enter it here, [run the app on your own computer](https://github.com/anuupjp/osfi-pc2-analyst).")

# On a phone a full-width name column would hide the figures beside it. Tap a cell to see the whole name.
phone = "Mobi" in (st.context.headers.get("User-Agent") or "")
names_column = st.column_config.TextColumn(pinned=True, width=150 if phone else None)

ask_tab, table_tab, compare_tab = st.tabs(["Ask a question", "All quarters table", "Compare insurers"])

with table_tab:
    st.write("Every line for one company or the whole industry, by quarter. This doesn't use Claude, so it's free.")
    source = st.radio("Table", ["Investments", "Balance sheet", "Income statement", "Ratios"], horizontal=True, key="source")
    statement = source != "Investments"
    left, right = st.columns(2)
    # Opened and closed on each run, because an open connection would stop the data being reloaded
    with closing(connect()) as data:
        names = balance_choices(data) if statement else choices(data)
        entity = left.selectbox("Company or industry total", list(names), format_func=names.get, key="statement_entity" if statement else "entity")
        if source == "Income statement":
            amounts = {"quarter_only_thousands": "Each quarter alone", "year_to_date_thousands": "Year to date, as OSFI reports it"}
            amount = right.selectbox("Period", list(amounts), format_func=amounts.get, key="amount")
            table, file_name = income_by_quarter(data, entity, amount), f"pc2_income_{entity}_{amount.removesuffix('_thousands')}.csv"
        elif source == "Ratios":
            period = right.selectbox("Period", list(PERIODS), index=2, format_func=PERIODS.get, key="ratio_period")
            table, cautions = ratios_by_quarter(data, entity, period)
            file_name = f"pc2_ratios_{entity}_{period.replace(' ', '_')}.csv"
        elif statement:
            table, file_name = balance_by_quarter(data, entity), f"pc2_balance_sheet_{entity}.csv"
        else:
            columns = measures(data, entity)
            column = right.selectbox("Amount", list(columns), format_func=lambda c: columns[c].split(", columns")[0], key="column")
            table, file_name = by_quarter(data, entity, column), f"pc2_investments_{entity}_column_{column}.csv"
        old = earlier_names(data, entity)
    quarters = [c for c in table.columns if c[0] == "Q"]
    if source == "Ratios":
        st.caption("Percent. Worked out by this app from the balance sheet and income statement, not published by OSFI. The insurance ratios follow the "
                   f"[Insurance Bureau of Canada's 2025 proposal]({IBC_PAPER}). Below 100% is a profit on that measure. They usually differ from the "
                   "ratios insurers publish. Yield and return on equity need five quarter-end balances, so they start in Q1 2024 and only cover four quarters.")
    else:
        st.caption("C$ thousands. None means nothing was reported, which isn't the same as zero. "
                   + ("Canadian insurers only. Each insurer is shown on its own, without consolidating its subsidiaries, so its investments "
                      "can differ from the Investments table." if statement else
                      "Memo lines are already included in the lines above, so don't add them. "
                      "Federal government bonds may include those of other OECD countries."))
    if source == "Income statement":
        st.caption("Each quarter alone is worked out by this app: the year to date less the quarter before. None can also mean there was no "
                   "earlier filing to subtract. The type says whether a line is added to or subtracted from its total.")
    st.dataframe(table, hide_index=True, height="content", alt=f"{source} of {names[entity]} by quarter",
                 column_config={"Ratio" if source == "Ratios" else "Line": names_column,
                                "Formula": st.column_config.TextColumn(width=120 if phone else None),
                                **{q: st.column_config.NumberColumn(format="%.1f%%" if source == "Ratios" else "localized") for q in quarters}})
    st.download_button("Download as CSV", table.to_csv(index=False).encode("utf-8-sig"),
                       file_name, "text/csv", on_click="ignore")
    if old:
        st.info("Earlier quarters were reported under: " + ", ".join(old))
    if statement and entity == "1000012":
        st.info("OSFI's total is the sum of the companies, so a subsidiary can be counted both on its own and inside its parent. "
                "TD and RBC insurers only appear from Q1 2024.")
    if source == "Ratios" and cautions:
        st.warning("Read these with care:\n\n" + "\n".join(f"- {why} ({which}: {when})".replace("$", "\\$") for why, which, when in cautions))
    if source == "Income statement" and entity in ("1000012", "27935", "27833"):
        st.warning("Q1 2024 has filing errors. TD Direct repeats Security National's figures and TD General repeats its revenue and insurance expenses, "
                   "which overstates OSFI's total. Q2 2024 alone is misstated the other way. The year to date from Q2 2024 on is fine.")
    if source == "Balance sheet" and entity in ("1000012", "27935", "27839", "27968"):
        st.warning("Q1 2024 has filing errors. TD Direct repeats Security National's figures, which overstates OSFI's total, "
                   "and Primmum's assets don't equal its liabilities and equity.")
    if not statement and entity == "1000012":
        st.info("Two breaks to know about: TD and RBC insurers only appear from Q1 2024, and in Q4 2025 OSFI's total falls "
                "while the companies' own figures rise. OSFI's file doesn't explain the second one.")

with compare_tab:
    st.write("Canadian insurers ranked side by side on one ratio. This doesn't use Claude, so it's free.")
    one, two, three = st.columns(3)
    ratio = one.selectbox("Ratio", list(RATIOS), index=list(RATIOS).index("Operating combined ratio"), key="compare_ratio")
    high_first = ratio in HIGH_IS_FIRST
    # Yield and return on equity exist for four quarters only
    spans = ["last four quarters"] if high_first else list(PERIODS)
    span = two.selectbox("Period", spans, index=len(spans) - 1, format_func=PERIODS.get, key="compare_period_four" if high_first else "compare_period")
    with closing(connect()) as data:
        ends, insurers = compare_choices(data, ratio, span)
        end = three.selectbox("Quarter", ends, key=f"compare_quarter_{high_first}_{span}")
        wide, narrow = st.columns([2, 1])
        picked = wide.multiselect("Insurers", list(insurers), format_func=insurers.get, placeholder="All insurers", key="compare_insurers")
        sizes = {0: "Any size", 100_000: "C$100 million or more", 500_000: "C$500 million or more", 1_000_000: "C$1 billion or more"}
        size = narrow.selectbox("Revenue in the period", list(sizes), index=1, format_func=sizes.get, key="compare_size",
                                disabled=bool(picked), help="Not used when you pick insurers.")
        peers, industry, hidden = compare_insurers(data, ratio, end, span, picked, size)
    first = "Highest first." if high_first else "Lowest first, because this ratio is a cost."
    st.caption(f"{ratio} = {RATIOS[ratio][2][0].lower() + RATIOS[ratio][2][1:]}. {first} Worked out by this app, not published by OSFI, so it can differ from an "
               "insurer's own figure. Each insurer is shown on its own, so a parent and its subsidiary can both appear.")
    if industry:
        now, before, why, why_before = industry
        change = None if before is None or why or why_before else f"{now - before:+.1f} points from a year earlier"
        st.metric("Canadian industry (OSFI total)", f"{now:.1f}%", change, delta_color="normal" if high_first else "inverse")
        if why:
            st.warning("Canadian industry: " + why)
    if peers.empty:
        st.info("No insurer matches. Try a smaller size or another quarter.")
    else:
        percent = st.column_config.NumberColumn(format="%.1f%%")
        money = st.column_config.NumberColumn(format="localized")
        amounts = [c for c in peers.columns if "C$" in c]
        st.dataframe(peers.drop(columns="company_id").fillna({"Warning": ""}).round(dict.fromkeys(amounts, 0)), hide_index=True, height="content" if len(peers) <= 20 else 740,
                     alt=f"{ratio} by insurer, {end}, {span}",
                     column_config={"Insurer": names_column, "Ratio": percent, "Year earlier": percent,
                                    "Change (points)": st.column_config.NumberColumn(format="%+.1f"),
                                    **dict.fromkeys(amounts, money)})
        st.download_button("Download as CSV", peers.to_csv(index=False).encode("utf-8-sig"), f"pc2_compare_{ratio}_{end}_{span}.csv".replace(" ", "_").lower(),
                           "text/csv", on_click="ignore", key="compare_download")
    notes = []
    if hidden:
        notes.append(f"{hidden} smaller insurers are hidden by the revenue filter.")
    missing = [insurers[i] for i in picked if i not in set(peers["company_id"])]
    if missing:
        notes.append("No figure for this quarter: " + ", ".join(missing) + ".")
    if peers["Warning"].notna().any():
        notes.append("Insurers with a warning are listed last and not ranked.")
    if peers["Change (points)"].isna().any():
        notes.append("None under change means there is no figure a year earlier, or one of the two has a warning.")
    if notes:
        st.info(" ".join(notes))
    flagged = peers[peers["Warning"].notna()]
    if len(flagged):
        st.warning("Not ranked:\n\n" + "\n".join(f"- {n}: {w}".replace("$", "\\$") for n, w in zip(flagged["Insurer"], flagged["Warning"])))

examples = load_examples()


def show_example():
    """Open the ready-made answer that was picked, or close it when the list is cleared."""
    st.session_state.pop("answer", None)
    if label := st.session_state.example:
        with closing(connect()) as con:
            st.session_state.answer = open_example(con, examples[label])


def close_example():
    st.session_state.example = None
    if getattr(st.session_state.get("answer"), "saved", ""):
        del st.session_state["answer"]


def free_left():
    """How many free questions this visitor can still ask."""
    return min(FREE_PER_VISIT - st.session_state.get("free_used", 0), left_today()) if free_key else 0


with ask_tab:
    if examples:
        st.selectbox("Ready-made answers, free and with no key needed", list(examples), index=None, placeholder=f"Pick one of {len(examples)} questions",
                     key="example", on_change=show_example, filter_mode=None)     # no filter, so phones don't open the keyboard
    under_examples = st.container()     # a ready-made answer opens here, in sight of the list on a phone
    with st.form("ask"):
        question = st.text_area("Your own question" if free_key else "Your own question, with your Anthropic API key", placeholder="Which five Canadian insurers had the largest total investments in Q3 2026?")
        go = st.form_submit_button("Ask", on_click=close_example)
    free_note = st.empty()

    if go and not question.strip():
        st.warning("Please enter a question.")
    elif go and not key and free_left() > 0 and len(question) > FREE_MAX_LENGTH:
        st.warning(f"Please keep a free question under {FREE_MAX_LENGTH} characters, or enter your own key in the sidebar.")
    elif go and not key and not (free_left() > 0 and take_one()):
        used_up = "" if not free_key else "Today's free questions are used up. " if left_today() == 0 else "You have used your free questions for this visit. "
        st.warning(used_up + "Please enter your Anthropic API key in the sidebar." + (" Or pick a ready-made answer above, which needs no key." if examples else ""))
    elif go:
        st.session_state.pop("answer", None)
        free = not key
        if free:        # counted before asking, and not given back after an error, so the limit always holds
            st.session_state.free_used = st.session_state.get("free_used", 0) + 1
        con = connect()
        try:
            with st.spinner("Querying the data..."):
                st.session_state.answer = ask(anthropic.Anthropic(api_key=free_key if free else key), con, question.strip(), DEFAULT_MODEL if free else model)
        except (anthropic.APIStatusError, anthropic.APIConnectionError) if free else ():      # the owner's account is no business of a visitor's
            st.error("Free questions aren't available right now. Please try again later, or enter your own key in the sidebar.")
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

    if free_key and not key:
        free_note.caption(f"Free questions left: {free_left()} of {FREE_PER_VISIT} for this visit. All visitors share {FREE_PER_DAY} a day. "
                          "They go to Anthropic through this app's account, so don't include personal information.")

    a = st.session_state.get("answer")
    if a:
        saved = getattr(a, "saved", "")
        with under_examples if saved else st.container():
            st.subheader(a.question)
            if saved:
                st.caption(f"Saved answer, written by {NAMES[a.model].split(' (')[0]} on {saved}, with its main figures checked against OSFI's file. The queries below ran again just now.")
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
                    if any(later.error is None for later in a.queries[i:]):
                        st.caption(f"Query {i} had a mistake, so nothing came back from it. Claude saw the error and carried on with the next query.")
                        with st.expander("Error details"):
                            st.text(q.error)
                    else:
                        st.error(f"Query {i} failed: {q.error}")
                    continue
                if q.warning:
                    text, small = for_reader(q, a.queries)
                    (st.caption if small else st.warning)(text.replace("$", "\\$"))
                st.dataframe(pd.DataFrame(q.rows, columns=q.columns), hide_index=True, alt=f"Result of query {i}")
                if q.truncated:
                    st.info(f"Only the first {ROW_CAP} rows are shown.")
            st.caption("Values in C$ thousands, ratios in percent" if saved else f"{NAMES[a.model]} | {a.seconds:.1f} s | about US${a.cost_usd:.4f} | values in C$ thousands")
