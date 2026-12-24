# E-LoST

E-LoST (Escala Location-Sensitive Translator) is a location-sensitive translation app for Bantayan Island, developed for Special Problem.

It translates Bantayanon <-> English and Cebuano <-> English based on location. If the coordinates are within Bantayan Island (lat 11.10-11.30, lon 123.60-123.95), it uses Bantayanon mode. Outside that range, it uses Cebuano mode. Latitude/longitude input and a manual Bantayan/Cebu switch are provided for testing.

## Sources

E-LoST uses 8 CSV files in `data/` as its single source of truth:

- **Carabio-Sexon (2007) — main source**
    - `bantayanon_cebuano_english_carabio_sexon2007.csv` — 697 rows, Bantayanon / Cebuano / English lexicon
    - `bantayanon_stories_carabio_sexon2007.csv` — 56 rows, Appendix E story sentences
    - Focus: Binantayanon, Municipality of Bantayan

- **Layague (2016) — Bantayanon supplement**
    - `bantayanon_english_features_layague2016.csv`
    - Used only when a word is not found in Carabio-Sexon

- **Wolff (1972) — Cebuano supplement**
    - `cebuano_english_wolff1972.csv` — 657 rows extracted for concepts matching the Carabio-Sexon English list
    - `cebuano_no_match_wolff1972.csv` — 15 concepts with no clear Wolff entry
    - `cebuano_uncertain_wolff1972.csv` — 31 uncertain candidates, not used in translation
    - Extracted from the GITenberg copy of Project Gutenberg ebook #40074, *A Dictionary of Cebuano Visayan* by John U. Wolff

- **Baran (2023, 2024) — detection only**
    - `linawis_amini_features_baran2023.csv`
    - `linawis_amo_lat_features_baran2024.csv`
    - Linawis (Madridejos) markers for language detection support, not used for translation

## Notes

Bantayanon varieties include Binantayanon (Bantayan), Linawis (Madridejos), and Sinantapihanun (Santa Fe). The main translation data in this project is Carabio-Sexon (2007), which focuses on the Municipality of Bantayan.

Wolff (1972) spelling is preserved in the CSV, for example `tawu` and `kamut`. The app normalizes accents and o/u and e/i variants only for matching, so everyday spellings like `tawo` and `kamot` can still match.

Words with no match in the CSV files are shown in brackets, for example `[word]`. No translations are invented.

## Run

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
