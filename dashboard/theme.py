import streamlit as st
import plotly.io as pio
import plotly.graph_objects as go

PALETTE = ["#4F9DFF", "#7C5CFF", "#2DD4BF", "#F59E0B", "#F43F5E", "#A3E635"]
CSS = """<style>
.block-container{padding-top:1.6rem;max-width:1250px}
[data-testid=stSidebar]{background:#0E1629;border-right:1px solid #1C2A46}
.naina-card{background:linear-gradient(160deg,#131E36,#0F1A30);border:1px solid #1E2D4D;border-radius:16px;padding:16px 18px}
.naina-card .l{color:#7F93B2;font-size:.78rem;text-transform:uppercase;letter-spacing:.08em}
.naina-card .v{font-size:1.9rem;font-weight:700;color:#E6EDF7;line-height:1.2}
.naina-card .s{color:#4F9DFF;font-size:.75rem}
.badge{display:inline-block;padding:2px 10px;border-radius:999px;font-size:.72rem;font-weight:600}
.b-syn{background:#3b2a07;color:#F59E0B}.b-real{background:#0b3a33;color:#2DD4BF}
.hero{padding:28px 30px;border-radius:20px;background:radial-gradient(circle at 85% 0,#1b2d57,#0B1220 60%);border:1px solid #1E2D4D;margin-bottom:18px}
.hero h1{margin:0;letter-spacing:.2em;font-size:2.2rem}.hero p{color:#9fb2d0;margin:.3rem 0 0}
h1,h2,h3{letter-spacing:-.01em}
</style>"""

pio.templates["naina"] = go.layout.Template(layout=dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", colorway=PALETTE,
    font=dict(color="#C9D6EA"), margin=dict(l=10, r=10, t=40, b=10),
    xaxis=dict(gridcolor="#1C2A46"), yaxis=dict(gridcolor="#1C2A46")))
pio.templates.default = "naina"


def apply():
    st.markdown(CSS, unsafe_allow_html=True)


def card(col, label, value, sub=""):
    col.markdown(f'<div class="naina-card"><div class="l">{label}</div><div class="v">{value}</div>'
                 f'<div class="s">{sub}</div></div>', unsafe_allow_html=True)


def empty(msg, hint=""):
    st.info(f"**{msg}**  \n{hint}")
