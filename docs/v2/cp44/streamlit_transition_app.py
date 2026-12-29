"""Lightweight branded Viveka AI transition landing page for Streamlit Community Cloud (CP44-F).

Purpose:
- Optional drop-in replacement for the legacy `conformaindic.streamlit.app` deployment
  ONLY AFTER the new Viveka AI V2 public HTTPS deployment is live, verified, and owner-approved.
- Preserves backward compatibility for older hackathon links (`conformaindic.streamlit.app`)
  since Streamlit Community Cloud does NOT automatically redirect renamed subdomains.
- Strictly keyless & zero-cost: strips `SARVAM_API_KEY`, makes zero outbound API calls,
  and performs zero scientific certification or external action claims.

Configuration (optional Streamlit Cloud env/secret):
- `VIVEKA_PUBLIC_URL`: Verified public HTTPS URL for Viveka AI V2 (e.g., https://viveka-ai-v2.onrender.com).
"""

from __future__ import annotations

import os
from urllib.parse import urlparse

import streamlit as st

# Enforce strict keyless boundary (zero live API calls or credentials).
os.environ.pop("SARVAM_API_KEY", None)
os.environ["CONFORMAINDIC_PUBLIC_OFFLINE_ONLY"] = "1"

_RAW_TARGET = (os.environ.get("VIVEKA_PUBLIC_URL") or "").strip()
_PARSED = urlparse(_RAW_TARGET) if _RAW_TARGET else None
_TARGET_URL = (
    _RAW_TARGET
    if _PARSED and _PARSED.scheme == "https" and _PARSED.netloc and not _PARSED.netloc.startswith("127.")
    else ""
)
_REPO_URL = "https://github.com/Mithran-07/Sarvam-Year-End-Hackathon-2026"

st.set_page_config(
    page_title="Viveka AI — Intelligence with judgment.",
    page_icon="◆",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      .stApp { background-color: #F5F2EB; color: #0B1A26; }
      header, footer, #MainMenu { visibility: hidden; }
      .viveka-card {
        background: #FFFFFF;
        border: 1px solid #D8E2DC;
        border-radius: 20px;
        padding: 2.2rem 2.4rem;
        margin-top: 1.5rem;
        box-shadow: 0 12px 32px rgba(11, 26, 38, 0.06);
      }
      .viveka-badge {
        display: inline-block;
        background: #E6F6F2;
        color: #0F766E;
        border: 1px solid #99DDD0;
        border-radius: 999px;
        padding: 0.25rem 0.85rem;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        margin-bottom: 1rem;
      }
      .viveka-title {
        font-size: 2.4rem;
        font-weight: 700;
        color: #0B1A26;
        margin: 0.1rem 0 0.2rem 0;
        line-height: 1.15;
      }
      .viveka-tag {
        font-size: 1.15rem;
        font-weight: 500;
        color: #0F766E;
        margin-bottom: 1.1rem;
      }
      .viveka-body {
        font-size: 1.0rem;
        line-height: 1.6;
        color: #2B3E4C;
        margin-bottom: 1.2rem;
      }
      .viveka-note {
        font-size: 0.85rem;
        line-height: 1.5;
        color: #536675;
        border-top: 1px solid #E6ECE8;
        padding-top: 1rem;
        margin-top: 1.4rem;
      }
    </style>
    <div class="viveka-card">
      <div class="viveka-badge">ConformaIndic &rarr; Viveka AI</div>
      <div class="viveka-title">Viveka AI</div>
      <div class="viveka-tag">Intelligence with judgment.</div>
      <p class="viveka-body">
        <strong>ConformaIndic</strong> has officially evolved into <strong>Viveka AI</strong>
        for the Sarvam AI Year-End Hackathon 2026 &mdash; a multilingual AI reliability workbench
        featuring the React/Vite V2 interface, Multilingual Playground, Document AI extraction,
        Sarvam speech workflows (Saaras &amp; Bulbul), Interactive Synthetic Stories, Reliability Lab,
        Showcase, and Language Explorer.
      </p>
      <p class="viveka-body">
        This legacy Streamlit address is kept active to preserve earlier hackathon links while
        the full Viveka AI V2 application runs on a dedicated HTTPS host.
      </p>
      <div class="viveka-note">
        <strong>Scientific &amp; security disclosures:</strong>
        This transition page holds zero API keys and makes zero live Sarvam API calls.
        Across Viveka AI, live predictions remain uncertified, empirical validation is pending,
        live calibration is unavailable, Stories and Reliability Lab use synthetic illustrative data,
        and no autonomous external actions are executed.<br/><br/>
        Built with Sarvam AI &middot; By Mithran A, Team ProDevs
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.write("")
col1, col2 = st.columns(2)
with col1:
    if _TARGET_URL:
        st.link_button("Open Viveka AI V2 →", _TARGET_URL, type="primary", use_container_width=True)
    else:
        st.info("Viveka AI V2 public HTTPS URL is awaiting final deployment approval.")
with col2:
    st.link_button("View GitHub Repository ↗", _REPO_URL, use_container_width=True)

if _TARGET_URL:
    st.caption(f"Redirect target: {_TARGET_URL}")
