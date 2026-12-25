!pip install streamlit
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Speelmodel — Sturing vs. Leren", layout="wide")

st.caption(
    "Speelmodel (prototypeniveau) — bedoeld om aannames te testen, niet om beleid te vervangen."
)
st.title("Wanneer slaat sturing om in verstarring?")

PRESETS = {
    "Beleid op papier": (75, 30, 15),
    "Vrije uitloop": (25, 85, 55),
    "Kantelpunt": (90, 20, 70),
}

if "druk" not in st.session_state:
    st.session_state.druk, st.session_state.ruimte, st.session_state.ruis = PRESETS["Kantelpunt"]

preset_cols = st.columns(3)
for col, name in zip(preset_cols, PRESETS):
    if col.button(f"Preset: {name}", use_container_width=True):
        st.session_state.druk, st.session_state.ruimte, st.session_state.ruis = PRESETS[name]

col_sliders, col_plot = st.columns([1, 2])

with col_sliders:
    druk = st.slider("Sturingsdruk", 0, 100, key="druk")
    ruimte = st.slider("Ontwikkelruimte", 0, 100, key="ruimte")
    ruis = st.slider("Ruis / Onverwachte prikkel", 0, 100, key="ruis")

# Simulatie over 40 tijdstappen met een praktijkprikkel ('bijvangst') op t = 24
t = np.arange(1, 41)
rng = np.random.default_rng(42)

d = druk / 100.0
r = ruimte / 100.0
n = ruis / 100.0

# Schijncontrole oogt op korte termijn hoog bij strakke sturing, maar brokkelt af na de schok
basis_schijn = np.clip(0.35 + 0.60 * d - 0.25 * r, 0.0, 1.0)
schok = np.zeros_like(t, dtype=float)
schok[23:] = -0.45 * d * (1.0 - 0.5 * r)
schijncontrole = np.clip(basis_schijn + schok + rng.normal(0, 0.03 * n, size=len(t)), 0.0, 1.0) * 100

# Leer- en adaptatievermogen groeit met ruimte en gecontroleerde ruis, maar lijdt onder hoge druk
leercurve = 1.0 - np.exp(-t / (10.0 + 18.0 * d))
ruis_effect = np.where(n <= 0.65, 0.15 * n, -0.35 * (n - 0.65))
impuls_reactie = np.zeros_like(t, dtype=float)
impuls_reactie[23:] = (0.20 * r - 0.55 * d) * (0.5 + 0.5 * n)

leren = np.clip((0.20 + 0.70 * r * leercurve + ruis_effect + impuls_reactie) * 100, 0.0, 100.0)

kantelpunt_index = (druk >= 70 and ruimte <= 35)
schok_val = leren[23] - leren[28]

with col_plot:
    if kantelpunt_index and ruis >= 50:
        st.error("Kantelpunt bereikt: hoge sturing + weinig ruimte + schok → adaptatie zakt weg terwijl schijncontrole vertraagd breekt.")
    elif kantelpunt_index:
        st.warning("Kwetsbare zone: schijncontrole oogt strak, maar het systeem mist buffer voor een onverwachte prikkel.")
    else:
        st.success("Adaptieve zone: ruimte en prikkels blijven vertaalbaar naar leervermogen.")

    df = pd.DataFrame(
        {
            "Stap": t,
            "Leer- en adaptatievermogen": leren,
            "Schijncontrole": schijncontrole,
        }
    ).set_index("Stap")

    st.line_chart(df, height=340)
    st.caption("Bij stap 24 treft een onverwachte praktijkprikkel het systeem (zonder direct ingrijpen van bovenaf).")
    st.metric("Reactie op prikkel (stap 24 → 29)", f"{-schok_val:+.1f} punten")

