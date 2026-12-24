# E-LoST

> Never lost in translation.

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

## Source PDFs

Original PDF sources are kept in `sources/`, beside `data/`. The app does not read these PDFs directly; it reads the extracted CSV files in `data/`. The PDFs are kept for citation, verification, and documentation.

| File in `sources/` | Source | Use in E-LoST |
|---|---|---|
| `allen2022_bantayanon.pdf` | Allen (2022) | RRL support on Bantayanon as a separate low-resource language. No data extracted. |
| `fariola2026_language_choice.pdf` | Fariola et al. (2026), Language Choice | RRL support on language choice and location/context. No data extracted. |
| `zorc1977_cebuan_bisayan.pdf` | Zorc (1977) | RRL support on Bisayan classification. "Cebuan" here is Zorc's branch name, not the language name used in the app. No data extracted. |
| `layague2016_bantayanon_dictionary.pdf` | Layague (2016) | Bantayanon supplement. Extracted to `data/bantayanon_english_features_layague2016.csv`. |
| `baran2023_amini_ang_linawis.pdf` | Baran (2023), Amini ang Linawis | Linawis (Madridejos) grammatical sketch. Extracted to `data/linawis_amini_features_baran2023.csv` for detection only. |
| `baran2024_amo_lat.pdf` | Baran (2024), Amo Lat | Linawis second-position discourse particles. Extracted to `data/linawis_amo_lat_features_baran2024.csv` for detection only. |

Carabio-Sexon (2007), the main source, and Wolff (1972), the Cebuano supplement, are cited in the Sources section above. Their extracted data are in `data/` as CSV files. Wolff (1972) was extracted from the GITenberg copy of Project Gutenberg ebook #40074.

## Limitations

### Wolff (1972) is old
Wolff (1972) is old, but it remains the foundational Cebuano dictionary, and newer Cebuano dictionary tools are still largely based on it. E-LoST does not rely on Wolff alone: the Carabio-Sexon (2007) Cebuano column is checked first, and Wolff is used only as a supplement. Wolff spelling is preserved in the CSV, for example `tawu` and `kamut`. The app normalizes accents and o/u and e/i variants only for matching, so everyday spellings like `tawo` and `kamot` can still match.

### Carabio-Sexon focuses on Bantayan Municipality
Bantayanon has three varieties: Binantayanun (Bantayan), Linawis (Madridejos), and Sinantapihanun (Santa Fe). The main translation data, Carabio-Sexon (2007), focuses on Binantayanon in the Municipality of Bantayan, not the whole island equally.

### Baran is enough for Linawis detection, not Linawis translation
Baran (2023, 2024) describes Linawis, the Madridejos variety, including its grammar and discourse particles. This is enough to support Linawis marker detection when the location is in Madridejos, but it is not a Linawis translation lexicon. Translation in Bantayan Island mode still comes mainly from Carabio-Sexon Binantayanon data.

### No Sinantapihanun (Santa Fe) lexical source yet
Sinantapihanun is the Santa Fe variety of Bantayanon. No published lexical source for Sinantapihanun was found that could be extracted like Carabio-Sexon or Baran, so Santa Fe-specific translation is not yet covered. This is a limitation and a direction for future work.

For these reasons, E-LoST currently uses one Bantayan Island mode, rather than separate translation modes for Bantayan, Madridejos, and Santa Fe.

## Notes

Words with no match in the CSV files are shown in brackets, for example `[word]`. No translations are invented.

## Run

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
