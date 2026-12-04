import streamlit as st
import json
import os
import re
import io
import base64
import textwrap
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
from crewai import LLM
from PIL import Image, ImageDraw, ImageFont

st.set_page_config(
    page_title="The A.S.E.R.K.A.R. Framework",
    layout="wide",
    page_icon="🔺"
)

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

# --- SERIF FONT LOADER FOR EDITORIAL NEWSPAPER ---
def load_font(candidates, size):
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()

SERIF_BOLD = [
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "LiberationSerif-Bold.ttf", "DejaVuSerif-Bold.ttf", "timesbd.ttf"
]
SERIF_REG = [
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "LiberationSerif-Regular.ttf", "DejaVuSerif.ttf", "times.ttf"
]
SERIF_ITALIC = [
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
    "LiberationSerif-Italic.ttf", "DejaVuSerif-Italic.ttf", "timesi.ttf"
]

# --- MATPLOTLIB TREND GRAPH FOR NEWSPAPER ---
def render_editorial_chart(all_reports):
    # Extract up to last 8 cycles in chronological order
    pts = []
    for rep in reversed(all_reports[:8]):
        dt_str = rep.get("date_collected", "")[:10]
        count = rep.get("articles_analyzed", 0)
        if isinstance(count, int):
            pts.append((dt_str[5:], count))

    if len(pts) < 2:
        pts = [("Wk 1", 32), ("Wk 2", 45), ("Wk 3", 38), ("Wk 4", 54), ("Wk 5", 49)]

    labels = [p[0] for p in pts]
    values = [p[1] for p in pts]

    fig, ax = plt.subplots(figsize=(3.3, 2.3), dpi=150)
    paper_hex = "#F5F2EB"
    fig.patch.set_facecolor(paper_hex)
    ax.set_facecolor(paper_hex)

    ax.plot(labels, values, color="#111111", linewidth=2.2, marker="o", markersize=4)
    ax.grid(axis="y", linestyle="-", linewidth=0.5, color="#CFCBC0")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color("#555555")
    ax.tick_params(axis="x", labelsize=7, colors="#333333", rotation=25)
    ax.tick_params(axis="y", labelsize=7, colors="#333333")
    ax.set_ylabel("Articles", fontsize=7, color="#333333")
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=paper_hex, dpi=150)
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGB")

# --- EDITORIAL NEWSPAPER GENERATOR ---
def generate_editorial_newsletter(
    masthead, subtitle, meta_bar,
    headline, body_text, takeaway_text,
    quick_bites, watchlist_items, references_text,
    all_reports, uploaded_photo=None, photo_caption=""
):
    W, H = 1000, 1360
    PAPER_BG = (245, 242, 235)
    INK = (18, 18, 18)
    MUTED = (65, 65, 65)
    RULE = (35, 35, 35)

    img = Image.new("RGB", (W, H), color=PAPER_BG)
    draw = ImageDraw.Draw(img)

    f_mast = load_font(SERIF_BOLD, 48)
    f_sub = load_font(SERIF_REG, 22)
    f_meta = load_font(SERIF_REG, 19)
    f_sec = load_font(SERIF_BOLD, 20)
    f_head = load_font(SERIF_BOLD, 44)
    f_body = load_font(SERIF_REG, 19)
    f_take = load_font(SERIF_ITALIC, 18)
    f_bite = load_font(SERIF_REG, 20)
    f_cap = load_font(SERIF_ITALIC, 15)
    f_foot = load_font(SERIF_REG, 16)

    # --- 1. MASTHEAD WITH LOGO AT TOP LEFT BEFORE HEADING ---
    top_y = 38
    logo_right_x = 50

    if os.path.exists("logo1.png"):
        try:
            logo = Image.open("logo1.png").convert("RGBA")
            target_h = 82
            ratio = target_h / logo.height
            logo = logo.resize((int(logo.width * ratio), target_h), Image.LANCZOS)
            img.paste(logo, (48, top_y), logo)
            logo_right_x = 48 + logo.width + 22
        except Exception:
            pass

    draw.text((logo_right_x, top_y + 4), masthead.upper(), fill=INK, font=f_mast)
    draw.text((logo_right_x, top_y + 62), subtitle, fill=MUTED, font=f_sub)

    # Metadata bar between two horizontal rules
    y_rule1 = 148
    draw.line([(45, y_rule1), (W - 45, y_rule1)], fill=RULE, width=2)
    meta_bbox = draw.textbbox((0, 0), meta_bar, font=f_meta)
    meta_w = meta_bbox[2] - meta_bbox[0]
    draw.text(((W - meta_w) // 2, y_rule1 + 10), meta_bar, fill=INK, font=f_meta)
    y_rule2 = y_rule1 + 42
    draw.line([(45, y_rule2), (W - 45, y_rule2)], fill=RULE, width=2)

    # --- 2. TWO-COLUMN GRID ---
    col_top = y_rule2 + 28
    split_x = 635
    footer_y = H - 68
    draw.line([(split_x, col_top), (split_x, footer_y - 20)], fill=RULE, width=2)

    # === LEFT COLUMN: MAIN STORY ===
    lx = 48
    ly = col_top
    draw.text((lx, ly), "MAIN STORY", fill=INK, font=f_sec)
    ly += 34

    # Headline
    for line in textwrap.wrap(headline, width=24)[:3]:
        draw.text((lx, ly), line, fill=INK, font=f_head)
        ly += 50
    ly += 12

    # Optional Relevant Picture (Newspaper Photo Box)
    if uploaded_photo is not None:
        try:
            photo = Image.open(uploaded_photo).convert("RGB")
            box_w, box_h = 560, 230
            # Center-crop to fit cleanly
            p_ratio = photo.width / photo.height
            b_ratio = box_w / box_h
            if p_ratio > b_ratio:
                new_w = int(photo.height * b_ratio)
                left = (photo.width - new_w) // 2
                photo = photo.crop((left, 0, left + new_w, photo.height))
            else:
                new_h = int(photo.width / b_ratio)
                top = (photo.height - new_h) // 2
                photo = photo.crop((0, top, photo.width, top + new_h))
            photo = photo.resize((box_w, box_h), Image.LANCZOS)
            img.paste(photo, (lx, ly))
            draw.rectangle([lx, ly, lx + box_w, ly + box_h], outline=RULE, width=2)
            ly += box_h + 6
            if photo_caption.strip():
                draw.text((lx, ly), photo_caption.strip()[:85], fill=MUTED, font=f_cap)
                ly += 24
            else:
                ly += 10
        except Exception:
            pass

    # Body Paragraphs
    takeaway_box_h = 195
    max_body_y = footer_y - takeaway_box_h - 35
    for para in body_text.split("\n"):
        if not para.strip():
            ly += 10
            continue
        for line in textwrap.wrap(para.strip(), width=58):
            if ly + 26 > max_body_y:
                break
            draw.text((lx, ly), line, fill=INK, font=f_body)
            ly += 25
        ly += 8

    # Strategic Takeaway Box (Pinned neatly at bottom of left column)
    tb_top = footer_y - takeaway_box_h - 20
    tb_bot = footer_y - 20
    draw.rectangle([lx, tb_top, split_x - 28, tb_bot], outline=RULE, width=2, fill=PAPER_BG)
    draw.text((lx + 18, tb_top + 16), "STRATEGIC TAKEAWAY", fill=INK, font=f_sec)
    ty = tb_top + 50
    for line in textwrap.wrap(takeaway_text.strip(), width=54)[:5]:
        draw.text((lx + 18, ty), line, fill=INK, font=f_take)
        ty += 25

    # === RIGHT COLUMN: BY THE NUMBERS, QUICK BITES, WATCHLIST ===
    rx = split_x + 28
    ry = col_top
    draw.text((rx, ry), "BY THE NUMBERS", fill=INK, font=f_sec)
    ry += 32

    # Paste Matplotlib Trend Chart
    chart_img = render_editorial_chart(all_reports)
    chart_img = chart_img.resize((305, 215), Image.LANCZOS)
    img.paste(chart_img, (rx, ry))
    ry += 230

    draw.line([(rx, ry), (W - 45, ry)], fill=RULE, width=2)
    ry += 22

    # Quick Bites
    draw.text((rx, ry), "QUICK BITES", fill=INK, font=f_sec)
    ry += 36
    for bite in quick_bites:
        if not bite.strip():
            continue
        wrapped = textwrap.wrap(f"• {bite.strip()}", width=27)
        for line in wrapped[:3]:
            draw.text((rx, ry), line, fill=INK, font=f_bite)
            ry += 26
        ry += 14

    ry += 6
    draw.line([(rx, ry), (W - 45, ry)], fill=RULE, width=2)
    ry += 22

    # Watchlist
    draw.text((rx, ry), "WATCHLIST", fill=INK, font=f_sec)
    ry += 36
    for item in watchlist_items:
        if not item.strip():
            continue
        wrapped = textwrap.wrap(f"• {item.strip()}", width=27)
        for line in wrapped[:3]:
            if ry + 26 < footer_y - 20:
                draw.text((rx, ry), line, fill=INK, font=f_bite)
                ry += 26
        ry += 12

    # --- 3. FOOTER REFERENCES ---
    draw.line([(45, footer_y), (W - 45, footer_y)], fill=RULE, width=2)
    draw.text((48, footer_y + 14), f"REFERENCES: {references_text[:105]}", fill=INK, font=f_foot)

    return img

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

                # Dashboard Analytics Graph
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

            # --- TAB 3: NEWSLETTER STUDIO (CLASSIC EDITORIAL NEWSPAPER) ---
            with tab_newsletter:
                st.markdown("#### 📰 The A.S.E.R.K.A.R. Weekly — Editorial Newspaper Studio")
                st.caption("Edit your copy, upload a relevant news photo, preview the live newspaper with your top-left logo and trend chart, and download as PNG or JPG.")

                latest_rep = cycles_dict[selected_cycle][0] if cycles_dict[selected_cycle] else {}
                raw_master = latest_rep.get("master_report", "").replace("#", "").replace("*", "")
                default_body = " ".join(raw_master.split()[:95]) if raw_master.strip() else (
                    "Global freight corridors face compounding pressures as maritime rerouting, "
                    "rail intermodal bottlenecks, and cold chain compliance mandates converge across key trade lanes."
                )

                col_edit, col_prev = st.columns([2, 3])
                with col_edit:
                    st.subheader("✏️ Edit Newsletter")
                    masthead_txt = st.text_input("Masthead:", "THE A.S.E.R.K.A.R. WEEKLY")
                    subtitle_txt = st.text_input("Subtitle:", "Anticipatory Supply-chain Engine for Risk & Automated Resilience")
                    meta_txt = st.text_input("Edition Bar:", f"Vol. 1, No. 12 | Weekly Edition | {selected_cycle}")

                    st.divider()
                    headline_txt = st.text_input("Main Story Headline:", "Global Freight Enters Structural Realignment")
                    uploaded_photo = st.file_uploader("Add Relevant News Picture (Optional):", type=["png", "jpg", "jpeg"])
                    photo_cap_txt = st.text_input("Photo Caption:", "Container congestion and rerouting pressures at key maritime hubs.")
                    body_txt = st.text_area("Main Story Body:", default_body, height=160)
                    takeaway_txt = st.text_area(
                        "Strategic Takeaway:",
                        "Diversify port pairings, pre-book cold chain rail capacity, and activate multi-carrier contingency routing for the next 90 days.",
                        height=90
                    )

                    st.divider()
                    st.write("**Quick Bites (Right Column)**")
                    qb1 = st.text_input("Quick Bite 1:", "Port Houston steel +54%")
                    qb2 = st.text_input("Quick Bite 2:", "Hi-tech air cargo +22% YoY")
                    qb3 = st.text_input("Quick Bite 3:", "Diesel jumps 10c/gal")

                    st.write("**Watchlist (Right Column)**")
                    wl1 = st.text_input("Watchlist 1:", "High: Maritime Chokepoints")
                    wl2 = st.text_input("Watchlist 2:", "Med: Drayage Capacity")

                    ref_txt = st.text_input("References Footer:", "1. FreightWaves  2. The Loadstar  3. Supply Chain Dive")

                with col_prev:
                    st.subheader("🖼️ Live Newspaper Preview")
                    newsletter_img = generate_editorial_newsletter(
                        masthead=masthead_txt,
                        subtitle=subtitle_txt,
                        meta_bar=meta_txt,
                        headline=headline_txt,
                        body_text=body_txt,
                        takeaway_text=takeaway_txt,
                        quick_bites=[qb1, qb2, qb3],
                        watchlist_items=[wl1, wl2],
                        references_text=ref_txt,
                        all_reports=data,
                        uploaded_photo=uploaded_photo,
                        photo_caption=photo_cap_txt
                    )
                    st.image(newsletter_img, use_container_width=True)

                    # Prepare PNG and JPG download buffers
                    png_buf = io.BytesIO()
                    newsletter_img.save(png_buf, format="PNG")
                    jpg_buf = io.BytesIO()
                    newsletter_img.save(jpg_buf, format="JPEG", quality=95)

                    dl1, dl2 = st.columns(2)
                    with dl1:
                        st.download_button(
                            label="⬇️ Download as PNG",
                            data=png_buf.getvalue(),
                            file_name=f"ASERKAR_Weekly_{selected_cycle.replace(' ', '_')}.png",
                            mime="image/png",
                            type="primary",
                            use_container_width=True
                        )
                    with dl2:
                        st.download_button(
                            label="⬇️ Download as JPG",
                            data=jpg_buf.getvalue(),
                            file_name=f"ASERKAR_Weekly_{selected_cycle.replace(' ', '_')}.jpg",
                            mime="image/jpeg",
                            use_container_width=True
                        )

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
