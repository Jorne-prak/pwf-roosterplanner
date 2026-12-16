"""JOEP visual theme. UI only; no scheduling or session-state changes."""
import streamlit as st

def apply_theme():
    st.markdown('''<style>
    :root {--joep-navy:#101b2c;--joep-blue:#173b65;--joep-orange:#ff9c39;--joep-surface:#f5f7fa;}
    [data-testid="stAppViewContainer"] {background:var(--joep-surface);color:#172337;}
    [data-testid="stSidebar"] {background:var(--joep-navy);}
    [data-testid="stSidebar"] * {color:#f4f7fb !important;}
    [data-testid="stSidebar"] [aria-current="page"] {background:#254363 !important;border-left:4px solid var(--joep-orange);border-radius:8px;}
    [data-testid="stHeader"] {background:transparent;}
    h1,h2,h3 {color:#172b48;letter-spacing:-.025em;}
    h1 {font-weight:800 !important;}
    [data-testid="stMetric"] {background:white;border:1px solid #dbe3ed;border-radius:12px;padding:14px 18px;}
    div.stButton>button[kind="primary"],div.stDownloadButton>button[kind="primary"] {background:#ef8424;color:#172337;border:0;border-radius:9px;font-weight:750;}
    div.stButton>button,div.stDownloadButton>button {border-radius:9px;font-weight:650;}
    [data-testid="stFileUploader"] {border-radius:12px;}
    [data-testid="stAlert"] {border-radius:10px;}
    .joep-hero {background:linear-gradient(120deg,#101b2c,#1b4770);border-radius:16px;padding:22px 26px;margin:6px 0 24px;color:white;box-shadow:0 8px 25px #101b2c22;}
    .joep-hero .eyebrow {color:#ffb86b;font-size:.76rem;letter-spacing:.16em;font-weight:800;}
    .joep-hero .name {font-size:2.1rem;line-height:1.1;font-weight:900;letter-spacing:.05em;margin:5px 0;}
    .joep-hero .sub {color:#e1eaf3;font-size:.95rem;}
    @media(max-width:600px){.joep-hero{padding:18px}.joep-hero .name{font-size:1.65rem}}
    @media(prefers-color-scheme:dark){[data-testid="stAppViewContainer"] {background:#121a26;color:#e8eef6;}h1,h2,h3{color:#e8eef6;}[data-testid="stMetric"]{background:#1c2b3c;border-color:#36516b;}}
    </style>''',unsafe_allow_html=True)
    st.markdown('''<div class="joep-hero"><div class="eyebrow">PRAKTIJKSCHOOL WESTFRIESLAND · ROOSTERPLANNER</div><div class="name">JOEP<span style="color:#ff9c39">.</span></div><div class="sub">Jouw Onderwijs Efficiënt Plannen &nbsp;·&nbsp; Conceptroosters, zonder gedoe.</div></div>''',unsafe_allow_html=True)
