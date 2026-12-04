import streamlit as st
import streamlit.components.v1 as components
import json
import os
import re
import io
import html
import base64
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
from crewai import LLM

st.set_page_config(
    page_title="The A.S.E.R.K.A.R. Framework",
    layout="wide",
    page_icon="🔺"
)

os.makedirs("data", exist_ok=True)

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
        return "\n".join([wargame_data.get("table", ""), wargame_data.get("references", "")])
    return ""

def highlight_term(text, query):
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    return pattern.sub(lambda m: f"**:orange[{m.group(0)}]**", text)

# --- RELEVANT GRAPH GENERATOR FOR NEWSPAPER (BASE64 PNG) ---
def generate_editorial_chart_b64(all_reports, current_report, chart_type="Weekly Volume Trend"):
    paper_hex = "#F4F1EA"
    fig, ax = plt.subplots(figsize=(3.4, 2.35), dpi=200)
    fig.patch.set_facecolor(paper_hex)
    ax.set_facecolor(paper_hex)

    if chart_type == "Weekly Volume Trend":
        pts = []
        for rep in reversed(all_reports[:8]):
            dt_str = rep.get("date_collected", "")[:10]
            count = rep.get("articles_analyzed", 0)
            if isinstance(count, int) and dt_str:
                try:
                    lbl = datetime.strptime(dt_str, "%Y-%m-%d").strftime("%b %d")
                except Exception:
                    lbl = dt_str[5:]
                pts.append((lbl, count))

        if len(pts) >= 2:
            labels = [p[0] for p in pts]
            values = [p[1] for p in pts]
            ax.plot(labels, values, color="#111111", linewidth=2.2)
            ax.tick_params(axis="x", labelsize=7, colors="#222222", rotation=25)
            ax.tick_params(axis="y", labelsize=7, colors="#222222")
            ax.grid(axis="y", linestyle="-", linewidth=0.5, color="#D5D0C3")
        else:
            # Automatically fall back to real sector mentions from current report
            chart_type = "Sector Risk Mentions"

    if chart_type == "Sector Risk Mentions":
        text_blob = (current_report.get("master_report", "") + " " + extract_wargame_text(current_report.get("wargame_scenario", ""))).lower()
        sectors = {
            "Maritime": ["port", "maritime", "ocean", "shipping", "vessel", "container", "strait", "red sea"],
            "Rail/Road": ["rail", "freight train", "trucking", "drayage", "intermodal", "highway"],
            "Cold Chain": ["cold chain", "perishable", "food", "fmcg", "refrigerated", "grocery"],
            "Geopolitics": ["tariff", "sanction", "war", "geopolit", "customs", "embargo", "trade"],
            "Automation": ["automation", "warehouse", "ai ", "digital", "cyber", "iot"]
        }
        counts = {k: sum(text_blob.count(w) for w in words) for k, words in sectors.items()}
        labels = list(counts.keys())
        values = list(counts.values())
        ax.barh(labels, values, color="#181818", height=0.55)
        ax.invert_yaxis()
        ax.tick_params(axis="x", labelsize=7, colors="#222222")
        ax.tick_params(axis="y", labelsize=8, colors="#111111")
        ax.grid(axis="x", linestyle="-", linewidth=0.5, color="#D5D0C3")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color("#555555")
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=paper_hex, dpi=200)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()

# --- PIXEL-PERFECT EDITORIAL NEWSPAPER HTML COMPONENT ---
def build_editorial_newspaper_html(
    masthead, subtitle, meta_bar,
    headline, body_text, takeaway_text,
    quick_bites, watchlist_items, references_text,
    chart_b64, logo_b64=None, photo_b64=None, photo_caption="", filename_base="ASERKAR_Weekly"
):
    esc = html.escape
    logo_img_tag = (
        f'<img src="data:image/png;base64,{logo_b64}" class="masthead-logo" alt="Logo" />'
        if logo_b64 else ""
    )
    photo_block = ""
    if photo_b64:
        cap_html = f'<div class="photo-caption">{esc(photo_caption)}</div>' if photo_caption.strip() else ""
        photo_block = f"""
        <div class="story-photo-wrap">
            <img src="data:image/png;base64,{photo_b64}" class="story-photo" alt="News Photo" />
            {cap_html}
        </div>
        """

    paragraphs_html = "".join(
        f"<p>{esc(p.strip())}</p>" for p in body_text.split("\n") if p.strip()
    )
    bites_html = "".join(
        f"<li>{esc(b.strip())}</li>" for b in quick_bites if b.strip()
    )

    watch_html = ""
    for w in watchlist_items:
        w = w.strip()
        if not w:
            continue
        if ":" in w:
            lvl, rest = w.split(":", 1)
            watch_html += f"<li><strong>{esc(lvl.strip())}:</strong> {esc(rest.strip())}</li>"
        else:
            watch_html += f"<li>{esc(w)}</li>"

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8" />
        <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,700;0,900;1,600&family=Merriweather:ital,wght@0,400;0,700;1,400&display=swap" rel="stylesheet">
        <script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>
        <style>
            * {{ box-sizing: border-box; }}
            body {{
                margin: 0;
                padding: 0;
                background: transparent;
                font-family: 'Merriweather', Georgia, serif;
                display: flex;
                flex-direction: column;
                align-items: center;
            }}
            .toolbar {{
                width: 100%;
                max-width: 780px;
                display: flex;
                gap: 10px;
                margin-bottom: 14px;
            }}
            .dl-btn {{
                flex: 1;
                padding: 10px 16px;
                border-radius: 6px;
                border: 1px solid #334155;
                background: #1E293B;
                color: #F8FAFC;
                font-family: sans-serif;
                font-size: 14px;
                font-weight: 600;
                cursor: pointer;
                transition: background 0.15s;
            }}
            .dl-btn.primary {{
                background: #DC2626;
                border-color: #DC2626;
            }}
            .dl-btn:hover {{
                opacity: 0.9;
            }}
            #newsletter-canvas {{
                width: 780px;
                background-color: #F4F1EA;
                color: #111111;
                padding: 36px 40px 28px 40px;
                box-shadow: 0 8px 28px rgba(0,0,0,0.35);
            }}
            .masthead-row {{
                display: flex;
                align-items: center;
                justify-content: center;
                gap: 16px;
                margin-bottom: 6px;
            }}
            .masthead-logo {{
                height: 62px;
                width: auto;
                object-fit: contain;
            }}
            .masthead-text {{
                text-align: center;
            }}
            .masthead-title {{
                font-family: 'Playfair Display', Georgia, serif;
                font-weight: 900;
                font-size: 40px;
                letter-spacing: 0.5px;
                line-height: 1.05;
                margin: 0;
                color: #0D0D0D;
            }}
            .masthead-sub {{
                font-family: 'Merriweather', Georgia, serif;
                font-size: 14.5px;
                color: #222222;
                margin: 6px 0 0 0;
            }}
            .meta-bar {{
                border-top: 1.5px solid #1A1A1A;
                border-bottom: 1.5px solid #1A1A1A;
                text-align: center;
                padding: 7px 0;
                margin: 14px 0 22px 0;
                font-size: 13.5px;
                color: #1A1A1A;
            }}
            .columns {{
                display: flex;
                gap: 24px;
                align-items: stretch;
            }}
            .col-left {{
                flex: 1.75;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
            }}
            .col-divider {{
                width: 1.5px;
                background-color: #2A2A2A;
            }}
            .col-right {{
                flex: 1;
                display: flex;
                flex-direction: column;
            }}
            .sec-label {{
                font-family: 'Merriweather', Georgia, serif;
                font-weight: 700;
                font-size: 13.5px;
                letter-spacing: 0.6px;
                text-transform: uppercase;
                margin: 0 0 12px 0;
                color: #111111;
            }}
            .headline {{
                font-family: 'Playfair Display', Georgia, serif;
                font-weight: 900;
                font-size: 38px;
                line-height: 1.08;
                margin: 0 0 16px 0;
                color: #0D0D0D;
            }}
            .story-photo-wrap {{
                margin: 0 0 14px 0;
            }}
            .story-photo {{
                width: 100%;
                max-height: 210px;
                object-fit: cover;
                border: 1.5px solid #222222;
                display: block;
            }}
            .photo-caption {{
                font-size: 11px;
                font-style: italic;
                color: #444444;
                margin-top: 4px;
            }}
            .story-body p {{
                font-size: 12.8px;
                line-height: 1.62;
                margin: 0 0 12px 0;
                text-align: justify;
                color: #181818;
            }}
            .takeaway-box {{
                border: 1.8px solid #1A1A1A;
                padding: 14px 16px;
                margin-top: 14px;
                background-color: #F4F1EA;
            }}
            .takeaway-box .sec-label {{
                margin-bottom: 8px;
            }}
            .takeaway-box p {{
                font-size: 12.5px;
                font-style: italic;
                line-height: 1.55;
                margin: 0;
                color: #1A1A1A;
            }}
            .chart-img {{
                width: 100%;
                height: auto;
                display: block;
                margin-bottom: 14px;
            }}
            .right-rule {{
                border: none;
                border-top: 1.2px solid #2A2A2A;
                margin: 14px 0;
            }}
            .right-list {{
                list-style-type: disc;
                padding-left: 18px;
                margin: 0;
            }}
            .right-list li {{
                font-size: 14px;
                line-height: 1.45;
                margin-bottom: 12px;
                color: #111111;
            }}
            .footer {{
                border-top: 1.5px solid #1A1A1A;
                margin-top: 22px;
                padding-top: 10px;
                font-size: 11.5px;
                color: #1A1A1A;
            }}
        </style>
    </head>
    <body>
        <div class="toolbar">
            <button class="dl-btn primary" onclick="downloadImage('png')">⬇️ Download HD PNG</button>
            <button class="dl-btn" onclick="downloadImage('jpeg')">⬇️ Download HD JPG</button>
        </div>

        <div id="newsletter-canvas">
            <div class="masthead-row">
                {logo_img_tag}
                <div class="masthead-text">
                    <h1 class="masthead-title">{esc(masthead)}</h1>
                    <p class="masthead-sub">{esc(subtitle)}</p>
                </div>
            </div>

            <div class="meta-bar">{esc(meta_bar)}</div>

            <div class="columns">
                <div class="col-left">
                    <div>
                        <div class="sec-label">MAIN STORY</div>
                        <h2 class="headline">{esc(headline)}</h2>
                        {photo_block}
                        <div class="story-body">
                            {paragraphs_html}
                        </div>
                    </div>
                    <div class="takeaway-box">
                        <div class="sec-label">STRATEGIC TAKEAWAY</div>
                        <p>{esc(takeaway_text)}</p>
                    </div>
                </div>

                <div class="col-divider"></div>

                <div class="col-right">
                    <div class="sec-label">BY THE NUMBERS</div>
                    <img src="data:image/png;base64,{chart_b64}" class="chart-img" alt="Data Chart" />

                    <hr class="right-rule" />
                    <div class="sec-label">QUICK BITES</div>
                    <ul class="right-list">
                        {bites_html}
                    </ul>

                    <hr class="right-rule" />
                    <div class="sec-label">WATCHLIST</div>
                    <ul class="right-list">
                        {watch_html}
                    </ul>
                </div>
            </div>

            <div class="footer">
                <strong>REFERENCES:</strong> {esc(references_text)}
            </div>
        </div>

        <script>
            function downloadImage(fmt) {{
                const el = document.getElementById('newsletter-canvas');
                html2canvas(el, {{
                    scale: 2,
                    useCORS: true,
                    backgroundColor: '#F4F1EA'
                }}).then(canvas => {{
                    const link = document.createElement('a');
                    const ext = fmt === 'jpeg' ? 'jpg' : 'png';
                    link.download = '{esc(filename_base)}.' + ext;
                    link.href = canvas.toDataURL('image/' + fmt, 0.95);
                    link.click();
                }});
            }}
        </script>
    </body>
    </html>
    """

# --- LOAD DATA ---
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

            # --- TAB 1: DISRUPTION ARCHIVE ---
            with tab_archive:
                st.markdown("#### Macro-level intelligence tracking critical disruption vectors.")

                chart_rows = [
                    {"Date": r.get("date_collected", "")[:10], "Articles Analyzed": r.get("articles_analyzed", 0)}
                    for r in reversed(data[:12])
                    if isinstance(r.get("articles_analyzed"), int)
                ]
                if chart_rows:
                    with st.expander("📊 Intelligence Volume Trend (Dashboard Graph)", expanded=False):
                        df_trend = pd.DataFrame(chart_rows).set_index("Date")
                        st.line_chart(df_trend)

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

            # --- TAB 3: NEWSLETTER STUDIO (PIXEL-PERFECT EDITORIAL NEWSPAPER) ---
            with tab_newsletter:
                st.markdown("#### 📰 The A.S.E.R.K.A.R. Weekly — Editorial Newspaper Studio")
                st.caption("Edit your copy, pick a live data graph, optionally upload a relevant news photo, and click Download HD PNG or JPG.")

                latest_rep = cycles_dict[selected_cycle][0] if cycles_dict[selected_cycle] else {}
                raw_master = latest_rep.get("master_report", "").replace("#", "").replace("*", "")
                default_body = " ".join(raw_master.split()[:110]) if raw_master.strip() else (
                    "Global freight corridors face compounding pressures as maritime rerouting, "
                    "rail intermodal bottlenecks, and cold chain compliance mandates converge across key trade lanes."
                )

                col_edit, col_prev = st.columns([1.15, 2])
                with col_edit:
                    st.subheader("✏️ Edit Newspaper")
                    masthead_txt = st.text_input("Masthead:", "THE A.S.E.R.K.A.R. WEEKLY")
                    subtitle_txt = st.text_input("Subtitle:", "Anticipatory Supply-chain Engine for Risk & Automated Resilience")
                    meta_txt = st.text_input("Edition Bar:", f"Vol. 1, No. 12 | Weekly Edition | {selected_cycle}")

                    st.divider()
                    headline_txt = st.text_input("Main Story Headline:", "Global Freight Enters Structural Realignment")
                    uploaded_photo = st.file_uploader("Upload Relevant News Picture (Optional):", type=["png", "jpg", "jpeg"])
                    photo_cap_txt = st.text_input("Photo Caption:", "Container congestion and rerouting pressures at key maritime hubs.")
                    body_txt = st.text_area("Main Story Body (separate paragraphs with Enter):", default_body, height=170)
                    takeaway_txt = st.text_area(
                        "Strategic Takeaway:",
                        "Diversify port pairings, pre-book cold chain rail capacity, and activate multi-carrier contingency routing for the next 90 days.",
                        height=90
                    )

                    st.divider()
                    chart_choice = st.radio(
                        "BY THE NUMBERS Graph:",
                        ["Weekly Volume Trend", "Sector Risk Mentions"],
                        horizontal=True
                    )
                    st.write("**Quick Bites**")
                    qb1 = st.text_input("Quick Bite 1:", "Port Houston steel +54%")
                    qb2 = st.text_input("Quick Bite 2:", "Hi-tech air cargo +22% YoY")
                    qb3 = st.text_input("Quick Bite 3:", "Diesel jumps 10c/gal")

                    st.write("**Watchlist**")
                    wl1 = st.text_input("Watchlist 1:", "High: Maritime Chokepoints")
                    wl2 = st.text_input("Watchlist 2:", "Med: Drayage Capacity")

                    ref_txt = st.text_input("References Footer:", "1. FreightWaves  2. The Loadstar  3. Supply Chain Dive")

                with col_prev:
                    chart_b64 = generate_editorial_chart_b64(data, latest_rep, chart_choice)
                    photo_b64 = base64.b64encode(uploaded_photo.getvalue()).decode() if uploaded_photo else None

                    newspaper_html = build_editorial_newspaper_html(
                        masthead=masthead_txt,
                        subtitle=subtitle_txt,
                        meta_bar=meta_txt,
                        headline=headline_txt,
                        body_text=body_txt,
                        takeaway_text=takeaway_txt,
                        quick_bites=[qb1, qb2, qb3],
                        watchlist_items=[wl1, wl2],
                        references_text=ref_txt,
                        chart_b64=chart_b64,
                        logo_b64=logo_base64,
                        photo_b64=photo_b64,
                        photo_caption=photo_cap_txt,
                        filename_base=f"ASERKAR_Weekly_{selected_cycle.replace(' ', '_')}"
                    )
                    components.html(newspaper_html, height=1200, scrolling=True)

            # --- TAB 4: SEARCH & QUERY ---
            with tab_search:
                st.markdown("#### Search & Query Intelligence Archive")
                st.caption("Instantly pull matching lines by keyword or ask AI to synthesize insights across archived cycles.")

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
                                Answer the user's question strictly using the archived reports provided below.
                                Cite the exact report date and original news source whenever referencing a fact.
                                If the archive does not contain the requested info, state so clearly.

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
