import streamlit as st
import json
import os
import re
import base64
from datetime import datetime
import pandas as pd
from crewai import LLM

st.set_page_config(
    page_title="The A.S.E.R.K.A.R. Framework",
    layout="wide",
    page_icon="🔺"
)

# --- DEFAULT CONFIGURATION ---
DEFAULT_CHANNELS = [
    {"name": "Supply Chain Brain", "url": "https://www.supplychainbrain.com/rss", "enabled": True},
    {"name": "Logistics Management", "url": "https://feeds.feedburner.com/logisticsmgmt/latest", "enabled": True},
    {"name": "Procure Insights", "url": "https://procureinsights.com/feed/", "enabled": True},
    {"name": "Wall Street Journal (Google News)", "url": "https://news.google.com/rss/search?q=wall+street+journal+supply+chain+logistics", "enabled": True},
    {"name": "FreightWaves", "url": "https://www.freightwaves.com/feed", "enabled": True},
    {"name": "The Loadstar", "url": "https://theloadstar.com/feed/", "enabled": True},
    {"name": "Supply Chain Dive", "url": "https://www.supplychaindive.com/feeds/news/", "enabled": True},
    {"name": "Railway Age", "url": "https://www.railwayage.com/feed/", "enabled": True},
    {"name": "RailFreight.com", "url": "https://www.railfreight.com/feed/", "enabled": True},
    {"name": "Railway-News", "url": "https://railway-news.com/feed/", "enabled": True},
]

DEFAULT_KEYWORDS = [
    "disruption", "shortage", "delay", "tariff", "strike", "climate",
    "weather", "geopolitics", "risk", "labor", "capacity", "hurricane",
    "war", "embargo", "cyberattack", "bottleneck",
    "packaged food", "fmcg", "food and beverage", "grocery", "cold chain",
    "perishable", "rail", "railway", "freight train", "locomotive",
    "road logistics", "trucking", "warehouse", "automation", "iot",
    "resilience", "mitigation", "single source", "regulatory",
    "artificial intelligence", "machine learning", "digital maturity",
    "visibility", "maritime", "ports", "containerization", "strategic sourcing"
]

# --- HEADER SECTION ---
def get_base64_image(image_path):
    if os.path.exists(image_path):
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    return None

logo_base64 = get_base64_image("logo1.png")
logo_html = f'<img src="data:image/png;base64,{logo_base64}" style="height: 65px; margin-right: 20px;">' if logo_base64 else ''

st.markdown(
    f"""
    <div style="display: flex; align-items: center; justify-content: center; margin-bottom: 25px;">
        {logo_html}
        <div style="display: flex; flex-direction: column; justify-content: center;">
            <h1 style="margin: 0; padding: 0; font-weight: 800; letter-spacing: 0.5px; line-height: 1.2;">
                The A.S.E.R.K.A.R. Framework
            </h1>
            <p style="color: #94A3B8; font-size: 15px; margin: 0; padding: 0; font-weight: 400; padding-top: 5px;">
                ( Anticipatory Supply-chain Engine for Risk, Knowledge, and Automated Resilience )
            </p>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)
st.divider()

# --- HELPER FUNCTIONS ---
def get_cycle_name(date_str):
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M")
        year = dt.year
        month = dt.month
        cycles = {
            1: "Jan-Feb", 2: "Jan-Feb", 3: "Mar-Apr", 4: "Mar-Apr",
            5: "May-Jun", 6: "May-Jun", 7: "Jul-Aug", 8: "Jul-Aug",
            9: "Sep-Oct", 10: "Sep-Oct", 11: "Nov-Dec", 12: "Nov-Dec"
        }
        return f"{cycles[month]} {year}"
    except ValueError:
        return "Unknown Cycle"

def load_ui_config(cfg_path):
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r") as f:
                cfg = json.load(f)
            if "channels" not in cfg and "rss_urls" in cfg:
                cfg["channels"] = [
                    {"name": f"Channel {i+1}", "url": url, "enabled": True}
                    for i, url in enumerate(cfg["rss_urls"])
                ]
            if "channels" not in cfg:
                cfg["channels"] = DEFAULT_CHANNELS.copy()
            if "target_keywords" not in cfg:
                cfg["target_keywords"] = DEFAULT_KEYWORDS.copy()
            return cfg
        except json.JSONDecodeError:
            pass
    return {
        "channels": [ch.copy() for ch in DEFAULT_CHANNELS],
        "target_keywords": DEFAULT_KEYWORDS.copy()
    }

def save_ui_config(cfg_path, cfg):
    os.makedirs("data", exist_ok=True)
    with open(cfg_path, "w") as f:
        json.dump(cfg, f, indent=4)

def get_gemini_api_key():
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY")

def extract_wargame_text(wargame_data):
    if isinstance(wargame_data, str):
        return wargame_data
    elif isinstance(wargame_data, dict):
        if "error" in wargame_data:
            return ""
        parts = [
            wargame_data.get("table", ""),
            wargame_data.get("references", "")
        ]
        return "\n".join(parts)
    return ""

def highlight_term(text, query):
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    return pattern.sub(lambda m: f"**:orange[{m.group(0)}]**", text)

json_path = "data/intelligence.json"
cfg_path = "data/config.json"

# Initialize session state for config management
if "ui_config" not in st.session_state:
    st.session_state.ui_config = load_ui_config(cfg_path)

if os.path.exists(json_path):
    try:
        with open(json_path, "r") as f:
            data = json.load(f)

        if data and isinstance(data, list):
            cycles_dict = {}
            for report in data:
                cycle = get_cycle_name(report.get("date_collected", ""))
                if cycle not in cycles_dict:
                    cycles_dict[cycle] = []
                cycles_dict[cycle].append(report)

            available_cycles = list(cycles_dict.keys())

            col1, col2 = st.columns([1, 3])
            with col1:
                selected_cycle = st.selectbox("Select Analysis Cycle:", available_cycles)

            st.write(f"### Intelligence for {selected_cycle}")
            st.write("")

            tab_archive, tab_wargame, tab_search, tab_settings = st.tabs([
                "🌐 Disruption Archive",
                "⚔️ War Game Simulator",
                "🔍 Search & Query",
                "⚙️ Feed & Filter Settings"
            ])

            # --- TAB 1: DISRUPTION ARCHIVE ---
            with tab_archive:
                st.markdown("#### Macro-level intelligence tracking critical disruption vectors.")
                for report in cycles_dict[selected_cycle]:
                    st.caption(f"**Synthesis Generated:** {report.get('date_collected')} | **Articles Analyzed:** {report.get('articles_analyzed', 'N/A')}")
                    with st.container(border=True):
                        safe_report = report.get("master_report", "Report empty.").replace("$", "USD ")
                        st.markdown(safe_report)
                    st.write("")

            # --- TAB 2: WAR GAME SIMULATOR ---
            with tab_wargame:
                st.markdown("#### Strategic Impact Forecasting & Scenario Analysis")
                for report in cycles_dict[selected_cycle]:
                    st.caption(f"**Scenario Generated:** {report.get('date_collected')}")
                    with st.container(border=True):
                        wargame_data = report.get("wargame_scenario", "No War Game Scenario generated for this cycle yet.")

                        if isinstance(wargame_data, str):
                            st.markdown(wargame_data.replace("$", "USD "))
                        elif isinstance(wargame_data, dict):
                            if "error" in wargame_data:
                                st.error(wargame_data["error"])
                            else:
                                st.markdown("### 📋 Executive Scenario Table")
                                safe_table = wargame_data.get("table", "").replace("$", "USD ")
                                st.markdown(safe_table)

                                col_visual1, col_visual2 = st.columns([1, 1])
                                with col_visual1:
                                    st.markdown("### 🗺️ Global Disruption Map")
                                    coords = wargame_data.get("coordinates", [])
                                    if coords:
                                        df = pd.DataFrame(coords)
                                        if not df.empty and "lat" in df.columns and "lon" in df.columns:
                                            st.map(df, size=20)
                                        else:
                                            st.info("No geospatial data triggered this cycle.")
                                    else:
                                        st.info("No geospatial data triggered this cycle.")

                                with col_visual2:
                                    st.markdown("### 🔀 Supply Chain Flowchart")
                                    mermaid_code = wargame_data.get("mermaid", "")
                                    if mermaid_code:
                                        st.mermaid_chart(mermaid_code)
                                    else:
                                        st.info("No routing flowchart triggered this cycle.")

                                st.divider()
                                st.markdown("### 📚 References")
                                st.markdown(wargame_data.get("references", ""))
                    st.write("")

            # --- TAB 3: SEARCH & QUERY ---
            with tab_search:
                st.markdown("#### Search & Query Intelligence Archive")
                st.caption("Instantly pull matching lines by keyword or ask AI to synthesize insights across archived cycles.")

                # Section A: Instant Keyword Search
                st.subheader("1. Instant Keyword Search")
                s_col1, s_col2, s_col3 = st.columns([2, 1, 1])
                with s_col1:
                    kw_query = st.text_input(
                        "Search keyword or phrase:",
                        placeholder="e.g., Hormuz, cold chain, drayage, rail, tariffs..."
                    )
                with s_col2:
                    scope_cycle = st.selectbox("Cycle Scope:", ["All Cycles"] + available_cycles)
                with s_col3:
                    scope_section = st.selectbox("Section:", ["Both", "Disruption Archive", "War Game Simulator"])

                if kw_query.strip():
                    target_reports = data if scope_cycle == "All Cycles" else cycles_dict[scope_cycle]
                    match_count = 0

                    for rep in target_reports:
                        rep_date = rep.get("date_collected", "Unknown Date")
                        matched_lines = []

                        if scope_section in ("Both", "Disruption Archive"):
                            master_txt = rep.get("master_report", "").replace("$", "USD ")
                            for line in master_txt.splitlines():
                                if kw_query.lower() in line.lower() and line.strip():
                                    matched_lines.append(("Disruption Report", line.strip()))

                        if scope_section in ("Both", "War Game Simulator"):
                            wg_txt = extract_wargame_text(rep.get("wargame_scenario", "")).replace("$", "USD ")
                            for line in wg_txt.splitlines():
                                if kw_query.lower() in line.lower() and line.strip():
                                    matched_lines.append(("War Game", line.strip()))

                        if matched_lines:
                            match_count += len(matched_lines)
                            with st.expander(f"📅 {rep_date} — {len(matched_lines)} match(es)", expanded=True):
                                for sec_label, line in matched_lines:
                                    st.markdown(f"**[{sec_label}]** {highlight_term(line, kw_query)}")

                    if match_count == 0:
                        st.info(f"No matches found for '{kw_query}' in the selected scope.")

                st.divider()

                # Section B: AI Natural-Language Query
                st.subheader("2. Ask AI (Natural-Language Archive Query)")
                ai_question = st.text_input(
                    "Ask a question across your archived intelligence:",
                    placeholder="e.g., Summarize all cold chain risks and mitigation strategies reported so far."
                )
                ai_scope = st.radio(
                    "AI Context Scope:",
                    ["Selected Cycle Only", "Latest 5 Reports (Cross-Cycle)"],
                    horizontal=True
                )

                if st.button("Ask A.S.E.R.K.A.R. AI", type="primary"):
                    if not ai_question.strip():
                        st.warning("Please enter a question first.")
                    else:
                        api_key = get_gemini_api_key()
                        if not api_key:
                            st.error("GEMINI_API_KEY not found. Add `GEMINI_API_KEY = \"your-key\"` in Streamlit Cloud → App Settings → Secrets to enable AI Query.")
                        else:
                            with st.spinner("Analyzing intelligence archive..."):
                                context_reports = cycles_dict[selected_cycle] if ai_scope == "Selected Cycle Only" else data[:5]
                                context_blocks = []
                                for rep in context_reports:
                                    rep_date = rep.get("date_collected", "Unknown")
                                    master_txt = rep.get("master_report", "")
                                    wg_txt = extract_wargame_text(rep.get("wargame_scenario", ""))
                                    context_blocks.append(f"=== REPORT DATE: {rep_date} ===\n[DISRUPTION REPORT]\n{master_txt}\n\n[WAR GAME SCENARIO]\n{wg_txt}")

                                full_context = "\n\n".join(context_blocks)
                                query_prompt = f"""
                                You are the analytical assistant for the A.S.E.R.K.A.R. Supply Chain Intelligence Framework.
                                Answer the user's question strictly using the archived reports provided below.
                                Cite the exact report date and original news source whenever referencing a fact.
                                If the archive does not contain the requested information, state that clearly.

                                USER QUESTION:
                                {ai_question}

                                ARCHIVED INTELLIGENCE:
                                {full_context}
                                """
                                try:
                                    llm = LLM(model="gemini/gemini-3.6-flash", api_key=api_key)
                                    answer = llm.call([{"role": "user", "content": query_prompt}])
                                    with st.container(border=True):
                                        st.markdown(str(answer).replace("$", "USD "))
                                except Exception as e:
                                    st.error(f"AI Query failed (API may be temporarily busy): {str(e)}")

            # --- TAB 4: FEED & FILTER SETTINGS ---
            with tab_settings:
                st.markdown("#### Channel Controls & Keyword Management")
                st.caption("Toggle individual news sources on or off, add new RSS feeds, and adjust tracking keywords.")

                cfg = st.session_state.ui_config
                channels = cfg.get("channels", [])

                st.subheader("📡 Monitored News Channels")
                active_count = sum(1 for ch in channels if ch.get("enabled", True))
                st.caption(f"**{active_count} of {len(channels)} channels currently enabled**")

                updated_channels = []
                indices_to_delete = set()

                for idx, ch in enumerate(channels):
                    c_toggle, c_url, c_del = st.columns([2, 4, 0.7])
                    with c_toggle:
                        is_on = st.toggle(
                            ch.get("name", f"Channel {idx+1}"),
                            value=ch.get("enabled", True),
                            key=f"ch_toggle_{idx}"
                        )
                    with c_url:
                        st.caption(ch.get("url", ""))
                    with c_del:
                        if st.button("🗑️", key=f"ch_del_{idx}", help="Remove this channel"):
                            indices_to_delete.add(idx)

                    updated_channels.append({
                        "name": ch.get("name", f"Channel {idx+1}"),
                        "url": ch.get("url", ""),
                        "enabled": is_on
                    })

                if indices_to_delete:
                    st.session_state.ui_config["channels"] = [
                        ch for i, ch in enumerate(updated_channels) if i not in indices_to_delete
                    ]
                    save_ui_config(cfg_path, st.session_state.ui_config)
                    st.rerun()

                # Add New Channel Form
                with st.expander("➕ Add a New News Channel"):
                    new_name = st.text_input("Source Name", placeholder="e.g., Reuters Supply Chain")
                    new_url = st.text_input("RSS Feed URL", placeholder="https://...")
                    if st.button("Add Channel"):
                        if new_name.strip() and new_url.strip():
                            updated_channels.append({
                                "name": new_name.strip(),
                                "url": new_url.strip(),
                                "enabled": True
                            })
                            st.session_state.ui_config["channels"] = updated_channels
                            save_ui_config(cfg_path, st.session_state.ui_config)
                            st.success(f"Added '{new_name.strip()}'!")
                            st.rerun()
                        else:
                            st.warning("Please provide both a Source Name and an RSS Feed URL.")

                st.divider()

                # Filter Keywords
                st.subheader("🏷️ Filter Keywords")
                current_kw_str = ", ".join(cfg.get("target_keywords", []))
                updated_kw = st.text_area(
                    "Keywords (comma-separated):",
                    value=current_kw_str,
                    height=150
                )

                btn_col1, btn_col2 = st.columns([1, 1])
                with btn_col1:
                    if st.button("💾 Save Configuration", type="primary"):
                        parsed_kw = [k.strip().lower() for k in updated_kw.split(",") if k.strip()]
                        st.session_state.ui_config = {
                            "channels": updated_channels,
                            "target_keywords": parsed_kw
                        }
                        save_ui_config(cfg_path, st.session_state.ui_config)
                        st.success("Configuration saved! Active channels and keywords are updated.")

                with btn_col2:
                    cfg_json_str = json.dumps({
                        "channels": updated_channels,
                        "target_keywords": [k.strip().lower() for k in updated_kw.split(",") if k.strip()]
                    }, indent=4)
                    st.download_button(
                        label="⬇️ Download config.json (for GitHub sync)",
                        data=cfg_json_str,
                        file_name="config.json",
                        mime="application/json"
                    )

        else:
            st.info("Awaiting next automated collection cycle to generate reports.")

    except json.JSONDecodeError:
        st.error("Intelligence database is corrupted or empty.")
else:
    st.warning("Intelligence database not found. Please run the collector script.")
