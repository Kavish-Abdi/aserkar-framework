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
        "url": "https://images.unsplash.com/photo-1494412574643-ff11b0a5c1c3?w=1200&q=85&auto=format&fit=crop",
        "caption": "Container vessel operations and port terminal congestion across major maritime trade lanes."
    },
    "Rail Freight": {
        "url": "https://images.unsplash.com/photo-1474487548417-781cb71495f3?w=1200&q=85&auto=format&fit=crop",
        "caption": "Intermodal rail corridors facing capacity and scheduling pressures across key freight hubs."
    },
    "Air Cargo": {
        "url": "https://images.unsplash.com/photo-1570710891163-6d3b5c47248b?w=1200&q=85&auto=format&fit=crop",
        "caption": "Global air freight capacity tightening amid peak season demand and regional airspace disruptions."
    },
    "Warehouse & AI": {
        "url": "https://images.unsplash.com/photo-1586528116311-ad8dd3c8310d?w=1200&q=85&auto=format&fit=crop",
        "caption": "Modern distribution hubs accelerating automation and digital inventory visibility."
    },
    "Road & Cold Chain": {
        "url": "https://images.unsplash.com/photo-1601584115197-04ecc0da31d7?w=1200&q=85&auto=format&fit=crop",
        "caption": "Long-haul trucking and temperature-controlled fleets navigating fuel and regulatory headwinds."
    }
}

# --- HEADER SECTION ---
def get_base64_image(image_path):
    if image_path and os.path.isfile(image_path):
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    return None

def find_smart_image(preferred_names):
    search_dirs = [
        "aserkar framework",
        "aserkar_framework",
        ".",
        "assets",
        "images",
        "photos",
        "img",
        "static",
        "data"
    ]
    exts = [".jpg", ".jpeg", ".png", ".webp", ".JPG", ".JPEG", ".PNG", ".WEBP"]

    for d in search_dirs:
        if not os.path.isdir(d):
            continue
        for name in preferred_names:
            p = os.path.join(d, name) if d != "." else name
            if os.path.isfile(p):
                return p

    stems = [os.path.splitext(n)[0].lower() for n in preferred_names]
    for d in search_dirs:
        if not os.path.isdir(d):
            continue
        try:
            files = os.listdir(d)
        except OSError:
            continue
        for fname in files:
            fpath = os.path.join(d, fname) if d != "." else fname
            if not os.path.isfile(fpath):
                continue
            low = fname.lower()
            for stem in stems:
                if low == stem or low.startswith(stem + "."):
                    return fpath
                for ext in exts:
                    if low == f"{stem}{ext.lower()}":
                        return fpath
    return None

logo_base64 = get_base64_image(find_smart_image(["logo1.png", "logo.png"]))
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
        r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and r.content:
            return base64.b64encode(r.content).decode()
    except Exception:
        pass
    return None

# --- UNLIMITED-DETAIL REAL-NEWSPAPER AI META-SYNTHESIS ---
def ai_draft_newsletter(report_obj, api_key):
    master_txt = report_obj.get("master_report", "")
    wg_txt = extract_wargame_text(report_obj.get("wargame_scenario", ""))
    prompt = f"""
    You are the Chief Editor of 'THE A.S.E.R.K.A.R. WEEKLY', an authoritative global supply chain newspaper.
    Read the ENTIRE Weekly Disruption Report and War Game Scenario below and synthesize them into a rich, comprehensive newspaper edition.
    Your reader may NOT have access to the framework dashboard—so provide full, self-contained journalistic context, specific corridors, numbers, company/policy developments, causal impacts, and operational takeaways without cutting corners.

    CRITICAL RULES:
    1. NO WORD-COUNT CAPS ON THE NEWS BODY: Do NOT artificially truncate or compress the news body, War Game digest, or 5-vector archive briefs. Write thorough, detailed, multi-paragraph newspaper reporting covering all major findings from the week's report and War Game.
    2. DO NOT put any boilerplate framework introduction inside "body_paragraphs". Instead, place a concise 1-sentence summary of the report's scope (covering global supply chain disruptions, regulatory shifts, macro forces, and tech across Railway Infrastructure, FMCG Packaged Foods, Cold Chain, Warehouse Automation, and Maritime Ports) inside "exec_summary".
    3. Keep "label" in "market_moves" concise (max 15 chars) so chart labels never collide.
    4. Pick DIFFERENT themes for "lead_photo_theme" and "secondary_photo_theme".
    5. Never use the '$' symbol; write 'USD ' instead.

    Return STRICTLY a valid raw JSON object (no markdown fences, no commentary) with these exact keys:
    {{
      "risk_level": "HIGH" or "ELEVATED" or "MODERATE",
      "top_mode": "e.g. Maritime & Air Cargo",
      "primary_chokepoint": "e.g. Strait of Hormuz / US Ports",
      "lead_photo_theme": "Maritime Ports" or "Rail Freight" or "Air Cargo" or "Warehouse & AI" or "Road & Cold Chain",
      "secondary_photo_theme": "Maritime Ports" or "Rail Freight" or "Air Cargo" or "Warehouse & AI" or "Road & Cold Chain",
      "exec_summary": "A tight, summarized 1-sentence overview (under 28 words) of global logistics disruptions, regulatory/macro shifts, and tech developments across rail, FMCG, cold chain, warehouses, and maritime ports.",
      "headline": "Authoritative newspaper headline capturing the week's core supply chain story",
      "subheadline": "Detailed 1-sentence deck explaining the cross-mode operational stakes",
      "pull_quote": "Sharp analytical quote summarizing the week's central supply chain tension",
      "body_paragraphs": "Rich, thorough, multi-paragraph newspaper reporting separated by double newlines (\\n\\n) with NO word-count cap—covering all major trade/tariff shifts, maritime & port bottlenecks, rail & air cargo developments, cold chain/FMCG impacts, and warehouse automation/cybersecurity in full journalistic detail so an outside reader gets the complete story.",
      "strategic_takeaway": "Detailed executive action directive explaining what shippers and supply chain leaders should do right now and why.",
      "quick_bites": [
        "Detailed factual brief 1 with figures/corridor",
        "Detailed factual brief 2 with figures/corridor",
        "Detailed factual brief 3 with figures/corridor",
        "Detailed factual brief 4 with figures/corridor",
        "Detailed factual brief 5 with figures/corridor"
      ],
      "watchlist": [
        "High: Risk 1 — specific corridor, trigger, and operational impact",
        "High: Risk 2 — specific corridor, trigger, and operational impact",
        "Med: Risk 3 — specific corridor, trigger, and operational impact",
        "Watch: Risk 4 — specific corridor, trigger, and operational impact"
      ],
      "spotlight_title": "War Game Scenario Digest: Multi-Horizon Industry Impact",
      "spotlight_body": "Thorough, detailed paragraphs separated by double newlines (\\n\\n) explaining all affected industries, transit/capacity impacts, and cascading risks from the War Game scenario across 1-to-6-month horizons.",
      "sector_briefs": [
        {{"title": "1. Geopolitics & Trade Policy", "text": "Thorough, detailed summary covering all tariffs, trade rules, customs enforcement, and geopolitical shifts from this cycle."}},
        {{"title": "2. Natural Disasters & Climate", "text": "Thorough, detailed summary covering all weather, climate, and seasonal corridor disruptions from this cycle."}},
        {{"title": "3. Logistics & Infrastructure", "text": "Thorough, detailed summary covering maritime ports, rail freight, air cargo, roads, and warehouse infrastructure from this cycle."}},
        {{"title": "4. Labor & Economic Factors", "text": "Thorough, detailed summary covering freight rates, fuel costs, inflation, and labor dynamics from this cycle."}},
        {{"title": "5. Public Health & Safety", "text": "Thorough, detailed summary covering cold chain integrity, safety standards, and regulatory compliance from this cycle."}}
      ],
      "playbook": {{
        "immediate_30d": "Detailed immediate 30-day mitigation action and expected operational effect.",
        "tactical_90d": "Detailed tactical 90-day capacity/routing action and expected operational effect.",
        "structural_180d": "Detailed structural 180-day resilience/sourcing action and expected operational effect."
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
      "references": "Full numbered list of primary publications cited across both reports."
    }}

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

# --- COMPACT HIGH-DEFINITION (300 DPI) COLLISION-FREE CHARTS ---
PAPER_HEX = "#F4F1EA"
CHART_DPI = 300

def render_market_moves_chart(moves_list):
    fig, ax = plt.subplots(figsize=(3.5, 1.65), dpi=CHART_DPI)
    fig.patch.set_facecolor(PAPER_HEX)
    ax.set_facecolor(PAPER_HEX)

    labels = [str(m["label"])[:16] for m in moves_list]
    vals = [float(m["value"]) for m in moves_list]
    colors = ["#8B1E1E" if v < 0 else "#1B4332" for v in vals]

    bars = ax.barh(labels, vals, color=colors, height=0.5)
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
    fig.savefig(buf, format="png", facecolor=PAPER_HEX, dpi=CHART_DPI, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()

def render_severity_chart(severity_dict):
    fig, ax = plt.subplots(figsize=(3.6, 1.45), dpi=CHART_DPI)
    fig.patch.set_facecolor(PAPER_HEX)
    ax.set_facecolor(PAPER_HEX)

    modes = list(severity_dict.keys())
    scores = [float(severity_dict[m]) for m in modes]
    colors = ["#8B1E1E" if s >= 8 else ("#B45309" if s >= 6 else "#2D3748") for s in scores]

    bars = ax.barh(modes, scores, color=colors, height=0.5)
    ax.set_xlim(0, 12.2)
    ax.invert_yaxis()
    ax.grid(axis="x", linestyle="--", linewidth=0.5, color="#CFCBC0")
    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#555555")
    ax.tick_params(axis="both", labelsize=7.2, colors="#1A1A1A")
    ax.set_xlabel("Severity Score (1–10)", fontsize=6.5, color="#333333")

    for bar, s in zip(bars, scores):
        ax.text(s + 0.3, bar.get_y() + bar.get_height() / 2, f"{s:.0f}/10", va="center", ha="left", fontsize=7, fontweight="bold", color="#111111")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=PAPER_HEX, dpi=CHART_DPI, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()

def render_horizon_chart(horizon_dict):
    fig, ax = plt.subplots(figsize=(3.6, 1.45), dpi=CHART_DPI)
    fig.patch.set_facecolor(PAPER_HEX)
    ax.set_facecolor(PAPER_HEX)

    labels = list(horizon_dict.keys())
    counts = [int(horizon_dict[k]) for k in labels]
    max_c = max(counts + [1])
    colors = ["#1A1A1A", "#5C5C5C", "#8B1E1E"]

    bars = ax.bar(labels, counts, color=colors[:len(labels)], width=0.44)
    ax.set_ylim(0, max_c * 1.28)
    ax.grid(axis="y", linestyle="--", linewidth=0.5, color="#CFCBC0")
    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#555555")
    ax.tick_params(axis="x", labelsize=7, colors="#1A1A1A")
    ax.tick_params(axis="y", labelsize=7, colors="#1A1A1A")
    ax.set_ylabel("Active Risks", fontsize=6.5, color="#333333")

    for bar, c in zip(bars, counts):
        ax.text(bar.get_x() + bar.get_width() / 2, c + max_c * 0.04, str(c), ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#111111")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=PAPER_HEX, dpi=CHART_DPI, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()

# --- NEWSPAPER BODY BUILDER ---
def build_broadsheet_inner_html(
    masthead, subtitle, exec_summary, meta_bar, kpi_strip,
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

    exec_header_html = ""
    if exec_summary.strip():
        exec_header_html = f"""
        <div class="masthead-exec">
            <div class="masthead-exec-title">Weekly Supply Chain Disruption Report Executive Summary</div>
            <p class="masthead-exec-text">{esc(exec_summary.strip())}</p>
        </div>
        """

    lead_photo_block = ""
    if lead_photo_b64:
        cap = f'<div class="photo-caption">{esc(lead_photo_caption)}</div>' if lead_photo_caption.strip() else ""
        lead_photo_block = f'<div class="story-photo-wrap"><img src="data:image/jpeg;base64,{lead_photo_b64}" class="story-photo" alt="Lead Photo" />{cap}</div>'

    sec_photo_block = ""
    if sec_photo_b64:
        cap2 = f'<div class="photo-caption">{esc(sec_photo_caption)}</div>' if sec_photo_caption.strip() else ""
        sec_photo_block = f'<div class="sec-photo-wrap"><img src="data:image/jpeg;base64,{sec_photo_b64}" class="sec-photo" alt="Spotlight Photo" />{cap2}</div>'

    subhead_html = f'<div class="subheadline">{esc(subheadline)}</div>' if subheadline.strip() else ""
    quote_block = f'<blockquote class="pull-quote">“{esc(pull_quote.strip())}”</blockquote>' if pull_quote.strip() else ""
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
            <tr>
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
            <tr>
                <td colspan="3" class="brief-cell brief-full">
                    <div class="brief-title">{esc(b1.get('title', ''))}</div>
                    <p class="brief-text">{esc(b1.get('text', ''))}</p>
                </td>
            </tr>
            """

    return f"""
    <div id="broadsheet-root">
        <table class="masthead-table">
            <tr>
                {f'<td class="logo-cell">{logo_img_tag}</td>' if logo_img_tag else ''}
                <td>
                    <h1 class="masthead-title">{esc(masthead)}</h1>
                    <p class="masthead-sub">{esc(subtitle)}</p>
                </td>
            </tr>
        </table>

        {exec_header_html}

        <div class="meta-bar">{esc(meta_bar)}</div>

        <table class="kpi-table">
            <tr>
                <td>RISK LEVEL: <strong>{esc(kpi_strip.get('risk_level', 'ELEVATED'))}</strong></td>
                <td>TOP MODE: <strong>{esc(kpi_strip.get('top_mode', 'Maritime'))}</strong></td>
                <td>CHOKEPOINT: <strong>{esc(kpi_strip.get('primary_chokepoint', 'Global Corridors'))}</strong></td>
                <td>SIGNALS: <strong>{esc(str(kpi_strip.get('articles', 'N/A')))}</strong></td>
            </tr>
        </table>

        <table class="two-col-table">
            <tr>
                <td class="left-col">
                    <div class="sec-label">LEAD DISPATCH</div>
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
                    <img src="data:image/png;base64,{chart_moves_b64}" class="chart-img-sm" alt="Market Moves" />
                    <hr class="right-rule" />
                    <div class="sec-label">QUICK BITES</div>
                    <ul class="right-list">{bites_html}</ul>
                    <hr class="right-rule" />
                    <div class="sec-label">RISK WATCHLIST</div>
                    <ul class="right-list">{watch_html}</ul>
                </td>
            </tr>
        </table>

        <table class="analytics-table">
            <tr>
                <td class="analytics-left">
                    <div class="sec-label">DISRUPTION SEVERITY BY MODE (1–10)</div>
                    <img src="data:image/png;base64,{chart_sev_b64}" class="chart-img-compact" alt="Severity Index" />
                </td>
                <td class="analytics-right">
                    <div class="sec-label">IMPACT HORIZON (1M / 3M / 6M+)</div>
                    <img src="data:image/png;base64,{chart_hor_b64}" class="chart-img-compact" alt="Impact Horizon" />
                </td>
            </tr>
        </table>

        <table class="spotlight-table">
            <tr>
                <td class="spot-photo-td">
                    <div class="sec-label">WAR GAME SCENARIO DIGEST</div>
                    {sec_photo_block}
                </td>
                <td class="spot-text-td">
                    <h3 class="spotlight-head">{esc(spotlight_title)}</h3>
                    {spotlight_paras_html}
                </td>
            </tr>
        </table>

        <div class="sec-label">COMPLETE 5-VECTOR ARCHIVE DIGEST</div>
        <table class="briefs-table">
            {briefs_rows_html}
        </table>

        <div class="playbook-box">
            <div class="sec-label" style="margin-bottom:3px;">EXECUTIVE MITIGATION PLAYBOOK (WAR GAME ACTION PLAN)</div>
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

        <div class="footer">
            <strong>REFERENCES:</strong> {esc(references_text)}
        </div>
    </div>
    """

BROADSHEET_CSS = """
    * { box-sizing: border-box; }
    body {
        margin: 0;
        padding: 0;
        background: #F4F1EA;
        color: #111111;
        font-family: 'Liberation Serif', Georgia, 'Times New Roman', serif;
        -webkit-print-color-adjust: exact;
        print-color-adjust: exact;
    }
    #broadsheet-root {
        width: 900px;
        background: #F4F1EA;
        padding: 15px 22px;
    }
    .masthead-table { width: 100%; border-collapse: collapse; margin-bottom: 4px; }
    .logo-cell { width: 58px; vertical-align: middle; padding-right: 10px; }
    .masthead-logo { width: 48px; height: 48px; object-fit: contain; display: block; }
    .masthead-title {
        font-weight: 900; font-size: 34px; letter-spacing: 0.4px;
        line-height: 1.05; margin: 0; color: #0D0D0D; text-align: center;
    }
    .masthead-sub { font-size: 11.5px; color: #2B2B2B; margin: 2px 0 0 0; text-align: center; }
    .masthead-exec {
        border-top: 1px solid #B5B0A2;
        padding: 4px 12px 2px 12px;
        margin: 4px 0 5px 0;
        text-align: center;
    }
    .masthead-exec-title {
        font-weight: 700; font-size: 10.2px; text-transform: uppercase;
        letter-spacing: 0.5px; color: #8B1E1E; margin-bottom: 1.5px;
    }
    .masthead-exec-text {
        font-size: 9.8px; font-style: italic; line-height: 1.3;
        color: #222222; margin: 0;
    }
    .meta-bar {
        border-top: 2px solid #1A1A1A; border-bottom: 1px solid #1A1A1A;
        text-align: center; padding: 3.5px 0; font-size: 10.5px; color: #1A1A1A;
    }
    .kpi-table {
        width: 100%; border-collapse: collapse;
        border-bottom: 2px solid #1A1A1A; background: #ECE8DD; margin-bottom: 8px;
    }
    .kpi-table td {
        padding: 4px 8px; font-size: 9.8px; color: #111111; border-right: 1px solid #C8C3B6;
    }
    .kpi-table td:last-child { border-right: none; }
    .kpi-table strong { color: #8B1E1E; }
    .two-col-table { width: 100%; border-collapse: collapse; margin-bottom: 8px; }
    .left-col {
        width: 65%; vertical-align: top; padding-right: 13px; border-right: 1.5px solid #2A2A2A;
    }
    .right-col { width: 35%; vertical-align: top; padding-left: 13px; }
    .sec-label {
        font-weight: 700; font-size: 10px; letter-spacing: 0.5px;
        text-transform: uppercase; margin: 0 0 4px 0; color: #111111;
    }
    .headline {
        font-weight: 900; font-size: 24px; line-height: 1.08;
        margin: 0 0 3px 0; color: #0D0D0D;
    }
    .subheadline {
        font-size: 10.5px; font-style: italic; color: #333333;
        margin: 0 0 6px 0; line-height: 1.3;
    }
    .story-photo-wrap { margin: 0 0 6px 0; }
    .story-photo {
        width: 100%; height: 92px; object-fit: cover;
        border: 1.2px solid #222222; display: block;
    }
    .photo-caption { font-size: 8.3px; font-style: italic; color: #444444; margin-top: 2px; }
    .pull-quote {
        margin: 5px 0 6px 0; padding: 5px 10px;
        border-left: 3px solid #8B1E1E; font-style: italic;
        font-size: 11.4px; line-height: 1.28; background: #ECE8DD;
    }
    .story-body p {
        font-size: 10.1px; line-height: 1.4;
        margin: 0 0 5px 0; text-align: justify; color: #181818;
    }
    .takeaway-box {
        border: 1.5px solid #1A1A1A; padding: 6px 9px;
        margin-top: 5px; background-color: #ECE8DD;
    }
    .takeaway-box .sec-label { margin-bottom: 2px; font-size: 9.4px; }
    .takeaway-box p { font-size: 9.8px; font-style: italic; line-height: 1.33; margin: 0; }
    .chart-img-sm { width: 92%; max-height: 112px; object-fit: contain; display: block; margin: 0 auto 4px auto; }
    .chart-img-compact { width: 84%; max-height: 98px; object-fit: contain; display: block; margin: 0 auto 3px auto; }
    .right-rule { border: none; border-top: 1px solid #2A2A2A; margin: 6px 0; }
    .right-list { padding-left: 13px; margin: 0; }
    .right-list li { font-size: 9.8px; line-height: 1.32; margin-bottom: 4px; }
    .analytics-table {
        width: 100%; border-collapse: collapse;
        border-top: 1.5px solid #1A1A1A; border-bottom: 1.5px solid #1A1A1A;
        margin-bottom: 7px;
    }
    .analytics-left {
        width: 50%; vertical-align: top; padding: 5px 10px 4px 0; border-right: 1.5px solid #2A2A2A;
    }
    .analytics-right { width: 50%; vertical-align: top; padding: 5px 0 4px 10px; }
    .spotlight-table {
        width: 100%; border-collapse: collapse;
        border-bottom: 1.5px solid #1A1A1A; margin-bottom: 7px;
    }
    .spot-photo-td { width: 24%; vertical-align: top; padding: 0 11px 6px 0; }
    .spot-text-td { width: 76%; vertical-align: top; padding-bottom: 6px; }
    .sec-photo {
        width: 100%; height: 74px; object-fit: cover;
        border: 1.2px solid #222222; display: block;
    }
    .spotlight-head {
        font-weight: 900; font-size: 13.8px; line-height: 1.15;
        margin: 0 0 3px 0; color: #0D0D0D;
    }
    .spot-text-td p {
        font-size: 9.8px; line-height: 1.35; margin: 0 0 4px 0; text-align: justify;
    }
    .briefs-table { width: 100%; border-collapse: collapse; margin-bottom: 7px; }
    .brief-cell {
        width: 49%; vertical-align: top;
        border-top: 1px solid #B5B0A2; padding: 4px 6px 3px 6px;
    }
    .brief-gap { width: 2%; }
    .brief-full { width: 100%; }
    .brief-title {
        font-weight: 700; font-size: 9.6px; text-transform: uppercase;
        color: #8B1E1E; margin-bottom: 1.5px;
    }
    .brief-text {
        font-size: 9.4px; line-height: 1.32; margin: 0; text-align: justify; color: #1D1D1D;
    }
    .playbook-box {
        border: 1.5px solid #1A1A1A; background: #ECE8DD;
        padding: 6px 9px; margin-bottom: 5px;
    }
    .pb-table { width: 100%; border-collapse: collapse; margin-top: 2px; }
    .pb-td { width: 33.33%; vertical-align: top; border-left: 2px solid #8B1E1E; padding: 0 8px; }
    .pb-head { font-size: 9px; font-weight: 700; text-transform: uppercase; color: #8B1E1E; margin-bottom: 1.5px; }
    .pb-body { font-size: 9.1px; line-height: 1.3; margin: 0; color: #181818; }
    .footer {
        border-top: 1.5px solid #1A1A1A; padding-top: 3.5px;
        font-size: 9px; color: #1A1A1A;
    }
"""

def build_preview_html(inner_html):
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8" />
        <style>
            {BROADSHEET_CSS}
            body {{ display: flex; justify-content: center; background: transparent; padding: 8px 0; }}
            #broadsheet-root {{ box-shadow: 0 8px 28px rgba(0,0,0,0.35); }}
        </style>
    </head>
    <body>{inner_html}</body>
    </html>
    """

def render_single_page_hd_pdf(inner_html):
    text_len = len(re.sub(r"<[^>]+>", "", inner_html))
    if text_len > 6200:
        scale_val = 0.46
    elif text_len > 5000:
        scale_val = 0.50
    elif text_len > 4000:
        scale_val = 0.54
    else:
        scale_val = 0.58

    pdf_doc_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8" />
        <style>
            @page {{
                size: A4 portrait;
                margin: 0;
            }}
            {BROADSHEET_CSS}
            html, body {{
                width: 210mm;
                height: 297mm;
                margin: 0;
                padding: 0;
                overflow: hidden;
                background: #F4F1EA;
            }}
            .single-page-scaler {{
                width: 900px;
                transform: scale({scale_val});
                transform-origin: top left;
                padding: 12px 18px;
            }}
        </style>
    </head>
    <body>
        <div class="single-page-scaler">
            {inner_html}
        </div>
    </body>
    </html>
    """
    return weasyprint.HTML(string=pdf_doc_html).write_pdf()

# --- RENDER ABOUT TAB (DISCREET, USER-FACING ONLY) ---
def render_about_tab():
    st.markdown(
        """
        <style>
            .about-hero {
                background: linear-gradient(135deg, rgba(15, 23, 42, 0.96), rgba(30, 41, 59, 0.92));
                border: 1px solid rgba(148, 163, 184, 0.25);
                border-left: 5px solid #F97316;
                border-radius: 16px;
                padding: 24px 28px;
                margin-bottom: 18px;
                box-shadow: 0 12px 30px rgba(0, 0, 0, 0.28);
            }
            .about-pill {
                display: inline-block;
                background: rgba(249, 115, 22, 0.16);
                color: #FDBA74;
                border: 1px solid rgba(249, 115, 22, 0.45);
                padding: 4px 12px;
                border-radius: 999px;
                font-size: 11.5px;
                font-weight: 700;
                letter-spacing: 0.6px;
                margin-bottom: 10px;
            }
            .about-hero h3 {
                margin: 0 0 8px 0;
                color: #F8FAFC;
                font-size: 25px;
                font-weight: 800;
                line-height: 1.2;
            }
            .about-hero p {
                margin: 0;
                color: #CBD5E1;
                font-size: 14.5px;
                line-height: 1.65;
            }
            .highlight-strip {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 12px;
                margin-bottom: 20px;
            }
            .stat-tile {
                background: rgba(15, 23, 42, 0.9);
                border: 1px solid rgba(148, 163, 184, 0.2);
                border-radius: 12px;
                padding: 14px 16px;
            }
            .stat-k {
                font-size: 11px;
                text-transform: uppercase;
                letter-spacing: 0.7px;
                color: #94A3B8;
                font-weight: 700;
                margin-bottom: 4px;
            }
            .stat-v {
                font-size: 15px;
                font-weight: 700;
                color: #F8FAFC;
            }
            .profile-card {
                background: linear-gradient(160deg, rgba(15, 23, 42, 0.94), rgba(23, 37, 64, 0.90));
                border: 1px solid rgba(148, 163, 184, 0.24);
                border-radius: 14px;
                padding: 20px 22px;
                box-shadow: 0 8px 24px rgba(0, 0, 0, 0.24);
                height: 100%;
            }
            .profile-badge {
                display: inline-block;
                font-size: 11px;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.7px;
                color: #38BDF8;
                background: rgba(56, 189, 248, 0.12);
                border: 1px solid rgba(56, 189, 248, 0.3);
                padding: 3px 10px;
                border-radius: 999px;
                margin-bottom: 10px;
            }
            .profile-badge.amber {
                color: #FDBA74;
                background: rgba(249, 115, 22, 0.14);
                border-color: rgba(249, 115, 22, 0.35);
            }
            .profile-img {
                width: 100%;
                height: 290px;
                object-fit: cover;
                object-position: top center;
                border-radius: 12px;
                border: 1px solid rgba(148, 163, 184, 0.3);
                margin-bottom: 14px;
                display: block;
            }
            .profile-name {
                font-size: 21px;
                font-weight: 800;
                color: #F8FAFC;
                margin: 0 0 4px 0;
            }
            .profile-role {
                font-size: 13px;
                color: #94A3B8;
                margin: 0 0 12px 0;
                line-height: 1.45;
            }
            .profile-list {
                margin: 0 0 14px 0;
                padding-left: 18px;
                color: #E2E8F0;
                font-size: 13.5px;
                line-height: 1.6;
            }
            .profile-list li { margin-bottom: 6px; }
            .linkedin-btn {
                display: inline-block;
                background: #0A66C2;
                color: #FFFFFF !important;
                text-decoration: none;
                font-size: 12.5px;
                font-weight: 700;
                padding: 7px 14px;
                border-radius: 8px;
            }
            .feature-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 16px;
                margin-top: 10px;
                margin-bottom: 18px;
            }
            .feature-card {
                background: linear-gradient(160deg, rgba(15, 23, 42, 0.94), rgba(23, 37, 64, 0.88));
                border: 1px solid rgba(148, 163, 184, 0.22);
                border-top: 3px solid #38BDF8;
                border-radius: 12px;
                padding: 18px 20px;
                box-shadow: 0 6px 18px rgba(0, 0, 0, 0.2);
            }
            .feature-card.accent-amber { border-top-color: #F97316; }
            .feature-card.accent-emerald { border-top-color: #34D399; }
            .feature-card.accent-violet { border-top-color: #A78BFA; }
            .feature-card.accent-rose { border-top-color: #FB7185; }
            .feature-tag {
                font-size: 11px;
                text-transform: uppercase;
                letter-spacing: 0.8px;
                color: #94A3B8;
                font-weight: 700;
                margin-bottom: 6px;
            }
            .feature-title {
                font-size: 16.5px;
                font-weight: 700;
                color: #F8FAFC;
                margin: 0 0 8px 0;
            }
            .feature-desc {
                font-size: 13.5px;
                line-height: 1.58;
                color: #CBD5E1;
                margin: 0;
            }
        </style>
        <div class="about-hero">
            <div class="about-pill">NAMED IN HONOR OF PROF. RAJIV ASERKAR</div>
            <h3>Anticipatory Supply-chain Engine for Risk, Knowledge, and Automated Resilience</h3>
            <p>
                <strong>The A.S.E.R.K.A.R. Framework</strong> is named after <strong>Prof. Rajiv Aserkar</strong>, whose original
                vision, strategic perspective, and guidance shaped the concept behind this workspace. Developed by
                <strong>Syed Ali Kavish Abdi</strong> in alignment with Prof. Aserkar's instructions and mentorship, the
                platform brings together global supply chain risk intelligence, scenario outlooks, interactive exploration,
                and executive broadsheet reporting in one cohesive digital experience.
            </p>
        </div>
        <div class="highlight-strip">
            <div class="stat-tile">
                <div class="stat-k">Named After</div>
                <div class="stat-v">Prof. Rajiv Aserkar</div>
            </div>
            <div class="stat-tile">
                <div class="stat-k">Developed By</div>
                <div class="stat-v">Syed Ali Kavish Abdi</div>
            </div>
            <div class="stat-tile">
                <div class="stat-k">Core Focus</div>
                <div class="stat-v">Risk, Resilience &amp; Trade</div>
            </div>
            <div class="stat-tile">
                <div class="stat-k">Format</div>
                <div class="stat-v">Interactive &amp; HD Broadsheet</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    spotlight_choice = st.radio(
        "Interactive Focus View:",
        ["All Overview & Profiles", "Naming Tribute & Story", "Leadership Profiles", "Platform Guide"],
        horizontal=True,
        key="about_spotlight_radio"
    )

    prof_path = find_smart_image([
        "professor_photo.jpg", "professor_photo.jpeg", "professor_photo.png",
        "prof_rajiv.jpg", "rajiv_aserkar.jpg", "professor.jpg"
    ])
    syed_path = find_smart_image([
        "my_photo.jpeg", "my_photo.jpg", "my_photo.png",
        "syed_photo.jpeg", "syed.jpeg", "kavish.jpeg"
    ])

    prof_b64 = get_base64_image(prof_path) if prof_path else None
    syed_b64 = get_base64_image(syed_path) if syed_path else None

    if spotlight_choice in ("All Overview & Profiles", "Naming Tribute & Story"):
        with st.container(border=True):
            st.markdown("#### Why It Is Named A.S.E.R.K.A.R.")
            st.markdown(
                """
                * **Honoring Prof. Rajiv Aserkar:** The name **A.S.E.R.K.A.R.** (*Anticipatory Supply-chain Engine for Risk, Knowledge, and Automated Resilience*) reflects the guiding vision and supply chain perspective of **Prof. Rajiv Aserkar**, whose idea and instructions set the direction for this platform.
                * **Collaborative Execution:** **Syed Ali Kavish Abdi** built and shaped the workspace according to Prof. Aserkar's guidance so users can follow supply chain developments, explore scenario outlooks, and generate clear executive briefings.
                * **Built for Decision Clarity:** Designed to give readers, analysts, and stakeholders a clean, intuitive way to monitor disruption signals, evaluate multi-horizon risks, and review single-page HD broadsheets.
                """
            )

    if spotlight_choice in ("All Overview & Profiles", "Leadership Profiles"):
        st.write("")
        st.markdown("#### Vision & Mentorship")
        col_prof, col_syed = st.columns(2, gap="large")

        with col_prof:
            prof_img_html = (
                f'<img src="data:image/jpeg;base64,{prof_b64}" class="profile-img" alt="Prof. Rajiv Aserkar" />'
                if prof_b64 else
                '<div style="height:220px;display:flex;align-items:center;justify-content:center;border-radius:12px;border:1px dashed rgba(148,163,184,0.35);color:#94A3B8;margin-bottom:14px;padding:16px;text-align:center;">Portrait will appear once aserkar framework/professor_photo.jpg is available</div>'
            )
            st.markdown(
                f"""
                <div class="profile-card">
                    <div class="profile-badge amber">Conceptual Vision &amp; Mentorship</div>
                    {prof_img_html}
                    <div class="profile-name">Prof. Rajiv Aserkar</div>
                    <div class="profile-role">Professor &amp; Head of Logistics &amp; Supply Chain Management • SP Jain School of Global Management (Singapore) • Harvard Business School Online</div>
                    <ul class="profile-list">
                        <li><strong>Inspiration Behind A.S.E.R.K.A.R.:</strong> The framework is named after him in recognition of his original idea, strategic instructions, and mentorship.</li>
                        <li><strong>19+ Years of Global Experience:</strong> Academician, mentor, speaker, researcher, and consultant across India, Singapore, and Dubai in logistics, transportation, procurement, and supply chain management.</li>
                        <li><strong>Scholarly &amp; Advisory Footprint:</strong> Author of books, research papers, and articles; international conference contributor; Singapore Computer Society Executive Committee Member; and The Logistics Academy Academic Board Member.</li>
                    </ul>
                    <a href="[https://www.linkedin.com/in/rajivaserkar](https://www.linkedin.com/in/rajivaserkar)" target="_blank" class="linkedin-btn">Connect with Prof. Rajiv Aserkar on LinkedIn ↗</a>
                </div>
                """,
                unsafe_allow_html=True
            )

        with col_syed:
            syed_img_html = (
                f'<img src="data:image/jpeg;base64,{syed_b64}" class="profile-img" alt="Syed Ali Kavish Abdi" />'
                if syed_b64 else
                '<div style="height:220px;display:flex;align-items:center;justify-content:center;border-radius:12px;border:1px dashed rgba(148,163,184,0.35);color:#94A3B8;margin-bottom:14px;padding:16px;text-align:center;">Portrait will appear once aserkar framework/my_photo.jpeg is available</div>'
            )
            st.markdown(
                f"""
                <div class="profile-card">
                    <div class="profile-badge">Platform Development &amp; Execution</div>
                    {syed_img_html}
                    <div class="profile-name">Syed Ali Kavish Abdi</div>
                    <div class="profile-role">Master of Global Business (Global Logistics &amp; Supply Chain Management) • SP Jain School of Global Management</div>
                    <ul class="profile-list">
                        <li><strong>Builder &amp; Developer:</strong> Developed and shaped the A.S.E.R.K.A.R. platform and reporting experience following Prof. Rajiv Aserkar's vision and instructions.</li>
                        <li><strong>Global Business &amp; Analytics Background:</strong> Completed the Master of Global Business specializing in Global Logistics &amp; Supply Chain Management across SP Jain's global campuses (Dubai, Mumbai, Singapore, Sydney), building on a BCA degree from IMS Ghaziabad.</li>
                        <li><strong>Industry &amp; Operational Exposure:</strong> Gained practical experience through internships with OctaNet Services Pvt. Ltd. and COMETT GROUP across data/automation workflows and operations, with strong skills in data analysis, Excel, and supply chain problem-solving.</li>
                    </ul>
                    <a href="[https://www.linkedin.com/in/syed-ali-kavish-abdi](https://www.linkedin.com/in/syed-ali-kavish-abdi)" target="_blank" class="linkedin-btn">Connect with Syed Ali Kavish Abdi on LinkedIn ↗</a>
                </div>
                """,
                unsafe_allow_html=True
            )

    if spotlight_choice in ("All Overview & Profiles", "Platform Guide"):
        st.write("")
        st.markdown("#### Explore the Platform — Page by Page")
        st.markdown(
            """
            <div class="feature-grid">
                <div class="feature-card accent-amber">
                    <div class="feature-tag">Page 01 • Intelligence Feed</div>
                    <div class="feature-title">🌐 Disruption Archive</div>
                    <p class="feature-desc">
                        Browse weekly synthesized intelligence across global trade corridors, maritime ports, rail freight,
                        air cargo, cold chain logistics, and warehouse risk themes, complete with cycle selection and volume trends.
                    </p>
                </div>
                <div class="feature-card accent-rose">
                    <div class="feature-tag">Page 02 • Scenario Outlook</div>
                    <div class="feature-title">⚔️ War Game Simulator</div>
                    <p class="feature-desc">
                        Review structured multi-horizon scenario outlooks, affected industries, risk durations, geographic
                        hotspots, and supply chain impact flows designed to support proactive decision-making.
                    </p>
                </div>
                <div class="feature-card accent-emerald">
                    <div class="feature-tag">Page 03 • Executive Edition</div>
                    <div class="feature-title">📰 Newsletter Studio</div>
                    <p class="feature-desc">
                        Fine-tune headlines, visuals, executive summaries, and action playbooks in a classic broadsheet
                        layout, then generate a crisp, single-page HD PDF ready to share or zoom in on any detail.
                    </p>
                </div>
                <div class="feature-card">
                    <div class="feature-tag">Page 04 • Instant Discovery</div>
                    <div class="feature-title">🔍 Search &amp; Query</div>
                    <p class="feature-desc">
                        Search across archived reports by keyword, region, or disruption theme, or ask focused questions to
                        surface relevant insights across cycles with clear source attribution.
                    </p>
                </div>
                <div class="feature-card accent-violet">
                    <div class="feature-tag">Page 05 • Personalization</div>
                    <div class="feature-title">⚙️ Feed &amp; Filter Settings</div>
                    <p class="feature-desc">
                        Customize which logistics publications are tracked and manage focus keywords so the intelligence
                        view stays aligned with your priority markets and operational focus areas.
                    </p>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.caption(
        "Editorial & Attribution Note: Information presented across this platform is compiled from monitored industry publications and structured for decision support, with source references credited in reports."
    )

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

            tab_archive, tab_wargame, tab_newsletter, tab_search, tab_settings, tab_about = st.tabs([
                "🌐 Disruption Archive",
                "⚔️ War Game Simulator",
                "📰 Newsletter Studio",
                "🔍 Search & Query",
                "⚙️ Feed & Filter Settings",
                "ℹ️ About"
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
                st.markdown("#### 📰 The A.S.E.R.K.A.R. Weekly — Full-Detail Single-Page HD Broadsheet")
                latest_rep = cycles_dict[selected_cycle][0] if cycles_dict[selected_cycle] else {}
                draft_key = f"nl_full1p_draft_{selected_cycle}"

                if draft_key not in st.session_state:
                    raw_master = latest_rep.get("master_report", "").replace("#", "").replace("*", "")
                    st.session_state[draft_key] = {
                        "risk_level": "ELEVATED",
                        "top_mode": "Maritime & Air Cargo",
                        "primary_chokepoint": "Middle East / US Ports",
                        "lead_photo_theme": "Maritime Ports",
                        "secondary_photo_theme": "Rail Freight",
                        "exec_summary": "A synthesis of global supply chain disruptions, regulatory shifts, and tech developments across rail, FMCG packaged foods, cold chain, warehouse automation, and maritime ports.",
                        "headline": "Global Freight Enters Structural Realignment",
                        "subheadline": "Compounding maritime rerouting, air cargo contraction, and customs compliance friction reshape global trade.",
                        "pull_quote": "Shippers can no longer treat chokepoint volatility as temporary; multi-modal contingency routing is now a permanent baseline.",
                        "body_paragraphs": " ".join(raw_master.split()[:260]) if raw_master.strip() else "Click 'Auto-Fill Full Meta-Synthesis with AI' above to generate a complete, detailed newspaper edition from this cycle's Disruption Archive and War Game data.",
                        "strategic_takeaway": "Diversify port pairings immediately, pre-book cold chain rail and air capacity, and enforce dual-carrier SLAs across high-risk corridors for the next 90 days.",
                        "quick_bites": [
                            "Riyadh outbound air cargo capacity dropped 34% within 24 hours",
                            "Port Houston steel import volumes surged 54% amid industrial demand",
                            "Hi-tech air freight volumes climbed 22% YoY heading into peak season",
                            "U.S. CBP initiated IEEPA tariff refunds for liquidated entries",
                            "North American railcar fleets continue shrinking despite intermodal growth"
                        ],
                        "watchlist": [
                            "High: Middle East Air & Sea Corridors — Capacity squeeze raising freight rates",
                            "High: Q4 Customs & Data Mandates — Compliance delays across major corridors",
                            "Med: Cold Chain Diesel & Bellyhold — Margin pressure on perishable FMCG lanes",
                            "Watch: Warehouse AI & Cyber Risk — Rapid automation expanding data exposure"
                        ],
                        "spotlight_title": "War Game Scenario Digest: Multi-Horizon Industry Impact",
                        "spotlight_body": "Near-term disruptions concentrate in maritime chokepoints, air bellyhold contraction, and customs clearance delays, while medium- to long-term pressures test railcar availability and cold chain margins across freight lanes.\n\nCross-modal contingency planning, dual-sourcing, and proactive buffer routing help protect supply chain continuity across 1- to 6-month horizons.",
                        "sector_briefs": [
                            {"title": "1. Geopolitics & Trade Policy", "text": "Cross-border trade faces heightened tariff and customs enforcement across major corridors, prompting shippers to accelerate routing reviews and origin compliance."},
                            {"title": "2. Natural Disasters & Climate", "text": "Weather and climate volatility along key trade lanes continue to trigger schedule slippage and require dynamic buffer allocation."},
                            {"title": "3. Logistics & Infrastructure", "text": "Port congestion, intermodal rail shifts, air capacity tightening, and warehouse bottlenecks demand tight coordination across nodes."},
                            {"title": "4. Labor & Economic Factors", "text": "Rate fluctuations, fuel cost shifts, and labor pressures continue to test carrier margins and freight budgeting."},
                            {"title": "5. Public Health & Safety", "text": "Temperature-controlled cargo, safety standards, and regulatory compliance remain central to protecting high-sensitivity goods."}
                        ],
                        "playbook": {
                            "immediate_30d": "Audit active shipments through high-risk hubs and lock in backup carrier allocations.",
                            "tactical_90d": "Pre-negotiate intermodal rail and refrigerated drayage capacity ahead of peak windows.",
                            "structural_180d": "Diversify single-source supplier footprints and deploy end-to-end visibility sensors."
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

                if st.button("✨ Auto-Fill Full Meta-Synthesis with AI", type="primary"):
                    api_key = get_gemini_api_key()
                    if not api_key:
                        st.error("GEMINI_API_KEY not found in Streamlit Secrets.")
                    else:
                        with st.spinner("Drafting full-detail newspaper edition from live intelligence..."):
                            try:
                                st.session_state[draft_key] = ai_draft_newsletter(latest_rep, api_key)
                                st.session_state.pop(f"pdf_full1p_{selected_cycle}", None)
                                st.success("Full-detail newspaper edition drafted from live intelligence!")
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
                    exec_sum_txt = st.text_area("Weekly Supply Chain Disruption Report Executive Summary:", draft.get("exec_summary", ""), height=68)
                    meta_txt = st.text_input("Edition Bar:", f"Vol. 1 | Weekly Intelligence Broadsheet | {selected_cycle}")

                    with st.expander("1. KPI Strip & Lead Story", expanded=True):
                        kpi_risk = st.text_input("Risk Level:", draft.get("risk_level", "ELEVATED"))
                        kpi_mode = st.text_input("Top Mode:", draft.get("top_mode", "Maritime & Air Cargo"))
                        kpi_choke = st.text_input("Primary Chokepoint:", draft.get("primary_chokepoint", "Global"))
                        headline_txt = st.text_input("Headline:", draft.get("headline", ""))
                        subheadline_txt = st.text_input("Sub-headline:", draft.get("subheadline", ""))
                        quote_txt = st.text_input("Pull Quote:", draft.get("pull_quote", ""))
                        body_txt = st.text_area("Lead Story Body:", draft.get("body_paragraphs", ""), height=220)
                        takeaway_txt = st.text_area("Strategic Takeaway:", draft.get("strategic_takeaway", ""), height=75)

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
                        while len(qbs) < 5: qbs.append("")
                        edited_qbs = [st.text_input(f"Quick Bite {i+1}:", qbs[i], key=f"qb_{i}") for i in range(5)]

                        wls = list(draft.get("watchlist", []))
                        while len(wls) < 4: wls.append("")
                        edited_wls = [st.text_input(f"Watchlist {i+1}:", wls[i], key=f"wl_{i}") for i in range(4)]

                    with st.expander("4. War Game Digest & All 5 Archive Vectors"):
                        spot_title = st.text_input("War Game Digest Title:", draft.get("spotlight_title", ""))
                        spot_body = st.text_area("War Game Digest Body:", draft.get("spotlight_body", ""), height=120)
                        briefs = draft.get("sector_briefs", [])
                        edited_briefs = []
                        for idx, b in enumerate(briefs[:5]):
                            bt = st.text_input(f"Vector {idx+1} Title:", b.get("title", ""), key=f"bt_{idx}")
                            bx = st.text_area(f"Vector {idx+1} Summary:", b.get("text", ""), height=75, key=f"bx_{idx}")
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

                    file_base = f"ASERKAR_Weekly_{selected_cycle.replace(' ', '_')}_HD_1Page"
                    inner_html = build_broadsheet_inner_html(
                        masthead=masthead_txt,
                        subtitle=subtitle_txt,
                        exec_summary=exec_sum_txt,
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

                    pdf_key = f"pdf_full1p_{selected_cycle}"
                    if st.button("📄 Build Single-Page HD PDF", type="primary", use_container_width=True):
                        with st.spinner("Rendering high-definition single-page PDF..."):
                            try:
                                st.session_state[pdf_key] = render_single_page_hd_pdf(inner_html)
                            except Exception as e:
                                st.error(f"PDF build failed: {str(e)}")

                    if pdf_key in st.session_state and st.session_state[pdf_key]:
                        st.download_button(
                            label="⬇️ Download Single-Page HD PDF",
                            data=st.session_state[pdf_key],
                            file_name=f"{file_base}.pdf",
                            mime="application/pdf",
                            use_container_width=True
                        )

                    components.html(build_preview_html(inner_html), height=2050, scrolling=True)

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

            # --- TAB 6: ABOUT ---
            with tab_about:
                render_about_tab()

        else:
            st.info("Awaiting next automated collection cycle to generate reports.")

    except json.JSONDecodeError:
        st.error("Intelligence database is corrupted or empty.")
else:
    st.warning("Intelligence database not found. Please run the collector script.")
