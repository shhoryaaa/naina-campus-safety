import streamlit as st
from src import config, db, demo

st.set_page_config(page_title="NAINA · Campus Safety", page_icon="👁️", layout="wide")
from dashboard import pages, theme  # noqa: E402

theme.apply()
db.init_db(); demo.seed_zones()
NAV = {"🏠 Overview": pages.overview, "🎥 Live Monitoring": pages.live, "🗺️ Zones": pages.zones,
       "🚨 Security Events": pages.events, "📊 Analytics": pages.analytics_page,
       "📄 Reports": pages.reports, "⚙️ Settings": pages.settings}
st.sidebar.markdown((config.ROOT / "assets/logo/naina_logo.svg").read_text(), unsafe_allow_html=True)
page = st.sidebar.radio("Navigate", list(NAV), label_visibility="collapsed")
src = pages._sources()
st.sidebar.caption("Privacy-first: no face recognition · no identities")
st.markdown('<div class="hero"><h1>NAINA</h1><p>See More. Secure Better. — Intelligent Campus Safety Platform</p></div>',
            unsafe_allow_html=True) if page.endswith("Overview") else None
NAV[page](src)
