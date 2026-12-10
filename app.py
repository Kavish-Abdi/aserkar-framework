import streamlit as st
import streamlit.components.v1 as components
import json
import os
import re
import io
import html
import base64
import requests
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
from crewai import LLM
import weasyprint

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

# --- RELEVANT EDITORIAL PHOTO LIBRARY (AUTO-MATCHED BY THEME) ---
EDITORIAL_PHOTOS = {
    "Maritime Ports": {
        "url": "https://images.unsplash.com/photo-1494412574643-ff11b0a5c1c3?w=900&q=80&auto=format&fit=crop",
        "caption": "Container vessel operations and port terminal congestion across major maritime trade lanes."
    },
    "Rail Freight": {
        "url": "https://images.unsplash.com/photo-1474487548417-781cb71495f3?w=900&q=80&auto=format&fit=crop",
        "caption": "Intermodal rail corridors facing capacity and scheduling pressures across key freight hubs."
    },
    "Air Cargo": {
        "url": "https://images.unsplash.com/photo-1570710891163-6d3b5c47248b?w=900&q=80&auto=format&fit=crop",
        "caption": "Global air freight capacity tightening amid peak season demand and regional airspace disruptions."
    },
    "Warehouse & AI": {
        "url": "https://images.unsplash.com/photo-1586528116311-ad8dd3c8310d?w=900&q=80&auto=format&fit=crop",
        "caption": "Modern distribution hubs accelerating automation and digital inventory visibility."
    },
    "Road & Cold Chain": {
        "url": "https://images.unsplash.com/photo-1601584115197-04ecc0da31d7?w=900&q=80&auto=format&fit=crop",
        "caption": "Long-haul trucking and temperature-controlled fleets navigating fuel and regulatory headwinds."
    }
}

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

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_url_as_b64(url):
    try:
        r = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and r.content:
            return base64.b64encode(r.content).decode()
    except Exception:
        pass
    return None

# --- AI META-SYNTHESIS TUNED FOR A SINGLE-PAGE BROADSHEET ---
def ai_draft_newsletter(report_obj, api_key):
    master_txt = report_obj.get("master_report", "")
    wg_txt = extract_wargame_text(report_obj.get("wargame_scenario", ""))
    prompt = f"""
    You are the Editor-in-Chief of 'THE A.S.E.R.K.A.R. WEEKLY', a global supply chain broadsheet designed to fit cleanly on ONE SINGLE A4 PAGE.
    Perform a COMPLETE META-SYNTHESIS of BOTH the Weekly Disruption Report AND the War Game Scenario so every section is represented concisely without overflowing onto a second page.

    Return STRICTLY a valid raw JSON object (no markdown fences, no commentary) with these exact keys:
    {{
      "risk_level": "HIGH" or "ELEVATED" or "MODERATE",
      "top_mode": "e.g. Maritime & Air",
      "primary_chokepoint": "e.g. Middle East / US Ports",
      "lead_photo_theme": "Maritime Ports" or "Rail Freight" or "Air Cargo" or "Warehouse & AI" or "Road & Cold Chain",
      "secondary_photo_theme": "Maritime Ports" or "Rail Freight" or "Air Cargo" or "Warehouse & AI" or "Road & Cold Chain",
      "headline": "Punchy 5-7 word headline",
      "subheadline": "1 crisp sentence (max 14 words)",
      "pull_quote": "Sharp 10-15 word quote summarizing the week's core tension",
      "body_paragraphs": "Two tight paragraphs separated by double newlines (\\n\\n), ~95-115 words total, distilling the macro disruption story.",
      "strategic_takeaway": "1-2 concise sentences (max 24 words) on immediate shipper posture.",
      "quick_bites": [
        "Short stat/fact 1 (max 7 words)",
        "Short stat/fact 2 (max 7 words)",
        "Short stat/fact 3 (max 7 words)"
      ],
      "watchlist": [
        "High: Risk 1 — brief note",
        "Med: Risk 2 — brief note",
        "Watch: Risk 3 — brief note"
      ],
      "spotlight_title": "War Game Digest (1–6M Outlook)",
      "spotlight_body": "One tight paragraph (~55-65 words) summarizing affected industries and cascading risks from the War Game table.",
      "sector_briefs": [
        {{"title": "1. Geopolitics & Trade", "text": "1-2 tight sentences (~18 words) covering tariffs/trade/geopolitics."}},
        {{"title": "2. Climate & Disasters", "text": "1-2 tight sentences (~18 words) covering weather/climate risks."}},
        {{"title": "3. Logistics & Infra", "text": "1-2 tight sentences (~18 words) covering ports/rail/air/warehouses."}},
        {{"title": "4. Labor & Economics", "text": "1-2 tight sentences (~18 words) covering freight rates/costs/labor."}},
        {{"title": "5. Health & Safety", "text": "1-2 tight sentences (~18 words) covering cold chain/safety/compliance."}}
      ],
      "playbook": {{
        "immediate_30d": "1 concise sentence (~12 words) for 30-day action.",
        "tactical_90d": "1 concise sentence (~12 words) for 90-day action.",
        "structural_180d": "1 concise sentence (~12 words) for 180-day action."
      }},
      "market_moves": [
        {{"label": "Riyadh Air", "value": -34}},
        {{"label": "Houston Steel", "value": 54}},
        {{"label": "Hi-Tech Air", "value": 22}},
        {{"label": "Railcar Fleet", "value": -8}}
      ],
      "severity_index": {{
        "Maritime": 8,
        "Rail": 6,
        "Air Cargo": 8,
        "Road/Drayage": 5,
        "Cold Chain": 7
      }},
      "impact_horizon": {{
        "Short-Term (1M)": 5,
        "Medium-Term (3M)": 4,
        "Structural (6M+)": 3
      }},
      "references": "Concise list of 4-5 sources (e.g. 1. FreightWaves  2. The Loadstar  3. Supply Chain Dive  4. Railway-News)"
    }}

    RULES:
    - Keep every field concise so the full broadsheet fits on ONE single A4 page.
    - Keep "label" in "market_moves" short (max 14 chars).
    - Pick DIFFERENT themes for "lead_photo_theme" and "secondary_photo_theme".
    - Never use the '$' symbol; write 'USD ' instead.

    FULL WEEKLY DISRUPTION REPORT:
    {master_txt}

    FULL WAR GAME SCENARIO:
    {wg_txt}
    """
    llm = LLM(model="gemini/gemini-3.6-flash", api_key=api_key)
    raw = str(llm.call([{"role": "user", "content": prompt}])).strip()
    if raw.startswith("```json"):
        raw = raw.replace("```json", "", 1)
    if raw.startswith("```"):
        raw = raw.replace("```", "", 1)
    if raw.endswith("```"):
        raw = raw[:-3]
    return json.loads(raw.strip())

# --- 3 DECISION-GRADE EDITORIAL CHARTS (COLLISION-FREE MATPLOTLIB -> BASE64) ---
PAPER_HEX = "#F4F1EA"

def render_market_moves_chart(moves_list):
    fig, ax = plt.subplots(figsize=(3.5, 1.85), dpi=200)
    fig.patch.set_facecolor(PAPER_HEX)
    ax.set_facecolor(PAPER_HEX)

    labels = [str(m["label"])[:15] for m in moves_list]
    vals = [float(m["value"]) for m in moves_list]
    colors = ["#8B1E1E" if v < 0 else "#1B4332" for v in vals]

    bars = ax.barh(labels, vals, color=colors, height=0.52)
    ax.axvline(0, color="#222222", linewidth=0.9)
    ax.invert_yaxis()

    min_v = min(vals + [0.0])
    max_v = max(vals + [0.0])
    span = max(max_v - min_v, 20.0)
    ax.set_xlim(min_v - span * 0.28, max_v + span * 0.28)

    ax.grid(axis="x", linestyle="--", linewidth=0.5, color="#CFCBC0")
    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#555555")
    ax.tick_params(axis="both", labelsize=7, colors="#1A1A1A")
    ax.set_xlabel("% Change / Shift", fontsize=6.5, color="#333333")

    for bar, v in zip(bars, vals):
        pad = span * 0.03 if v >= 0 else -span * 0.03
        ha = "left" if v >= 0 else "right"
        sign = "+" if v > 0 else ""
        ax.text(
            v + pad,
            bar.get_y() + bar.get_height() / 2,
            f"{sign}{v:.0f}%",
            va="center",
            ha=ha,
            fontsize=6.8,
            fontweight="bold",
            color="#111111"
        )

    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=PAPER_HEX, dpi=200, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()

def render_severity_chart(severity_dict):
    fig, ax = plt.subplots(figsize=(3.6, 1.65), dpi=200)
    fig.patch.set_facecolor(PAPER_HEX)
    ax.set_facecolor(PAPER_HEX)

    modes = list(severity_dict.keys())
    scores = [float(severity_dict[m]) for m in modes]
    colors = ["#8B1E1E" if s >= 8 else ("#B45309" if s >= 6 else "#2D3748") for s in scores]

    bars = ax.barh(modes, scores, color=colors, height=0.52)
    ax.set_xlim(0, 12.2)
    ax.invert_yaxis()
    ax.grid(axis="x", linestyle="--", linewidth=0.5, color="#CFCBC0")
    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#555555")
    ax.tick_params(axis="both", labelsize=7.2, colors="#1A1A1A")
    ax.set_xlabel("Severity Score (1–10)", fontsize=6.8, color="#333333")

    for bar, s in zip(bars, scores):
        ax.text(s + 0.3, bar.get_y() + bar.get_height() / 2, f"{s:.0f}/10", va="center", ha="left", fontsize=7, fontweight="bold", color="#111111")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=PAPER_HEX, dpi=200, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()

def render_horizon_chart(horizon_dict):
    fig, ax = plt.subplots(figsize=(3.6, 1.65), dpi=200)
    fig.patch.set_facecolor(PAPER_HEX)
    ax.set_facecolor(PAPER_HEX)

    labels = list(horizon_dict.keys())
    counts = [int(horizon_dict[k]) for k in labels]
    max_c = max(counts + [1])
    colors = ["#1A1A1A", "#5C5C5C", "#8B1E1E"]

    bars = ax.bar(labels, counts, color=colors[:len(labels)], width=0.45)
    ax.set_ylim(0, max_c * 1.28)
    ax.grid(axis="y", linestyle="--", linewidth=0.5, color="#CFCBC0")
    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#555555")
    ax.tick_params(axis="x", labelsize=7, colors="#1A1A1A")
    ax.tick_params(axis="y", labelsize=7, colors="#1A1A1A")
    ax.set_ylabel("Active Risks", fontsize=6.8, color="#333333")

    for bar, c in zip(bars, counts):
        ax.text(bar.get_x() + bar.get_width() / 2, c + max_c * 0.04, str(c), ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#111111")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=PAPER_HEX, dpi=200, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()

# --- SINGLE-PAGE BROADSHEET HTML + PDF GENERATOR ---
def build_editorial_newspaper_html(
    masthead, subtitle, meta_bar, kpi_strip,
    headline, subheadline, pull_quote, body_text, takeaway_text,
    quick_bites, watchlist_items,
    spotlight_title, spotlight_body,
    sector_briefs, playbook, references_text,
    chart_moves_b64, chart_sev_b64, chart_hor_b64,
    logo_b64=None,
    lead_photo_b64=None, lead_photo_caption="",
    sec_photo_b64=None, sec_photo_caption=""
):
    esc = html.escape
    logo_img_tag = f'<img src="data:image/png;base64,{logo_b64}" class="masthead-logo" alt="Logo" />' if logo_b64 else ""

    lead_photo_block = ""
    if lead_photo_b64:
        cap = f'<div class="photo-caption">{esc(lead_photo_caption)}</div>' if lead_photo_caption.strip() else ""
        lead_photo_block = f'<div class="story-photo-wrap no-break"><img src="data:image/jpeg;base64,{lead_photo_b64}" class="story-photo" alt="Lead Photo" />{cap}</div>'

    sec_photo_block = ""
    if sec_photo_b64:
        cap2 = f'<div class="photo-caption">{esc(sec_photo_caption)}</div>' if sec_photo_caption.strip() else ""
        sec_photo_block = f'<div class="sec-photo-wrap no-break"><img src="data:image/jpeg;base64,{sec_photo_b64}" class="sec-photo" alt="Spotlight Photo" />{cap2}</div>'

    subhead_html = f'<div class="subheadline">{esc(subheadline)}</div>' if subheadline.strip() else ""
    quote_block = f'<blockquote class="pull-quote no-break">“{esc(pull_quote.strip())}”</blockquote>' if pull_quote.strip() else ""
    paragraphs_html = "".join(f"<p>{esc(p.strip())}</p>" for p in body_text.split("\n") if p.strip())
    spotlight_paras_html = "".join(f"<p>{esc(p.strip())}</p>" for p in spotlight_body.split("\n") if p.strip())
    bites_html = "".join(f"<li>{esc(b.strip())}</li>" for b in quick_bites if b.strip())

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

    valid_briefs = [b for b in sector_briefs if b.get("title") or b.get("text")]
    briefs_rows_html = ""
    for i in range(0, len(valid_briefs), 2):
        b1 = valid_briefs[i]
        if i + 1 < len(valid_briefs):
            b2 = valid_briefs[i + 1]
            briefs_rows_html += f"""
            <tr class="no-break">
                <td class="brief-cell">
                    <div class="brief-title">{esc(b1.get('title', ''))}</div>
                    <p class="brief-text">{esc(b1.get('text', ''))}</p>
                </td>
                <td class="brief-gap"></td>
                <td class="brief-cell">
                    <div class="brief-title">{esc(b2.get('title', ''))}</div>
                    <p class="brief-text">{esc(b2.get('text', ''))}</p>
                </td>
            </tr>
            """
        else:
            briefs_rows_html += f"""
            <tr class="no-break">
                <td colspan="3" class="brief-cell brief-full">
                    <div class="brief-title">{esc(b1.get('title', ''))}</div>
                    <p class="brief-text">{esc(b1.get('text', ''))}</p>
                </td>
            </tr>
            """

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8" />
        <style>
            * {{ box-sizing: border-box; }}
            @page {{
                size: A4 portrait;
                margin: 5.5mm 7.5mm;
            }}
            body {{
                margin: 0;
                padding: 0;
                background: #F4F1EA;
                color: #111111;
                font-family: 'Liberation Serif', Georgia, 'Times New Roman', serif;
                -webkit-print-color-adjust: exact;
                print-color-adjust: exact;
            }}
            .no-break {{
                break-inside: avoid;
                page-break-inside: avoid;
            }}
            .masthead-table {{
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 3px;
            }}
            .logo-cell {{
                width: 48px;
                vertical-align: middle;
                padding-right: 10px;
            }}
            .masthead-logo {{
                width: 40px;
                height: 40px;
                object-fit: contain;
                display: block;
            }}
            .masthead-title {{
                font-weight: 900;
                font-size: 24px;
                letter-spacing: 0.3px;
                line-height: 1.02;
                margin: 0;
                color: #0D0D0D;
                text-align: center;
            }}
            .masthead-sub {{
                font-size: 9.5px;
                color: #2B2B2B;
                margin: 2px 0 0 0;
                text-align: center;
            }}
            .meta-bar {{
                border-top: 1.5px solid #1A1A1A;
                border-bottom: 1px solid #1A1A1A;
                text-align: center;
                padding: 2.5px 0;
                font-size: 9.2px;
                color: #1A1A1A;
            }}
            .kpi-table {{
                width: 100%;
                border-collapse: collapse;
                border-bottom: 1.5px solid #1A1A1A;
                background: #ECE8DD;
                margin-bottom: 7px;
            }}
            .kpi-table td {{
                padding: 3px 6px;
                font-size: 8.6px;
                color: #111111;
                border-right: 1px solid #C8C3B6;
            }}
            .kpi-table td:last-child {{ border-right: none; }}
            .kpi-table strong {{ color: #8B1E1E; }}
            .two-col-table {{
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 6px;
            }}
            .left-col {{
                width: 63%;
                vertical-align: top;
                padding-right: 10px;
                border-right: 1.2px solid #2A2A2A;
            }}
            .right-col {{
                width: 37%;
                vertical-align: top;
                padding-left: 10px;
            }}
            .sec-label {{
                font-weight: 700;
                font-size: 8.8px;
                letter-spacing: 0.5px;
                text-transform: uppercase;
                margin: 0 0 3px 0;
                color: #111111;
            }}
            .headline {{
                font-weight: 900;
                font-size: 18.5px;
                line-height: 1.06;
                margin: 0 0 3px 0;
                color: #0D0D0D;
            }}
            .subheadline {{
                font-size: 9px;
                font-style: italic;
                color: #333333;
                margin: 0 0 5px 0;
                line-height: 1.25;
            }}
            .story-photo-wrap {{ margin: 0 0 5px 0; }}
            .story-photo {{
                width: 100%;
                height: 82px;
                object-fit: cover;
                border: 1px solid #222222;
                display: block;
            }}
            .photo-caption {{ font-size: 7.4px; font-style: italic; color: #444444; margin-top: 1px; }}
            .pull-quote {{
                margin: 4px 0 5px 0;
                padding: 3.5px 8px;
                border-left: 2.5px solid #8B1E1E;
                font-style: italic;
                font-size: 9.5px;
                line-height: 1.22;
                background: #ECE8DD;
            }}
            .story-body p {{
                font-size: 8.5px;
                line-height: 1.3;
                margin: 0 0 4px 0;
                text-align: justify;
                color: #181818;
            }}
            .takeaway-box {{
                border: 1.2px solid #1A1A1A;
                padding: 4.5px 8px;
                margin-top: 4px;
                background-color: #ECE8DD;
            }}
            .takeaway-box .sec-label {{ margin-bottom: 2px; font-size: 8.2px; }}
            .takeaway-box p {{ font-size: 8.4px; font-style: italic; line-height: 1.25; margin: 0; }}
            .chart-img {{ width: 100%; height: auto; display: block; margin-bottom: 3px; }}
            .right-rule {{ border: none; border-top: 1px solid #2A2A2A; margin: 5px 0; }}
            .right-list {{ padding-left: 12px; margin: 0; }}
            .right-list li {{ font-size: 8.3px; line-height: 1.24; margin-bottom: 3px; }}
            .analytics-table {{
                width: 100%;
                border-collapse: collapse;
                border-top: 1.5px solid #1A1A1A;
                border-bottom: 1.2px solid #1A1A1A;
                padding-top: 5px;
                margin-bottom: 6px;
            }}
            .analytics-left {{
                width: 50%;
                vertical-align: top;
                padding-right: 9px;
                padding-top: 4px;
                border-right: 1.2px solid #2A2A2A;
            }}
            .analytics-right {{
                width: 50%;
                vertical-align: top;
                padding-left: 9px;
                padding-top: 4px;
            }}
            .spotlight-table {{
                width: 100%;
                border-collapse: collapse;
                border-bottom: 1.2px solid #1A1A1A;
                margin-bottom: 6px;
            }}
            .spot-photo-td {{
                width: 28%;
                vertical-align: top;
                padding-right: 10px;
                padding-bottom: 5px;
            }}
            .spot-text-td {{
                width: 72%;
                vertical-align: top;
                padding-bottom: 5px;
            }}
            .sec-photo {{
                width: 100%;
                height: 64px;
                object-fit: cover;
                border: 1px solid #222222;
                display: block;
            }}
            .spotlight-head {{
                font-weight: 900;
                font-size: 11px;
                line-height: 1.12;
                margin: 0 0 2.5px 0;
                color: #0D0D0D;
            }}
            .spot-text-td p {{
                font-size: 8.3px;
                line-height: 1.26;
                margin: 0 0 3px 0;
                text-align: justify;
            }}
            .briefs-table {{
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 6px;
            }}
            .brief-cell {{
                width: 49%;
                vertical-align: top;
                border-top: 1px solid #B5B0A2;
                padding: 3px 4px 2px 4px;
            }}
            .brief-gap {{ width: 2%; }}
            .brief-full {{ width: 100%; }}
            .brief-title {{
                font-weight: 700;
                font-size: 8.2px;
                text-transform: uppercase;
                color: #8B1E1E;
                margin-bottom: 1px;
            }}
            .brief-text {{
                font-size: 8px;
                line-height: 1.22;
                margin: 0;
                text-align: justify;
                color: #1D1D1D;
            }}
            .playbook-box {{
                border: 1.2px solid #1A1A1A;
                background: #ECE8DD;
                padding: 5px 8px;
                margin-bottom: 5px;
            }}
            .pb-table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 2px;
            }}
            .pb-td {{
                width: 33.33%;
                vertical-align: top;
                border-left: 2px solid #8B1E1E;
                padding: 0 6px;
            }}
            .pb-head {{ font-size: 8px; font-weight: 700; text-transform: uppercase; color: #8B1E1E; margin-bottom: 1px; }}
            .pb-body {{ font-size: 8px; line-height: 1.22; margin: 0; color: #181818; }}
            .footer {{
                border-top: 1.2px solid #1A1A1A;
                padding-top: 3px;
                font-size: 7.8px;
                line-height: 1.2;
                color: #1A1A1A;
            }}
        </style>
    </head>
    <body>
        <div class="no-break">
            <table class="masthead-table">
                <tr>
                    {f'<td class="logo-cell">{logo_img_tag}</td>' if logo_img_tag else ''}
                    <td>
                        <h1 class="masthead-title">{esc(masthead)}</h1>
                        <p class="masthead-sub">{esc(subtitle)}</p>
                    </td>
                </tr>
            </table>

            <div class="meta-bar">{esc(meta_bar)}</div>

            <table class="kpi-table">
                <tr>
                    <td>RISK LEVEL: <strong>{esc(kpi_strip.get('risk_level', 'ELEVATED'))}</strong></td>
                    <td>TOP MODE: <strong>{esc(kpi_strip.get('top_mode', 'Maritime'))}</strong></td>
                    <td>CHOKEPOINT: <strong>{esc(kpi_strip.get('primary_chokepoint', 'Global Corridors'))}</strong></td>
                    <td>SIGNALS: <strong>{esc(str(kpi_strip.get('articles', 'N/A')))}</strong></td>
                </tr>
            </table>
        </div>

        <table class="two-col-table no-break">
            <tr>
                <td class="left-col">
                    <div class="sec-label">MAIN STORY — MACRO SYNTHESIS</div>
                    <h2 class="headline">{esc(headline)}</h2>
                    {subhead_html}
                    {lead_photo_block}
                    {quote_block}
                    <div class="story-body">{paragraphs_html}</div>
                    <div class="takeaway-box">
                        <div class="sec-label">STRATEGIC TAKEAWAY</div>
                        <p>{esc(takeaway_text)}</p>
                    </div>
                </td>
                <td class="right-col">
                    <div class="sec-label">BY THE NUMBERS — MARKET MOVES</div>
                    <img src="data:image/png;base64,{chart_moves_b64}" class="chart-img" alt="Market Moves" />
                    <hr class="right-rule" />
                    <div class="sec-label">QUICK BITES</div>
                    <ul class="right-list">{bites_html}</ul>
                    <hr class="right-rule" />
                    <div class="sec-label">RISK WATCHLIST</div>
                    <ul class="right-list">{watch_html}</ul>
                </td>
            </tr>
        </table>

        <table class="analytics-table no-break">
            <tr>
                <td class="analytics-left">
                    <div class="sec-label">DISRUPTION SEVERITY BY MODE (1–10)</div>
                    <img src="data:image/png;base64,{chart_sev_b64}" class="chart-img" alt="Severity Index" />
                </td>
                <td class="analytics-right">
                    <div class="sec-label">IMPACT HORIZON (1M / 3M / 6M+)</div>
                    <img src="data:image/png;base64,{chart_hor_b64}" class="chart-img" alt="Impact Horizon" />
                </td>
            </tr>
        </table>

        <table class="spotlight-table no-break">
            <tr>
                <td class="spot-photo-td">
                    <div class="sec-label">WAR GAME DIGEST</div>
                    {sec_photo_block}
                </td>
                <td class="spot-text-td">
                    <h3 class="spotlight-head">{esc(spotlight_title)}</h3>
                    {spotlight_paras_html}
                </td>
            </tr>
        </table>

        <div class="no-break">
            <div class="sec-label">COMPLETE 5-VECTOR ARCHIVE DIGEST</div>
            <table class="briefs-table">
                {briefs_rows_html}
            </table>
        </div>

        <div class="playbook-box no-break">
            <div class="sec-label" style="margin-bottom:2px;">EXECUTIVE MITIGATION PLAYBOOK (WAR GAME ACTION PLAN)</div>
            <table class="pb-table">
                <tr>
                    <td class="pb-td">
                        <div class="pb-head">Immediate (30 Days)</div>
                        <p class="pb-body">{esc(playbook.get('immediate_30d', ''))}</p>
                    </td>
                    <td class="pb-td">
                        <div class="pb-head">Tactical (90 Days)</div>
                        <p class="pb-body">{esc(playbook.get('tactical_90d', ''))}</p>
                    </td>
                    <td class="pb-td">
                        <div class="pb-head">Structural (180 Days)</div>
                        <p class="pb-body">{esc(playbook.get('structural_180d', ''))}</p>
                    </td>
                </tr>
            </table>
        </div>

        <div class="footer no-break">
            <strong>REFERENCES:</strong> {esc(references_text)}
        </div>
    </body>
    </html>
    """

def render_newsletter_pdf_bytes(html_str):
    return weasyprint.HTML(string=html_str).write_pdf()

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

            # --- TAB 3: NEWSLETTER STUDIO ---
            with tab_newsletter:
                st.markdown("#### 📰 The A.S.E.R.K.A.R. Weekly — 1-Page Meta-Synthesis Broadsheet")
                latest_rep = cycles_dict[selected_cycle][0] if cycles_dict[selected_cycle] else {}
                draft_key = f"nl_1p_draft_{selected_cycle}"

                if draft_key not in st.session_state:
                    raw_master = latest_rep.get("master_report", "").replace("#", "").replace("*", "")
                    st.session_state[draft_key] = {
                        "risk_level": "ELEVATED",
                        "top_mode": "Maritime & Air",
                        "primary_chokepoint": "Middle East / US Ports",
                        "lead_photo_theme": "Maritime Ports",
                        "secondary_photo_theme": "Rail Freight",
                        "headline": "Global Freight Enters Structural Realignment",
                        "subheadline": "Compounding maritime rerouting, air cargo shifts, and customs friction reshape trade.",
                        "pull_quote": "Multi-modal contingency routing is now essential as corridor volatility becomes structural.",
                        "body_paragraphs": " ".join(raw_master.split()[:105]) if raw_master.strip() else "Click 'Auto-Fill 1-Page Meta-Synthesis with AI' above to synthesize this cycle's Disruption Archive and War Game data onto a single page.",
                        "strategic_takeaway": "Diversify port pairings immediately, pre-book cold chain rail/air capacity, and enforce dual-carrier SLAs.",
                        "quick_bites": [
                            "Riyadh air cargo capacity -34%",
                            "Port Houston steel imports +54%",
                            "Hi-tech air freight +22% YoY"
                        ],
                        "watchlist": [
                            "High: Maritime Chokepoints — Rerouting & charter spikes",
                            "Med: Customs & Trade — Compliance delays",
                            "Watch: Cold Chain & Fuel — Margin pressure"
                        ],
                        "spotlight_title": "War Game Digest (1–6M Outlook)",
                        "spotlight_body": "Near-term disruptions hit maritime chokepoints, air bellyhold capacity, and customs clearance, while 3–6 month risks test railcar availability and cold chain margins across freight lanes.",
                        "sector_briefs": [
                            {"title": "1. Geopolitics & Trade", "text": "Tariff shifts and customs enforcement heighten cross-border compliance demands."},
                            {"title": "2. Climate & Disasters", "text": "Seasonal weather and corridor climate risks require proactive buffer routing."},
                            {"title": "3. Logistics & Infra", "text": "Port congestion, rail intermodal shifts, and air capacity shape transit times."},
                            {"title": "4. Labor & Economics", "text": "Freight rates, fuel surcharges, and labor tightness pressure operating margins."},
                            {"title": "5. Health & Safety", "text": "Cold chain integrity, safety standards, and regulatory rules remain critical."}
                        ],
                        "playbook": {
                            "immediate_30d": "Audit high-risk corridor shipments and lock in backup capacity.",
                            "tactical_90d": "Pre-book intermodal rail and cold drayage ahead of peak demand.",
                            "structural_180d": "Diversify single-source suppliers and expand end-to-end visibility."
                        },
                        "market_moves": [
                            {"label": "Riyadh Air", "value": -34},
                            {"label": "Houston Steel", "value": 54},
                            {"label": "Hi-Tech Air", "value": 22},
                            {"label": "Railcar Fleet", "value": -8}
                        ],
                        "severity_index": {"Maritime": 8, "Rail": 6, "Air Cargo": 8, "Road/Drayage": 5, "Cold Chain": 7},
                        "impact_horizon": {"Short-Term (1M)": 5, "Medium-Term (3M)": 4, "Structural (6M+)": 3},
                        "references": "1. FreightWaves  2. The Loadstar  3. Supply Chain Dive  4. Railway-News  5. Logistics Management"
                    }

                if st.button("✨ Auto-Fill 1-Page Meta-Synthesis with AI", type="primary"):
                    api_key = get_gemini_api_key()
                    if not api_key:
                        st.error("GEMINI_API_KEY not found in Streamlit Secrets.")
                    else:
                        with st.spinner("Synthesizing full archive & War Game onto a single broadsheet page..."):
                            try:
                                st.session_state[draft_key] = ai_draft_newsletter(latest_rep, api_key)
                                st.session_state.pop(f"pdf_bytes_{selected_cycle}", None)
                                st.success("1-page broadsheet drafted from live intelligence!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Auto-draft failed: {str(e)}")

                draft = st.session_state[draft_key]
                theme_names = list(EDITORIAL_PHOTOS.keys())

                col_edit, col_prev = st.columns([1.05, 2])
                with col_edit:
                    st.subheader("✏️ Edit Broadsheet")
                    masthead_txt = st.text_input("Masthead:", "THE A.S.E.R.K.A.R. WEEKLY")
                    subtitle_txt = st.text_input("Subtitle:", "Anticipatory Supply-chain Engine for Risk & Automated Resilience")
                    meta_txt = st.text_input("Edition Bar:", f"Vol. 1 | Weekly Intelligence Broadsheet | {selected_cycle}")

                    with st.expander("1. KPI Strip & Main Story", expanded=True):
                        kpi_risk = st.text_input("Risk Level:", draft.get("risk_level", "ELEVATED"))
                        kpi_mode = st.text_input("Top Mode:", draft.get("top_mode", "Maritime & Air"))
                        kpi_choke = st.text_input("Primary Chokepoint:", draft.get("primary_chokepoint", "Global"))
                        headline_txt = st.text_input("Headline:", draft.get("headline", ""))
                        subheadline_txt = st.text_input("Sub-headline:", draft.get("subheadline", ""))
                        quote_txt = st.text_input("Pull Quote:", draft.get("pull_quote", ""))
                        body_txt = st.text_area("Main Story Body:", draft.get("body_paragraphs", ""), height=140)
                        takeaway_txt = st.text_area("Strategic Takeaway:", draft.get("strategic_takeaway", ""), height=65)

                    with st.expander("2. Relevant Pictures (Lead & War Game)"):
                        scraped_imgs = latest_rep.get("article_images", [])
                        default_lead_idx = theme_names.index(draft.get("lead_photo_theme", "Maritime Ports")) if draft.get("lead_photo_theme") in theme_names else 0
                        default_sec_idx = theme_names.index(draft.get("secondary_photo_theme", "Rail Freight")) if draft.get("secondary_photo_theme") in theme_names else 1

                        st.markdown("**Lead Story Photo**")
                        lead_theme = st.selectbox("Auto-Matched Lead Photo:", theme_names, index=default_lead_idx)
                        lead_photo_b64 = fetch_url_as_b64(EDITORIAL_PHOTOS[lead_theme]["url"])
                        lead_cap_default = EDITORIAL_PHOTOS[lead_theme]["caption"]

                        if scraped_imgs:
                            rss_opts = ["Use Auto-Matched Photo"] + [f"{im['source']}: {im['title']}" for im in scraped_imgs]
                            rss_pick = st.selectbox("Or Pick Scraped RSS Photo:", range(len(rss_opts)), format_func=lambda i: rss_opts[i])
                            if rss_pick > 0:
                                sel = scraped_imgs[rss_pick - 1]
                                fetched = fetch_url_as_b64(sel["url"])
                                if fetched:
                                    lead_photo_b64 = fetched
                                    lead_cap_default = f"Photo: {sel['title']} ({sel['source']})"

                        up_lead = st.file_uploader("Or Upload Custom Lead Photo:", type=["png", "jpg", "jpeg"], key="up_lead")
                        if up_lead:
                            lead_photo_b64 = base64.b64encode(up_lead.getvalue()).decode()
                        lead_cap_txt = st.text_input("Lead Photo Caption:", lead_cap_default)

                        st.divider()
                        st.markdown("**War Game Spotlight Photo**")
                        sec_theme = st.selectbox("Auto-Matched Spotlight Photo:", theme_names, index=default_sec_idx)
                        sec_photo_b64 = fetch_url_as_b64(EDITORIAL_PHOTOS[sec_theme]["url"])
                        sec_cap_default = EDITORIAL_PHOTOS[sec_theme]["caption"]
                        up_sec = st.file_uploader("Or Upload Custom Spotlight Photo:", type=["png", "jpg", "jpeg"], key="up_sec")
                        if up_sec:
                            sec_photo_b64 = base64.b64encode(up_sec.getvalue()).decode()
                        sec_cap_txt = st.text_input("Spotlight Photo Caption:", sec_cap_default)

                    with st.expander("3. Right Column (Quick Bites & Watchlist)"):
                        qbs = list(draft.get("quick_bites", []))
                        while len(qbs) < 3: qbs.append("")
                        edited_qbs = [st.text_input(f"Quick Bite {i+1}:", qbs[i], key=f"qb_{i}") for i in range(3)]

                        wls = list(draft.get("watchlist", []))
                        while len(wls) < 3: wls.append("")
                        edited_wls = [st.text_input(f"Watchlist {i+1}:", wls[i], key=f"wl_{i}") for i in range(3)]

                    with st.expander("4. War Game Digest & 5 Archive Vectors"):
                        spot_title = st.text_input("War Game Digest Title:", draft.get("spotlight_title", ""))
                        spot_body = st.text_area("War Game Digest Body:", draft.get("spotlight_body", ""), height=85)
                        briefs = draft.get("sector_briefs", [])
                        edited_briefs = []
                        for idx, b in enumerate(briefs[:5]):
                            bt = st.text_input(f"Vector {idx+1} Title:", b.get("title", ""), key=f"bt_{idx}")
                            bx = st.text_area(f"Vector {idx+1} Summary:", b.get("text", ""), height=55, key=f"bx_{idx}")
                            edited_briefs.append({"title": bt, "text": bx})

                    with st.expander("5. Mitigation Playbook & References"):
                        pb = draft.get("playbook", {})
                        pb_30 = st.text_input("Immediate (30 Days):", pb.get("immediate_30d", ""))
                        pb_90 = st.text_input("Tactical (90 Days):", pb.get("tactical_90d", ""))
                        pb_180 = st.text_input("Structural (180 Days):", pb.get("structural_180d", ""))
                        ref_txt = st.text_input("References Footer:", draft.get("references", ""))

                with col_prev:
                    chart_moves_b64 = render_market_moves_chart(draft.get("market_moves", []))
                    chart_sev_b64 = render_severity_chart(draft.get("severity_index", {}))
                    chart_hor_b64 = render_horizon_chart(draft.get("impact_horizon", {}))

                    kpi_data = {
                        "risk_level": kpi_risk,
                        "top_mode": kpi_mode,
                        "primary_chokepoint": kpi_choke,
                        "articles": latest_rep.get("articles_analyzed", "N/A")
                    }

                    file_base = f"ASERKAR_Weekly_{selected_cycle.replace(' ', '_')}"
                    newspaper_html = build_editorial_newspaper_html(
                        masthead=masthead_txt,
                        subtitle=subtitle_txt,
                        meta_bar=meta_txt,
                        kpi_strip=kpi_data,
                        headline=headline_txt,
                        subheadline=subheadline_txt,
                        pull_quote=quote_txt,
                        body_text=body_txt,
                        takeaway_text=takeaway_txt,
                        quick_bites=edited_qbs,
                        watchlist_items=edited_wls,
                        spotlight_title=spot_title,
                        spotlight_body=spot_body,
                        sector_briefs=edited_briefs,
                        playbook={"immediate_30d": pb_30, "tactical_90d": pb_90, "structural_180d": pb_180},
                        references_text=ref_txt,
                        chart_moves_b64=chart_moves_b64,
                        chart_sev_b64=chart_sev_b64,
                        chart_hor_b64=chart_hor_b64,
                        logo_b64=logo_base64,
                        lead_photo_b64=lead_photo_b64,
                        lead_photo_caption=lead_cap_txt,
                        sec_photo_b64=sec_photo_b64,
                        sec_photo_caption=sec_cap_txt
                    )

                    pdf_key = f"pdf_bytes_{selected_cycle}"
                    if st.button("📄 Build 1-Page PDF", type="primary", use_container_width=True):
                        with st.spinner("Generating single-page PDF..."):
                            try:
                                st.session_state[pdf_key] = render_newsletter_pdf_bytes(newspaper_html)
                            except Exception as e:
                                st.error(f"PDF build failed: {str(e)}")

                    if pdf_key in st.session_state and st.session_state[pdf_key]:
                        st.download_button(
                            label="⬇️ Download 1-Page PDF File",
                            data=st.session_state[pdf_key],
                            file_name=f"{file_base}.pdf",
                            mime="application/pdf",
                            use_container_width=True
                        )

                    components.html(newspaper_html, height=1120, scrolling=True)

            # --- TAB 4: SEARCH & QUERY ---
            with tab_search:
                st.markdown("#### Search & Query Intelligence Archive")
                st.caption("Instantly pull matching lines by keyword or ask AI to synthesize insights across archived cycles.")

                st.subheader("1. Instant Keyword Search")
                s_col1, s_col2, s_col3 = st.columns([2, 1, 1])
                with s_col1:
                    kw_query = st.text_input("Search keyword or phrase:", placeholder="e.g., Hormuz, cold chain, drayage, rail, tariffs...")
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
                ai_question = st.text_input("Ask a question across your archived intelligence:", placeholder="e.g., Summarize all cold chain risks and mitigation strategies reported so far.")
                ai_scope = st.radio("AI Context Scope:", ["Selected Cycle Only", "Latest 5 Reports (Cross-Cycle)"], horizontal=True)

                if st.button("Ask A.S.E.R.K.A.R. AI", type="primary"):
                    if not ai_question.strip():
                        st.warning("Please enter a question first.")
                    else:
                        api_key = get_gemini_api_key()
                        if not api_key:
                            st.error("GEMINI_API_KEY not found in Streamlit Secrets.")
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
                active_count = sum(1 for ch in channels if ch.get("enabled", True))
                st.subheader("📡 Monitored News Channels")
                st.caption(f"**{active_count} of {len(channels)} channels currently enabled**")

                updated_channels = []
                indices_to_delete = set()

                for idx, ch in enumerate(channels):
                    c_toggle, c_url, c_del = st.columns([2, 4, 0.7])
                    with c_toggle:
                        is_on = st.toggle(ch.get("name", f"Channel {idx+1}"), value=ch.get("enabled", True), key=f"ch_toggle_{idx}")
                    with c_url:
                        st.caption(ch.get("url", ""))
                    with c_del:
                        if st.button("🗑️", key=f"ch_del_{idx}", help="Remove this channel"):
                            indices_to_delete.add(idx)
                    updated_channels.append({"name": ch.get("name", f"Channel {idx+1}"), "url": ch.get("url", ""), "enabled": is_on})

                if indices_to_delete:
                    st.session_state.ui_config["channels"] = [ch for i, ch in enumerate(updated_channels) if i not in indices_to_delete]
                    save_ui_config(cfg_path, st.session_state.ui_config)
                    st.rerun()

                with st.expander("➕ Add a New News Channel"):
                    new_name = st.text_input("Source Name", placeholder="e.g., Reuters Supply Chain")
                    new_url = st.text_input("RSS Feed URL", placeholder="https://...")
                    if st.button("Add Channel"):
                        if new_name.strip() and new_url.strip():
                            updated_channels.append({"name": new_name.strip(), "url": new_url.strip(), "enabled": True})
                            st.session_state.ui_config["channels"] = updated_channels
                            save_ui_config(cfg_path, st.session_state.ui_config)
                            st.success(f"Added '{new_name.strip()}'!")
                            st.rerun()
                        else:
                            st.warning("Please provide both a Source Name and an RSS Feed URL.")

                st.divider()
                st.subheader("🏷️ Filter Keywords")
                current_kw_str = ", ".join(cfg.get("target_keywords", []))
                updated_kw = st.text_area("Keywords (comma-separated):", value=current_kw_str, height=150)

                btn_col1, btn_col2 = st.columns([1, 1])
                with btn_col1:
                    if st.button("💾 Save Configuration", type="primary"):
                        parsed_kw = [k.strip().lower() for k in updated_kw.split(",") if k.strip()]
                        st.session_state.ui_config = {"channels": updated_channels, "target_keywords": parsed_kw}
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
