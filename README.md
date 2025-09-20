# Svea Solar SEO Dashboard

Streamlit-dashboard för SEO KPI:er, toppsidor, keyword-opportunities och ROI-simulering.

## 🚀 Snabbstart (lokalt)

```bash
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

- Ladda upp dina filer i sidopanelen **eller** lägg `sveasolar_data.csv` och (valfritt) `site_audit.csv` i samma mapp som `app.py`.

## ☁️ Deploy på Streamlit Community Cloud

1. Lägg `app.py` och `requirements.txt` i ett nytt GitHub-repo.
2. Gå till **streamlit.io/cloud** → ”Deploy an app” → välj repo och fil `app.py`.
3. Appen får en permanent URL.

## 📄 Datamappning (robust)

Appen försöker automatiskt hitta kolumner med smärre skillnader i namn (sv/eng).

**Ranking/Traffic CSV (minimikrav för smarta vyer):**
- URL-kolumn: t.ex. `Current URL`, `URL`, `Adress`, `Länk`, `Page URL`
- Traffic-kolumn: t.ex. `Current Organic Traffic`, `Organic Traffic`, `Traffic`, `Trafik`, `Sessions`
- (Valfri) Branded-flagga: `Branded`, `Brand`, `Varumärke`, `Branded?`

**Site Audit CSV/ZIP (Ahrefs):**
- Issue: `Issue`, `Problem`, `Issue name`
- Affected: `Affected`, `Pages affected`, `No. of affected URLs`, `URLs affected`
- (Valfri) Weight/Severity: `Weight`, `Impact weight`, `Severity`, `Priority`
- (Valfri) Recommendation: `Recommendation`, `Recommended action`, `Rekommendation`

## 🧪 Demo-data
I mappen `sample-data/` finns exempel-CSV:er som appen läser om du inte laddar upp egna.
