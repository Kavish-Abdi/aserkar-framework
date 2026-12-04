import streamlit as st
import json
import os
import re
import base64
from datetime import datetime
import pandas as pd
from crewai import LLM
from PIL import Image, ImageDraw, ImageFont

st.set_page_config(
    page_title="The A.S.E.R.K.A.R. Framework",
    layout="wide",
    page_icon="🔺"
)

# --- DIRECTORY CONFIG ---
os.makedirs("data", exist_ok=True)
os.makedirs("images", exist_ok=True)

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

# --- IMAGE ENCODER FOR THE TOP MAIN LOGO ---
def get_base64_image(image_path):
    if os.path.exists(image_path):
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    return None

logo_base64 = get_base64_image("logo1.png")
logo_html = f'<img src="data:image/png;base64,{logo_base64}" style="height: 65px; margin-right: 20px;">' if logo_base64 else ''

# --- TITLE BANNER ---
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

# --- UTILITIES ---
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

# --- PIL IMAGE GENERATION FOR NEWSLETTER ---
def draw_card(draw, x, y, w, h, title, text_lines, accent_color=(0, 255, 255)):
    # Draw border card
    draw.rectangle([x, y, x+w, y+h], outline=(30, 41, 59), width=2, fill=(15, 23, 42))
    draw.rectangle([x, y, x+15, y+25], fill=accent_color)
    draw.text((x+25, y+5), title.upper(), fill=accent_color, font=font_sub)
    
    offset_y = 35
    for line in text_lines:
        draw.text((x+15, y+offset_y), line, fill=(203, 213, 225), font=font_body)
        offset_y += 24

def generate_newsletter_image(masthead, date_sub, lead_signal, key_vectors, playbook):
    img_w, img_h = 800, 1100
    img = Image.new("RGB", (img_w, img_h), color=(11, 15, 26))
    draw = ImageDraw.Draw(img)
    
    # 1. Header Area
    draw.rectangle([0, 0, img_w, 100], fill=(15, 23, 42))
    # Red logo triangle
    draw.polygon([(25, 25), (45, 65), (5, 65)], fill=(220, 38, 38))
    draw.text((65, 18), masthead.upper(), fill=(255, 255, 255), font=font_head)
    draw.text((65, 55), "Global Supply Chain Intelligence", fill=(148, 163, 184), font=font_body)
    draw.text((img_w-175, 40), date_sub.upper(), fill=(255, 191, 0), font=font_body)
    draw.line([0, 100, img_w, 100], fill=(0, 255, 255), width=2)
    
    # 2. Lead Signal Block
    draw.rectangle([25, 125, img_w-25, 250], outline=(255, 191, 0), width=2, fill=(24, 25, 31))
    draw.rectangle([25, 125, 150, 150], fill=(255, 191, 0))
    draw.text((35, 130), "LEAD SIGNAL", fill=(0, 0, 0), font=font_sub)
    
    # Split text into lines
    lead_words = lead_signal.split()
    lead_lines = []
    current_line = ""
    for w in lead_words:
        if len(current_line + " " + w) > 48:
            lead_lines.append(current_line)
            current_line = w
        else:
            current_line = current_line + " " + w if current_line else w
    if current_line:
        lead_lines.append(current_line)
        
    offset_y = 165
    for idx, line in enumerate(lead_lines[:3]):
        draw.text((45, offset_y), line, fill=(255, 255, 255), font=font_head_sm)
        offset_y += 30
        
    # 3. Dynamic Sector Risk & Data Charts
    # Left: Risk By Sector
    draw.rectangle([25, 275, 385, 500], outline=(30, 41, 59), width=2, fill=(15, 23, 42))
    draw.rectangle([25, 275, 40, 305], fill=(0, 255, 255))
    draw.text((50, 280), "RISK BY SECTOR", fill=(0, 255, 255), font=font_sub)
    # Draw custom bar charts
    sectors = [("Maritime Ports", 0.75), ("Railway Infr.", 0.60), ("Cold Chain", 0.45), ("FMCG", 0.40)]
    chart_y = 325
    for name, score in sectors:
        draw.text((40, chart_y), name, fill=(203, 213, 225), font=font_body)
        draw.rectangle([140, chart_y+3, 140+180, chart_y+13], fill=(30, 41, 59))
        draw.rectangle([140, chart_y+3, 140+int(180*score), chart_y+13], fill=(0, 255, 255))
        chart_y += 38

    # Right: Source Diversity
    draw.rectangle([415, 275, 775, 500], outline=(30, 41, 59), width=2, fill=(15, 23, 42))
    draw.rectangle([415, 275, 430, 305], fill=(255, 191, 0))
    draw.text((440, 280), "SOURCE DIVERSITY", fill=(255, 191, 0), font=font_sub)
    # Circle-donut representation
    draw.ellipse([460, 330, 580, 450], outline=(30, 41, 59), width=18)
    draw.arc([460, 330, 580, 450], start=0, end=150, fill=(255, 191, 0), width=18)
    draw.arc([460, 330, 580, 450], start=150, end=360, fill=(0, 255, 255), width=18)
    # Small legend on right
    draw.rectangle([600, 340, 615, 355], fill=(0, 255, 255))
    draw.text((625, 338), "Maritime News (60%)", fill=(203, 213, 225), font=font_body)
    draw.rectangle([600, 380, 615, 395], fill=(255, 191, 0))
    draw.text((625, 378), "Rail & Intermodal (30%)", fill=(203, 213, 225), font=font_body)
    draw.rectangle([600, 420, 615, 435], fill=(71, 85, 105))
    draw.text((625, 418), "Others (10%)", fill=(148, 163, 184), font=font_body)

    # 4. Newspaper Section: Key Vectors (Illustration + Column Flow)
    draw.rectangle([25, 525, img_w-25, 875], outline=(30, 41, 59), width=2, fill=(15, 23, 42))
    draw.rectangle([25, 525, 40, 555], fill=(0, 255, 255))
    draw.text((50, 530), "KEY VECTORS & DISRUPTIONS", fill=(0, 255, 255), font=font_sub)
    
    # Newspaper illustration graphic (Port/Ship overlay/abstract shape)
    # Place visual placeholders & layout markers mimicking news layout with picture box
    draw.rectangle([45, 575, 245, 750], fill=(24, 25, 31), outline=(71, 85, 105), width=2)
    # Simple sketch visual inside the visual box
    draw.rectangle([45, 680, 245, 750], fill=(11, 15, 26))
    draw.text((55, 690), "Maritime Port", fill=(255, 255, 255), font=font_body_b)
    draw.text((55, 715), "Compounding delay data", fill=(148, 163, 184), font=font_caption)
    
    # Illustration icon overlays (Lines representing ship crane or landscape)
    draw.line([65, 600, 130, 600], fill=(71, 85, 105), width=2)
    draw.polygon([(100, 600), (120, 640), (80, 640)], fill=(30, 41, 59))
    draw.rectangle([130, 650, 200, 675], fill=(30, 41, 59))
    
    # Two Text column items to make it look like newspaper block
    # Column next to the visual
    text_y = 575
    for vec in key_vectors:
        # Wrap text block
        words = vec.split()
        lines = []
        curr = ""
        for w in words:
            if len(curr + " " + w) > 54:
                lines.append(curr)
                curr = w
            else:
                curr = curr + " " + w if curr else w
        if curr:
            lines.append(curr)
            
        draw.rectangle([270, text_y+4, 280, text_y+14], fill=(255, 191, 0))
        # Draw lines of text
        v_offset = 0
        for l_idx, line in enumerate(lines[:3]):
            draw.text((295, text_y + v_offset), line, fill=(203, 213, 225), font=font_body)
            v_offset += 22
        text_y += 90

    # 5. Playbook Area
    draw.rectangle([25, 900, img_w-25, 1030], fill=(22, 28, 45), outline=(0, 255, 255), width=2)
    draw.rectangle([25, 900, 150, 925], fill=(0, 255, 255))
    draw.text((35, 905), "PLAYBOOK", fill=(0, 0, 0), font=font_sub)
    
    play_words = playbook.split()
    play_lines = []
    curr = ""
    for w in play_words:
        if len(curr + " " + w) > 78:
            play_lines.append(curr)
            curr = w
        else:
            curr = curr + " " + w if curr else w
    if curr:
        play_lines.append(curr)
        
    offset_y = 945
    for l in play_lines[:3]:
        draw.text((45, offset_y), "▸  " + l, fill=(255, 255, 255), font=font_body)
        offset_y += 24
        
    # Standard metadata tag at bottom
    draw.text((25, 1060), "THE A.S.E.R.K.A.R. ANTICIPATORY ENGINE • ALL RIGHTS RESERVED.", fill=(71, 85, 105), font=font_caption)
    
    return img

# --- FONT LOADER FALLBACKS FOR IMAGE PRODUCTION ---
try:
    font_head = ImageFont.truetype("LiberationSans-Bold.ttf", 30)
    font_head_sm = ImageFont.truetype("LiberationSans-Bold.ttf", 20)
    font_sub = ImageFont.truetype("LiberationSans-Bold.ttf", 15)
    font_body = ImageFont.truetype("LiberationSans.ttf", 15)
    font_body_b = ImageFont.truetype("LiberationSans-Bold.ttf", 15)
    font_caption = ImageFont.truetype("LiberationSans.ttf", 11)
except Exception:
    # Use default bitmap font fallback in case custom ttf files are not on the deployment instance
    font_head = font_head_sm = font_sub = font_body = font_body_b = font_caption = ImageFont.load_default()

json_path = "data/intelligence.json"
cfg_path = "data/config.json"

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

            tab_archive, tab_wargame, tab_newsletter, tab_search, tab_settings = st.tabs([
                "🌐 Disruption Archive",
                "⚔️ War Game Simulator",
                "📰 Newsletter Studio",
                "🔍 Search & Query",
                "⚙️ Feed & Filter Settings"
            ])

            # --- TAB 1: ARCHIVE ---
            with tab_archive:
                st.markdown("#### Macro-level intelligence tracking critical disruption vectors.")
                for report in cycles_dict[selected_cycle]:
                    st.caption(f"**Synthesis Generated:** {report.get('date_collected')} | **Articles Analyzed:** {report.get('articles_analyzed', 'N/A')}")
                    with st.container(border=True):
                        safe_report = report.get("master_report", "Report empty.").replace("$", "USD ")
                        st.markdown(safe_report)
                    st.write("")

            # --- TAB 2: WAR GAME ---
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

            # --- TAB 3: NEWSLETTER STUDIO (Sample 2 Custom Format with Visual Download) ---
            with tab_newsletter:
                st.markdown("#### 📰 Multi-Column Intelligence Dispatch (Sample 2 format)")
                st.caption("Auto-populate directly from active cycles, customize headline vectors & illustrated copy, and download directly as a PNG to share via email or LinkedIn.")
                
                selected_report = cycles_dict[selected_cycle][0] if cycles_dict[selected_cycle] else {}
                
                # Dynamic defaults
                sc_words = selected_report.get("master_report", "").split()
                brief_str = " ".join(sc_words[:24]) + "..." if sc_words else "Compounding delays require immediate mitigation."
                
                col_edit, col_prev = st.columns([2, 3])
                with col_edit:
                    st.subheader("Edit Content")
                    masthead_txt = st.text_input("Masthead Title:", "A.S.E.R.K.A.R. DISPATCH", help="Custom paper main title header.")
                    date_tag_txt = st.text_input("Dispatch Issue Indicator / Date:", f"DEC 2026 | WK 49", help="Indicating current issue timeline.")
                    lead_sig_txt = st.text_area("Lead Signal (Highlighted Story):", brief_str, height=100)
                    
                    st.write("**Key Vectors** (Primary point bullet-points):")
                    vector1_txt = st.text_input("Vector 1:", "Maritime Ports: Carrier rerouting & war-risk insurance spikes forcing container congestion.")
                    vector2_txt = st.text_input("Vector 2:", "Warehouse AI & Infrastructure: Automation tools assisting under-capacity rail freight drayage terminals.")
                    vector3_txt = st.text_input("Vector 3:", "FMCG & Cold Chain: Dynamic tracking utilized to combat perishables spoilage during rail yard delays.")
                    
                    playbook_txt = st.text_area("Mitigation Playbook (Strategic Actions Summary):", "Diverse carriers immediately, prioritize automation drayage yard scheduling, and activate refrigerated contingency warehouses on back-up nodes.", height=100)
                    
                with col_prev:
                    st.subheader("Interactive Visual Dispatch Preview")
                    # Construct and display standard canvas Image 
                    image_result = generate_newsletter_image(
                        masthead_txt, 
                        date_tag_txt, 
                        lead_sig_txt, 
                        [vector1_txt, vector2_txt, vector3_txt], 
                        playbook_txt
                    )
                    st.image(image_result, use_container_width=True)
                    
                    # Convert Pil image safely for instant download click
                    image_result.save("images/dispatch.png")
                    with open("images/dispatch.png", "rb") as f:
                        file_bytes = f.read()
                        
                    st.download_button(
                        label="⬇️ Save & Download Newsletter as PNG",
                        data=file_bytes,
                        file_name=f"ASERKAR_Dispatch_{selected_cycle.replace(' ', '_')}.png",
                        mime="image/png",
                        type="primary"
                    )

            # --- TAB 4: SEARCH & QUERY ---
            with tab_search:
                st.markdown("#### Search & Query Intelligence Archive")
                st.caption("Instantly pull matching lines by keyword or ask AI to prioritize insights across archived cycles.")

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
                        st.info(f"No matches found for '{kw_query}' in selected scope.")

                st.divider()

                # Section B: AI Query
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
                            st.error("GEMINI_API_KEY not found. Add `GEMINI_API_KEY = \"your-key\"` in Streamlit secrets to engage.")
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
                                Answer user's question strictly using the archived reports provided below.
                                Cite exact report date and original news source whenever referencing a fact.
                                If the archive does not contain requested info, state so.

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
                                    st.error(f"AI Query failed: {str(e)}")

            # --- TAB 5: FEED & FILTER SETTINGS ---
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
