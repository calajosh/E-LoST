# E-LoST - Escala Location-Sensitive Translator
# Never lost in translation.
# Special Problem project
# data/ = CSV source of truth

import csv, re, unicodedata
from pathlib import Path
import streamlit as st
from streamlit_js_eval import get_geolocation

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
BANTAYAN_ZIP = {"6052": "Bantayan", "6053": "Madridejos", "6047": "Santa Fe"}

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

def resolve_location(lat, lon, override, zip_code):
    if override in ("Bantayan", "Cebu"):
        return override, "Manual switch"
    if zip_code in BANTAYAN_ZIP:
        return "Bantayan", f"ZIP {zip_code} · {BANTAYAN_ZIP[zip_code]}"
    if zip_code.isdigit() and len(zip_code) == 4:
        return "Cebu", f"ZIP {zip_code} · Outside Bantayan Island"
    try:
        lat_f, lon_f = float(lat), float(lon)
    except ValueError:
        return None, "Invalid lat / long"
    mode = "Bantayan" if 11.10 <= lat_f <= 11.30 and 123.60 <= lon_f <= 123.95 else "Cebu"
    return mode, f"({lat}, {lon})"

def detect(text, markers):
    return [norm(clean_word(w)) for w in text.split() if norm(clean_word(w)) in markers]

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

def spread(items, count):
    if len(items) <= count:
        return items
    step = len(items) / count
    return [items[int(i * step)] for i in range(count)]

def get_word_examples(d, location, direction, count=9):
    field = "english" if direction == "English → Dialect" else (
        "bantayanon" if location == "Bantayan" else "cebuano")
    words, seen = [], set()
    for r in d["carabio"]:
        w = (r.get(field) or "").strip()
        if w and " " not in w and len(w) > 2 and w.isalpha() and norm(w) not in seen:
            seen.add(norm(w))
            words.append(w)
    return spread(words, count)

def get_story_examples(d, location, direction, count=6):
    if location != "Bantayan":
        return []
    field = "english_translation" if direction == "English → Dialect" else "bantayanon_sentence"
    sents, seen = [], set()
    for r in d["stories"]:
        s = (r.get(field) or "").strip()
        if s and 2 <= len(s.split()) <= 7 and len(s) <= 60 and norm(s) not in seen:
            seen.add(norm(s))
            sents.append(s)
    return spread(sents, count)

def theme_css(mode):
    light = """
      color-scheme:light;
      --bg:linear-gradient(180deg,#e0f7ff 0%,#ffffff 38%);
      --text:#0f172a; --muted:#475569; --title:#082f49; --name:#334155;
      --card:#ffffff; --border:#bae6fd; --pill-bg:#e0f7ff; --pill-text:#075985;
      --pill-small:#0369a1; --input:#ffffff; --expander:rgba(255,255,255,.92);
    """
    night = """
      color-scheme:dark;
      --bg:linear-gradient(180deg,#082f49 0%,#0f172a 45%);
      --text:#e2e8f0; --muted:#cbd5e1; --title:#f0f9ff; --name:#cbd5e1;
      --card:#1e293b; --border:#0369a1; --pill-bg:#0c4a6e; --pill-text:#e0f2fe;
      --pill-small:#7dd3fc; --input:#1e293b; --expander:rgba(30,41,59,.95);
    """
    if mode == "Light":
        return f":root {{ {light} }}"
    if mode == "Night":
        return f":root {{ {night} }}"
    return f":root {{ {light} }} @media (prefers-color-scheme: dark) {{ :root {{ {night} }} }}"

def cb_swap():
    st.session_state.direction = (
        "English → Dialect" if st.session_state.direction == "Dialect → English"
        else "Dialect → English"
    )
    st.session_state.input_text = st.session_state.get("last_result", "")
    st.session_state.last_result = ""

def cb_example(word):
    st.session_state.input_text = word
    st.session_state.last_result = ""
    st.session_state.auto_translate = True

def cb_clear():
    st.session_state.input_text = ""
    st.session_state.last_result = ""

def cb_detect():
    st.session_state.detect = True
    st.session_state.detect_done = False

st.set_page_config(page_title="E-LoST", layout="centered")
for key, val in [("theme_mode", "Device"), ("lat", "11.20"), ("lon", "123.75"),
                 ("override", "Use lat/long"), ("zip_code", ""), ("detect", True),
                 ("detect_done", False), ("input_text", ""), ("direction", "Dialect → English"),
                 ("last_result", ""), ("auto_translate", False)]:
    if key not in st.session_state:
        st.session_state[key] = val
if st.session_state.theme_mode == "Follow device":
    st.session_state.theme_mode = "Device"

st.markdown(f"""
<style>
  {theme_css(st.session_state.theme_mode)}
  .stApp {{ background:var(--bg) !important; color:var(--text) !important; }}
  .block-container {{ max-width:680px; padding:1rem 1rem 3rem; }}
  header[data-testid="stHeader"] {{ display:none !important; }}
  [data-testid="stToolbar"] {{ display:none !important; }}
  .stApp p, .stApp label, .stApp span, .stApp div,
  [data-testid="stMarkdownContainer"] p, [data-testid="stWidgetLabel"] p,
  [data-testid="stRadio"] label p, [data-testid="stCaptionContainer"] p,
  [data-testid="stExpander"] summary p {{ color:var(--text) !important; }}
  [data-testid="stCaptionContainer"] p {{ color:var(--muted) !important; }}
  .elost-logo {{ font-size:34px; font-weight:900; letter-spacing:-1px; line-height:1; color:var(--title) !important; }}
  .elost-logo span {{ color:#00a9e0 !important; }}
  .elost-name {{ font-size:13px; font-weight:700; color:var(--name) !important; margin-top:4px; }}
  .elost-tag {{ font-size:13px; color:var(--muted) !important; padding:6px 2px 8px; }}
  .elost-help {{ font-size:13px; color:var(--muted) !important; padding:0 2px 10px; }}
  .elost-pill {{ display:block; text-align:center; color:var(--pill-text) !important; border-radius:14px;
    background:var(--pill-bg); border:1.5px solid #38bdf8; padding:9px 12px; font-size:14px; font-weight:800;
    margin:4px 0 12px; word-break:break-word; }}
  .elost-pill small {{ font-weight:600; color:var(--pill-small) !important; }}
  .elost-card {{ background:var(--card); border:1px solid var(--border); border-left:6px solid #00a9e0; border-radius:18px;
    padding:18px; margin:14px 0; box-shadow:0 12px 30px rgba(3,105,161,.14); }}
  .elost-output {{ font-size:clamp(24px,6vw,30px); font-weight:900; color:#0284c7 !important; word-wrap:break-word; line-height:1.25; }}
  .elost-meta, .elost-meta b {{ color:var(--muted) !important; font-size:13px; margin-top:8px; line-height:1.6; }}
  .elost-footer {{ text-align:center; color:var(--muted) !important; font-size:12px; line-height:1.7;
    margin-top:28px; padding-top:16px; border-top:1px solid var(--border); }}
  .elost-footer b {{ color:var(--text) !important; }}
  div[data-testid="stButton"] button {{ width:100%; min-height:48px; border-radius:14px; font-size:15px; font-weight:800; }}
  div[data-testid="stButton"] button[kind="secondary"] {{ background:var(--card) !important; color:#0284c7 !important; border:1.5px solid #38bdf8; }}
  div[data-testid="stButton"] button[kind="secondary"] p {{ color:#0284c7 !important; }}
  div[data-testid="stButton"] button[kind="primary"] {{
    background:linear-gradient(90deg,#0284c7,#00a9e0) !important; color:#fff !important; border:none; font-size:17px; min-height:54px;
    box-shadow:0 10px 24px rgba(0,169,224,.30); }}
  div[data-testid="stButton"] button[kind="primary"] p {{ color:#fff !important; }}
  textarea, input {{ border-radius:14px !important; font-size:16px !important;
    background:var(--input) !important; color:var(--text) !important; -webkit-text-fill-color:var(--text) !important; }}
  textarea::placeholder, input::placeholder {{ color:var(--muted) !important; -webkit-text-fill-color:var(--muted) !important; opacity:1; }}
  textarea {{ border:1.5px solid #38bdf8 !important; }}
  div[data-testid="stRadio"] > div {{ gap:8px; flex-wrap:wrap; }}
  div[data-testid="stExpander"] {{ background:var(--expander) !important; border:1px solid var(--border); border-radius:16px; margin-top:16px; }}
  @media (max-width:640px) {{ .block-container {{ padding:0.8rem 0.85rem 2.5rem; }} }}
</style>
""", unsafe_allow_html=True)

c_logo, c_theme = st.columns([1.2, 1.8], vertical_alignment="center")
with c_logo:
    st.markdown('<div class="elost-logo">E-<span>LoST</span></div>'
                '<div class="elost-name">Escala Location-Sensitive Translator</div>',
                unsafe_allow_html=True)
with c_theme:
    st.radio("Theme", ["Device", "Light", "Night"], key="theme_mode",
             horizontal=True, label_visibility="collapsed")

st.markdown('<div class="elost-tag">Never lost in translation.</div>'
            '<div class="elost-help">1. Check location &nbsp; 2. Type a word &nbsp; 3. Tap Translate</div>',
            unsafe_allow_html=True)

d, layague, markers = load_all()
missing = [FILES[k] for k, v in d.items() if not v]
if missing:
    st.warning("Missing / empty: " + ", ".join(missing))

if st.session_state.detect and not st.session_state.detect_done:
    loc = get_geolocation()
    if loc and loc.get("coords"):
        st.session_state.lat = str(round(loc["coords"]["latitude"], 6))
        st.session_state.lon = str(round(loc["coords"]["longitude"], 6))
        st.session_state.detect = False
        st.session_state.detect_done = True
        st.rerun()

location, location_label = resolve_location(
    st.session_state.lat, st.session_state.lon,
    st.session_state.override, st.session_state.zip_code.strip()
)

if location:
    plain = "You are in Bantayan Island · Bantayanon" if location == "Bantayan" else "You are in Cebu · Cebuano"
    st.markdown(f'<div class="elost-pill">{plain}<br><small>{location_label} · wrong? open Settings below</small></div>', unsafe_allow_html=True)
else:
    st.warning("Location not set. Open Settings below.")

c_dir, c_swap = st.columns([3, 1])
with c_dir:
    direction = st.radio("I want to translate", ["Dialect → English", "English → Dialect"],
                         key="direction", horizontal=True)
with c_swap:
    st.write("")
    st.button("Swap", on_click=cb_swap, use_container_width=True)

dialect_name = "Bantayanon" if location == "Bantayan" else "Cebuano"
placeholder = f"Type {dialect_name} here..." if direction == "Dialect → English" else "Type English here..."
text = st.text_area("Input", key="input_text", height=100, placeholder=placeholder, label_visibility="collapsed")

c_clear, c_go = st.columns([1, 2])
with c_clear:
    st.button("Clear", on_click=cb_clear, use_container_width=True)
with c_go:
    go = st.button("Translate", type="primary", use_container_width=True)

if st.session_state.auto_translate:
    go = True
    st.session_state.auto_translate = False

if go:
    if not location:
        st.error("Set your location in Settings below first.")
    elif not text.strip():
        st.error("Type a word first, or tap an example below.")
    else:
        result, src = None, None
        if location == "Bantayan":
            for s in d["stories"]:
                if direction == "Dialect → English" and norm(s.get("bantayanon_sentence")) == norm(text):
                    result, src = s["english_translation"], "Carabio-Sexon (2007) stories"
                    break
                if direction == "English → Dialect" and norm(s.get("english_translation")) == norm(text):
                    result, src = s["bantayanon_sentence"], "Carabio-Sexon (2007) stories"
                    break
        if not result:
            out, sources = [], set()
            for w in text.split():
                t, s = translate_word(w, location, direction, d, layague)
                out.append(t if t else f"[{clean_word(w)}]")
                if s:
                    sources.add(s)
            result, src = " ".join(out), ", ".join(sorted(sources)) or "No match found"
        st.session_state.last_result = "" if "[" in result else result
        hits = detect(text, markers) if direction == "Dialect → English" else []
        st.markdown(f"""
        <div class="elost-card">
          <div class="elost-output">{result}</div>
          <div class="elost-meta"><b>{dialect_name} mode</b> · {direction}<br>Source: {src}</div>
        </div>""", unsafe_allow_html=True)
        if "[" in result:
            st.caption("Words in [brackets] were not found in the dictionary, so they were not guessed.")
        if hits:
            st.caption("Linawis markers detected (Baran): " + ", ".join(hits))

word_ex = get_word_examples(d, location, direction, 9)
story_ex = get_story_examples(d, location, direction, 6)
with st.expander(f"Try an example • {len(word_ex) + len(story_ex)} examples", expanded=False):
    st.caption("Tap one — result will appear above.")
    st.markdown("**Words**")
    for i in range(0, len(word_ex), 3):
        cols = st.columns(3)
        for col, ex in zip(cols, word_ex[i:i + 3]):
            col.button(ex, key=f"wex_{direction}_{location}_{ex}",
                       on_click=cb_example, args=(ex,), use_container_width=True)
    if story_ex:
        st.markdown("**Sample sentences from Carabio-Sexon (2007)**")
        for i in range(0, len(story_ex), 2):
            cols = st.columns(2)
            for col, ex in zip(cols, story_ex[i:i + 2]):
                col.button(ex, key=f"sex_{direction}_{location}_{ex}",
                           on_click=cb_example, args=(ex,), use_container_width=True)
    elif location == "Cebu":
        st.caption("Sentence examples are Bantayanon stories only, so Cebu mode shows words.")

with st.expander("Settings: location", expanded=False):
    st.radio("Location", ["Use lat/long", "Bantayan", "Cebu"], key="override", horizontal=True,
             help="Use lat/long = GPS. Bantayan / Cebu = manual switch.")
    if st.session_state.override == "Use lat/long":
        st.caption("GPS is primary. ZIP is fallback if GPS is wrong or denied.")
        st.button("Detect my location", use_container_width=True, on_click=cb_detect)
        c1, c2 = st.columns(2)
        c1.text_input("Latitude", key="lat")
        c2.text_input("Longitude", key="lon")
        st.text_input("ZIP code (optional fallback)", key="zip_code", placeholder="e.g. 6052", max_chars=4)
        st.caption("6052 Bantayan · 6053 Madridejos · 6047 Santa Fe · other ZIP = Cebu mode")
    else:
        st.caption(f"Manual mode: {st.session_state.override}. GPS, lat/long, and ZIP are hidden.")

with st.expander("How E-LoST decides", expanded=False):
    st.markdown("""
**E-LoST is rule-based.** It does not guess. Location selects the dialect,
then it matches words against the sources below.

**1. Location — GPS / ZIP / manual switch**

Used for: inside Bantayan Island = Bantayanon mode, outside = Cebuano mode.
ZIP 6052 Bantayan, 6053 Madridejos, 6047 Santa Fe.

**2. Main dictionary — Carabio-Sexon (2007)**

Carabio-Sexon, M. (2007). *Bantayanon: A Lexical Comparison and
Sociolinguistic Description.* MSU-Iligan Institute of Technology.

Used for: English ↔ Bantayanon / Cebuano word pairs, Binantayanon
(Bantayan Municipality), plus 6 sample story sentences.

**3. Bantayanon supplement — Layague (2016)**

Layague, E. (2016). *Bantayanon-English nga Diksyonaryo.*

Used for: Bantayanon → English words not in Carabio-Sexon.

**4. Cebuano supplement — Wolff (1972)**

Wolff, J. U. (1972). *A Dictionary of Cebuano Visayan.*

Used for: Cebuano ↔ English words not in Carabio-Sexon.

**5. Linawis markers — Baran (2023, 2024)**

Baran, J. (2023). *Amini ang Linawis.* UP Working Papers in Linguistics, 2(2).

Baran, J. (2024). *Amo Lat.* The Archive, 5(1).

Used for: detection note only, not translation.

Note: words not found are shown in [brackets], not guessed.
No Sinantapihanun (Santa Fe) lexicon yet. Source PDFs are not
redistributed in this repository.
    """)
    st.caption(" | ".join(f"{k}: {len(v)}" for k, v in d.items()))

st.markdown("""
<div class="elost-footer">
  <b>E-LoST — Escala Location-Sensitive Translator</b> • Special Problem Project<br>
  Built by Joshua Escala • UP Cebu • MS Computer Science Student<br>
  Rule-based system. Location-sensitive dictionary translation, word-for-word, not full sentence translation.
</div>
""", unsafe_allow_html=True)