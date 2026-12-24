"""
E-LoST - Escala Location-Sensitive Translator
Never lost in translation.
Special Problem project for INC completion, presentation and defense.
streamlit_app.py beside README.md, data/ and sources/ in repo root

8 CSV in data/:
  bantayanon_cebuano_english_carabio_sexon2007.csv
  bantayanon_stories_carabio_sexon2007.csv
  bantayanon_english_features_layague2016.csv
  cebuano_english_wolff1972.csv
  cebuano_no_match_wolff1972.csv
  cebuano_uncertain_wolff1972.csv
  linawis_amini_features_baran2023.csv
  linawis_amo_lat_features_baran2024.csv

sources/ = PDF sources for citation/verification, app does not read them
"""
import csv, re, unicodedata
from pathlib import Path
import streamlit as st

# paths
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

# normalize for matching only, csv unchanged
def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower().strip())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z\- ]", "", s)
    return s.replace("o", "u").replace("e", "i")

def clean_word(w):
    return w.strip().lower().strip("?.,!;:")

@st.cache_data
def load_all():
    d = {k: load_csv(v) for k, v in FILES.items()}

    # layague supplement, bantayan only
    layague = {}
    for r in d["layague"]:
        b = r.get("bantayanon") or r.get("word") or r.get("text") or r.get("form")
        e = r.get("english") or r.get("gloss")
        if b and e:
            layague[norm(b)] = e

    # baran detection only, not translation
    markers = set()
    for r in d["baran23"] + d["baran24"]:
        v = r.get("form") or r.get("marker") or r.get("particle") or r.get("feature") or r.get("word") or r.get("text")
        if v:
            markers.add(norm(v))

    return d, layague, markers

def is_bantayan(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
    except ValueError:
        return None
    return "Bantayan" if 11.10 <= lat <= 11.30 and 123.60 <= lon <= 123.95 else "Cebu"

def detect(text, markers):
    return [norm(clean_word(w)) for w in text.split() if norm(clean_word(w)) in markers]

def translate_word(word, location, direction, d, layague):
    w = norm(clean_word(word))

    # carabio main, both modes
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

    # layague supplement
    if location == "Bantayan" and direction == "Dialect → English" and w in layague:
        return layague[w], "Layague (2016)"

    # wolff supplement, cebu only
    if location == "Cebu":
        for r in d["wolff"]:
            if direction == "Dialect → English" and w == norm(r.get("text")):
                return r["gloss"], "Wolff (1972)"
            if direction == "English → Dialect" and w == norm(r.get("gloss")):
                return r["text"], "Wolff (1972)"

    return None, None

# ui
st.set_page_config(page_title="E-LoST", layout="centered")
st.markdown("<h1 style='color:#1a7a3a;'>E-LoST</h1>", unsafe_allow_html=True)
st.markdown("**Escala Location-Sensitive Translator** — Bantayanon ↔ English / Cebuano ↔ English")
st.caption("Never lost in translation.")
st.caption("Carabio-Sexon (2007) main, Binantayanon (Bantayan). Layague (2016) supplement. Wolff (1972) Cebuano supplement. Baran (2023, 2024) Linawis detection only.")

d, layague, markers = load_all()
st.caption(" | ".join(f"{k}: {len(v)}" for k, v in d.items()))
missing = [FILES[k] for k, v in d.items() if not v]
if missing:
    st.warning("Missing / empty: " + ", ".join(missing))

st.markdown("### Location")
c1, c2 = st.columns(2)
lat = c1.text_input("Latitude", value="11.20")
lon = c2.text_input("Longitude", value="123.75")
location = is_bantayan(lat, lon)
override = st.radio("Manual switch", ["Use lat/long", "Bantayan", "Cebu"], horizontal=True)
if override != "Use lat/long":
    location = override
if location:
    st.success(f"Mode: {'Bantayan Island (Bantayanon)' if location == 'Bantayan' else 'Cebuano'} ({lat}, {lon})")
else:
    st.warning("Enter valid lat / long.")

direction = st.radio("Direction", ["Dialect → English", "English → Dialect"], horizontal=True)
text = st.text_area("Input", height=80)

st.markdown("<style>div[data-testid='stButton'] button[kind='primary']{background:black;color:white;border:1px solid black}</style>", unsafe_allow_html=True)

if st.button("Translate", type="primary"):
    if not location or not text.strip():
        st.error("Set location and input first.")
    else:
        result, src = None, None

        # exact story match, bantayan only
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
        st.markdown("### Output")
        st.markdown(f"**{result}**")
        st.markdown(f"**Mode:** {'Bantayan Island' if location == 'Bantayan' else 'Cebu'} | **Direction:** {direction}")
        st.markdown(f"**Sources:** {src}")
        if hits:
            st.caption("Linawis markers detected (Baran): " + ", ".join(hits))
        st.caption("[word] = no match in CSV, not invented.")
        st.caption("Main data: Carabio-Sexon (2007), Binantayanon (Bantayan). Baran = Linawis detection only, not translation. No Sinantapihanun (Santa Fe) lexicon yet.")
