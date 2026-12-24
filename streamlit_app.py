# E-LoST - Escala Location-Sensitive Translator
# Never lost in translation.
# Special Problem project
# data/ = CSV source of truth, sources/ = PDF docs only

import csv, re, unicodedata
from pathlib import Path
import streamlit as st
from streamlit_js_eval import get_geolocation  # browser GPS

# --- file loading ---
def data_path(name):
    here = Path(__file__).resolve().parent
    for p in [here / "data" / name, here / name, Path.cwd() / "data" / name]:
        if p.exists():
            return p
    return here / "data" / name

def load_csv(name):
    p = data_path(name)
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig") as f:
        return [{k.strip(): (v.strip() if isinstance(v, str) else "") for k, v in r.items() if k}
                for r in csv.DictReader(f)]

FILES = {
    "carabio": "bantayanon_cebuano_english_carabio_sexon2007.csv",
    "stories": "bantayanon_stories_carabio_sexon2007.csv",
    "layague": "bantayanon_english_features_layague2016.csv",
    "wolff": "cebuano_english_wolff1972.csv",
    "wolff_no": "cebuano_no_match_wolff1972.csv",
    "wolff_unc": "cebuano_uncertain_wolff1972.csv",
    "baran23": "linawis_amini_features_baran2023.csv",
    "baran24": "linawis_amo_lat_features_baran2024.csv",
}

# --- text matching ---
# normalize only, CSV spelling dili usbon
def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower().strip())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z\- ]", "", s)
    return s.replace("o", "u").replace("e", "i")

def clean_word(w):
    return w.strip().lower().strip("?.,!;:")

# --- load data ---
@st.cache_data
def load_all():
    d = {k: load_csv(v) for k, v in FILES.items()}
    layague = {}
    for r in d["layague"]:
        b = r.get("bantayanon") or r.get("word") or r.get("text") or r.get("form")
        e = r.get("english") or r.get("gloss")
        if b and e:
            layague[norm(b)] = e
    markers = set()
    for r in d["baran23"] + d["baran24"]:
        v = r.get("form") or r.get("marker") or r.get("particle") or r.get("feature") or r.get("word") or r.get("text")
        if v:
            markers.add(norm(v))
    return d, layague, markers

# --- location logic ---
def is_bantayan(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
    except ValueError:
        return None
    return "Bantayan" if 11.10 <= lat <= 11.30 and 123.60 <= lon <= 123.95 else "Cebu"

def detect(text, markers):
    return [norm(clean_word(w)) for w in text.split() if norm(clean_word(w)) in markers]

# --- translation logic ---
# Carabio main -> supplement -> [word]
def translate_word(word, location, direction, d, layague):
    w = norm(clean_word(word))
    for r in d["carabio"]:
        eng, ban, ceb = norm(r.get("english")), norm(r.get("bantayanon")), norm(r.get("cebuano"))
        src = f"Carabio-Sexon (2007) {r.get('list_type','')}".strip()
        if direction == "English → Dialect" and w == eng:
            return (r["bantayanon"] if location == "Bantayan" else r["cebuano"]), src
        if direction == "Dialect → English":
            if location == "Bantayan" and w == ban:
                return r["english"], src
            if location == "Cebu" and w == ceb:
                return r["english"], src
    if location == "Bantayan" and direction == "Dialect → English" and w in layague:
        return layague[w], "Layague (2016)"
    if location == "Cebu":
        for r in d["wolff"]:
            if direction == "Dialect → English" and w == norm(r.get("text")):
                return r["gloss"], "Wolff (1972)"
            if direction == "English → Dialect" and w == norm(r.get("gloss")):
                return r["text"], "Wolff (1972)"
    return None, None

# --- UI ---
# cyan blue + dark charcoal, mobile first
st.set_page_config(page_title="E-LoST", layout="centered")
st.markdown("""
<style>
  .stApp { background: linear-gradient(180deg,#e0f7ff 0%,#ffffff 45%); }
  .block-container { max-width:680px; padding:1.2rem 1rem 3rem; }
  header[data-testid="stHeader"] { background:transparent; }
  .elost-hero { text-align:center; padding:18px 8px 6px; }
  .elost-logo { font-size:clamp(48px,14vw,72px); font-weight:900; letter-spacing:-2px; line-height:1; color:#2b2b2b; }
  .elost-logo span { color:#00a9e0; }
  .elost-name { font-size:clamp(16px,4.5vw,19px); font-weight:700; color:#2b2b2b; margin-top:10px; }
  .elost-tag { color:#6b7280; font-size:14px; margin-top:4px; }
  .elost-section { font-size:17px; font-weight:800; color:#2b2b2b; margin:22px 0 8px; }
  .elost-pill { display:block; text-align:center; background:#e0f7ff; color:#075985; border:1px solid #7dd3fc;
                padding:10px 14px; border-radius:14px; font-size:14px; font-weight:700; margin:12px 0 4px;
                word-break:break-word; }
  .elost-card { background:#fff; border:1px solid #bae6fd; border-radius:20px; padding:20px; margin:16px 0;
                box-shadow:0 12px 32px rgba(0,169,224,.16); }
  .elost-output { font-size:clamp(24px,7vw,30px); font-weight:800; color:#0284c7; word-wrap:break-word; line-height:1.25; }
  .elost-meta { color:#4b5563; font-size:13px; margin-top:9px; line-height:1.5; }
  div[data-testid="stButton"] button {
    width:100%; min-height:52px; border-radius:14px; font-size:16px; font-weight:700; }
  div[data-testid="stButton"] button[kind="primary"] {
    background:#00a9e0; color:#fff; border:none; font-size:17px; font-weight:800;
    box-shadow:0 10px 24px rgba(0,169,224,.30); }
  div[data-testid="stButton"] button[kind="primary"]:hover { background:#0284c7; color:#fff; }
  textarea, input { border-radius:14px !important; font-size:16px !important; }
  textarea { border:1.5px solid #bae6fd !important; }
  textarea:focus { border-color:#00a9e0 !important; box-shadow:0 0 0 3px rgba(0,169,224,.18) !important; }
  div[data-testid="stRadio"] > div { gap:8px; flex-wrap:wrap; }
  @media (max-width:640px) {
    .block-container { padding:0.8rem 0.9rem 2.5rem; }
    div[data-testid="stHorizontalBlock"] { flex-direction:row; gap:10px; }
    .elost-card { padding:18px 16px; border-radius:18px; }
  }
</style>
<div class="elost-hero">
  <div class="elost-logo">E-<span>LoST</span></div>
  <div class="elost-name">Escala Location-Sensitive Translator</div>
  <div class="elost-tag">Never lost in translation.</div>
  <div class="elost-tag">Bantayanon ↔ English &nbsp;/&nbsp; Cebuano ↔ English</div>
</div>
""", unsafe_allow_html=True)

d, layague, markers = load_all()
missing = [FILES[k] for k, v in d.items() if not v]
if missing:
    st.warning("Missing / empty: " + ", ".join(missing))

# --- location ---
st.markdown('<div class="elost-section">Location</div>', unsafe_allow_html=True)
if "lat" not in st.session_state:
    st.session_state.lat = "11.20"
if "lon" not in st.session_state:
    st.session_state.lon = "123.75"
if "detect" not in st.session_state:
    st.session_state.detect = False

if st.button("Detect my location", use_container_width=True):
    st.session_state.detect = True

if st.session_state.detect:
    loc = get_geolocation()
    if loc and loc.get("coords"):
        new_lat = str(round(loc["coords"]["latitude"], 6))
        new_lon = str(round(loc["coords"]["longitude"], 6))
        if new_lat != st.session_state.lat or new_lon != st.session_state.lon:
            st.session_state.lat = new_lat
            st.session_state.lon = new_lon
            st.session_state.detect = False
            st.rerun()
    else:
        st.caption("Allow location permission sa browser...")

c1, c2 = st.columns(2)
lat = c1.text_input("Latitude", key="lat")
lon = c2.text_input("Longitude", key="lon")
location = is_bantayan(lat, lon)

override = st.radio("Manual switch", ["Use lat/long", "Bantayan", "Cebu"], horizontal=True)
if override != "Use lat/long":
    location = override

if location:
    mode_label = "Bantayan Island · Bantayanon" if location == "Bantayan" else "Cebu · Cebuano"
    st.markdown(f'<div class="elost-pill">{mode_label}<br>({lat}, {lon})</div>', unsafe_allow_html=True)
else:
    st.warning("Enter valid lat / long.")

# --- input ---
st.markdown('<div class="elost-section">Translate</div>', unsafe_allow_html=True)
direction = st.radio("Direction", ["Dialect → English", "English → Dialect"], horizontal=True)
text = st.text_area("Input", height=90, placeholder="Type word or phrase here...", label_visibility="collapsed")

if st.button("Translate", type="primary", use_container_width=True):
    if not location or not text.strip():
        st.error("Set location and input first.")
    else:
        result, src = None, None
        if location == "Bantayan" and direction == "Dialect → English":
            for s in d["stories"]:
                if norm(s.get("bantayanon_sentence")) == norm(text):
                    result, src = s["english_translation"], "Carabio-Sexon (2007) Appendix E"
                    break
        if not result:
            out, sources = [], set()
            for w in text.split():
                t, s = translate_word(w, location, direction, d, layague)
                out.append(t if t else f"[{clean_word(w)}]")
                if s:
                    sources.add(s)
            result, src = " ".join(out), ", ".join(sorted(sources)) or "No match in CSV"
        hits = detect(text, markers) if direction == "Dialect → English" else []
        st.markdown(f"""
        <div class="elost-card">
          <div class="elost-output">{result}</div>
          <div class="elost-meta"><b>Mode:</b> {'Bantayan Island' if location == 'Bantayan' else 'Cebu'}<br>
          <b>Direction:</b> {direction}<br><b>Sources:</b> {src}</div>
        </div>""", unsafe_allow_html=True)
        if hits:
            st.caption("Linawis markers detected (Baran): " + ", ".join(hits))
        st.caption("[word] = no match in CSV, not invented.")

# --- footer ---
st.markdown("---")
st.caption("Carabio-Sexon (2007) main, Binantayanon (Bantayan). Layague (2016) supplement. Wolff (1972) Cebuano supplement. Baran (2023, 2024) Linawis detection only, not translation. No Sinantapihanun (Santa Fe) lexicon yet.")
st.caption(" | ".join(f"{k}: {len(v)}" for k, v in d.items()))