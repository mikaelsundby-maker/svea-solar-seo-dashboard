
import os, re, math, io
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px

st.set_page_config(page_title="Svea Solar SEO Dashboard", layout="wide")

# ========= Helpers =========
def section(title, subtitle=None):
    st.markdown(f"## {title}")
    if subtitle:
        st.markdown(f"<span style='color:#6b7280;font-size:13px'>{subtitle}</span>", unsafe_allow_html=True)

def read_csv_safely(buf_or_path):
    # Accepts file-like buffer (from uploader) or path
    try:
        if hasattr(buf_or_path, "read"):
            buf_or_path.seek(0)
            return pd.read_csv(buf_or_path, engine="python")
    except Exception:
        pass

    if isinstance(buf_or_path, str) and os.path.exists(buf_or_path):
        for sep in [",",";","\t","|"]:
            for enc in ["utf-8","utf-8-sig","latin1"]:
                try:
                    return pd.read_csv(buf_or_path, sep=sep, encoding=enc, engine="python")
                except Exception:
                    pass
        try:
            return pd.read_csv(buf_or_path, engine="python")
        except Exception:
            return None
    return None

def pick(cols, *options):
    # find first matching column (case-insensitive, ignore whitespace & punctuation)
    def norm(s): return re.sub(r"[\s_/-]+","", str(s).strip().lower())
    normed = {norm(k): k for k in cols}
    for opt in options:
        key = norm(opt)
        if key in normed:
            return normed[key]
    return None

# ========= Defaults =========
def_kpis = [
    {"label": "Total Organic Traffic", "value": 15591, "recommendation": "Öka non-branded andelen med mer content kring solceller & laddbox."},
    {"label": "Keywords in Top 3", "value": 42, "recommendation": "Fokusera på quick wins med hög volym + låg KD för att växa Top-3."},
    {"label": "Avg. Site Speed (LCP)", "value": "3.8s", "recommendation": "Optimera bilder och CSS för att nå <2.5s LCP."},
    {"label": "Critical Issues", "value": 120, "recommendation": "Åtgärda 404/duplicerade titlar först för störst SEO-effekt."},
]

def_branded = pd.DataFrame([
    {"name": "Branded", "value": 9826},
    {"name": "Non-Branded", "value": 5765},
])

def_trend = pd.DataFrame([
    {"month": "2025-04", "traffic": 13200, "top3": 36},
    {"month": "2025-05", "traffic": 14120, "top3": 38},
    {"month": "2025-06", "traffic": 14780, "top3": 39},
    {"month": "2025-07", "traffic": 15100, "top3": 41},
    {"month": "2025-08", "traffic": 15490, "top3": 42},
    {"month": "2025-09", "traffic": 15591, "top3": 42},
])

def_top_pages = pd.DataFrame([
    {"url": "/sv-se", "traffic": 8864},
    {"url": "/batteri", "traffic": 1877},
    {"url": "/solceller", "traffic": 1307},
    {"url": "/takbyte", "traffic": 324},
    {"url": "/blogg/effektavgift-effekttariff", "traffic": 223},
])

def_opps = pd.DataFrame([
    {"keyword": "laddbox", "volume": 5100, "position": 18, "kd": 21, "intent": "Transactional"},
    {"keyword": "solceller", "volume": 18000, "position": 12, "kd": 39, "intent": "Mixed"},
    {"keyword": "solceller pris", "volume": 7700, "position": 15, "kd": 31, "intent": "Commercial"},
    {"keyword": "batteri till solceller", "volume": 1600, "position": 14, "kd": 24, "intent": "Commercial"},
])

def_audit = pd.DataFrame([
    {"issue": "Missing/duplicate title tags", "affected": 120, "weight": 0.8, "recommendation": "Unika titlar för alla sidor, inkl. produkt- & bloggsidor."},
    {"issue": "Pagespeed problems (large images/CSS)", "affected": 85, "weight": 1.0, "recommendation": "Komprimera bilder, lazy load, optimera CSS/JS."},
    {"issue": "Broken internal links", "affected": 42, "weight": 0.9, "recommendation": "Rensa upp interna länkar som pekar till 404/redirects."},
    {"issue": "Orphan pages", "affected": 20, "weight": 0.7, "recommendation": "Länka in orphan pages från nav/blogg."},
    {"issue": "Canonical to redirects/4xx", "affected": 15, "weight": 1.0, "recommendation": "Sätt korrekta självpekande canonicals."},
])

def_audit["impact"] = (def_audit["affected"] * def_audit["weight"]).round().astype(int)

# ========= UI =========
st.title("Svea Solar SEO Dashboard")
st.caption("KPI:er med rekommendationer kopplat till lönsamhet och prioritering.")

st.sidebar.header("🔧 Dataimport")
st.sidebar.write("Ladda upp dina exporter här. Om inget laddas upp används demo/defaults.")

main_file = st.sidebar.file_uploader("Ranking/Traffic CSV", type=["csv"])
audit_file = st.sidebar.file_uploader("Site Audit (Ahrefs) CSV/ZIP", type=["csv","zip"])

DATA_PATH = "sveasolar_data.csv"  # fallback if no upload (local file in repo)
AUDIT_PATH = "site_audit.csv"

# Prefer uploaded files; fall back to bundled sample CSVs if present
df = None
if main_file is not None:
    df = read_csv_safely(main_file)
elif os.path.exists(DATA_PATH):
    df = read_csv_safely(DATA_PATH)

audit_df = None
if audit_file is not None:
    if audit_file.name.lower().endswith(".zip"):
        import zipfile, tempfile
        with tempfile.TemporaryDirectory() as td:
            zpath = os.path.join(td, "audit.zip")
            with open(zpath, "wb") as f:
                f.write(audit_file.getvalue())
            with zipfile.ZipFile(zpath, "r") as zf:
                zf.extractall(td)
            # find a likely CSV
            csvs = []
            for root, _, files in os.walk(td):
                for fn in files:
                    if fn.lower().endswith(".csv"):
                        csvs.append(os.path.join(root, fn))
            if csvs:
                # prefer something that looks like "all-issues"
                preferred = [p for p in csvs if re.search(r"all[-_ ]?issues", os.path.basename(p), re.I)]
                chosen = preferred[0] if preferred else csvs[0]
                audit_df = read_csv_safely(chosen)
    else:
        audit_df = read_csv_safely(audit_file)
elif os.path.exists(AUDIT_PATH):
    audit_df = read_csv_safely(AUDIT_PATH)

# working copies
kpis = def_kpis.copy()
branded = def_branded.copy()
trend = def_trend.copy()
pages = def_top_pages.copy()
opps = def_opps.copy()
audit = def_audit.copy()

# ========= Ranking/Traffic handling with robust column mapping =========
if df is not None and len(df):
    st.info(f"Datakälla: {getattr(main_file,'name', DATA_PATH)} • Rader: {df.shape[0]}")
    cols = list(df.columns)

    url_col = pick(cols, "Current URL", "URL", "Adress", "Länk", "Page URL")
    traffic_col = pick(cols, "Current Organic Traffic", "Organic Traffic", "Traffic", "Trafik", "Besök", "Sessions", "Visits")
    branded_col = pick(cols, "Branded", "Brand", "Är Branded", "Varumärke", "Branded?")

    try:
        if url_col and traffic_col:
            tp = df[[url_col, traffic_col]].copy()
            tp[traffic_col] = pd.to_numeric(tp[traffic_col], errors="coerce").fillna(0)
            tp = tp.groupby(url_col)[traffic_col].sum().sort_values(ascending=False).head(12).reset_index()
            tp.columns = ["url", "traffic"]
            pages = tp

        if branded_col and traffic_col:
            bsplit = df[[branded_col, traffic_col]].copy()
            bsplit[traffic_col] = pd.to_numeric(bsplit[traffic_col], errors="coerce").fillna(0)
            bsplit = bsplit.groupby(branded_col)[traffic_col].sum().reset_index()
            bsplit["name"] = bsplit[branded_col].apply(lambda x: "Branded" if str(x).lower() in ["true","1","yes","y","brand","branded"] else "Non-Branded")
            bsplit["value"] = bsplit[traffic_col]
            branded = bsplit[["name","value"]]
    except Exception as e:
        st.warning(f"Kunde inte tolka ranking-CSV (visar default): {e}")
else:
    st.info("Ingen ranking/traffic-fil uppladdad – visar demo/defaults.")

# ========= Site Audit handling =========
if audit_df is not None and len(audit_df):
    try:
        cols = list(audit_df.columns)
        issue_col = pick(cols, "Issue", "Problem", "Issue name")
        affected_col = pick(cols, "Affected", "Pages affected", "No. of affected URLs", "URLs affected", "Affected URLs")
        weight_col = pick(cols, "Weight", "Impact weight", "Severity", "Priority")
        reco_col = pick(cols, "Recommendation", "Recommended action", "Rekommendation")

        issue = audit_df[issue_col] if issue_col else pd.Series([])
        affected = pd.to_numeric(audit_df[affected_col], errors="coerce").fillna(0) if affected_col else pd.Series([])

        if weight_col:
            raw = audit_df[weight_col].astype(str).str.lower()
            sev_map = {"high":1.0,"hög":1.0,"critical":1.0,"medium":0.7,"medel":0.7,"low":0.4,"låg":0.4}
            weight = raw.map(lambda v: sev_map.get(v, None))
            if weight.isna().any():
                weight_num = pd.to_numeric(audit_df[weight_col], errors="coerce")
                weight = weight.fillna(weight_num)
            weight = weight.fillna(1.0).astype(float)
        else:
            weight = pd.Series([1.0]*len(audit_df))

        recommendation = audit_df[reco_col] if reco_col else pd.Series([""]*len(audit_df))

        audit = pd.DataFrame({"issue": issue, "affected": affected.astype(int), "weight": weight, "recommendation": recommendation})
        audit["impact"] = (audit["affected"] * audit["weight"]).round().astype(int)
        audit = audit.sort_values("impact", ascending=False)
    except Exception as e:
        st.warning(f"Kunde inte tolka Site Audit (visar default): {e}")
else:
    st.info("Ingen Site Audit-fil uppladdad – visar default-audit.")

# ========= KPIs =========
col1, col2, col3, col4 = st.columns(4)
for i, k in enumerate(def_kpis):
    delta = None
    if k["label"] == "Total Organic Traffic" and len(def_trend) >= 2:
        delta = int(def_trend.iloc[-1]["traffic"] - def_trend.iloc[-2]["traffic"])
    with [col1,col2,col3,col4][i]:
        st.metric(k["label"], k["value"], delta=None if delta is None else f"{delta:+}")
        st.caption(k["recommendation"])

st.divider()

# ========= Tabs =========
t1, t2, t3, t4, t5, t6 = st.tabs(["Traffic split", "Trender", "Toppsidor", "Opportunities", "Site Audit", "ROI & Prioritering"])

with t1:
    section("Traffic: Branded vs Non-Branded", "Branded = försvara varumärket. Non-branded = lönsam tillväxt.")
    fig = px.pie(branded, names="name", values="value", hole=0.3)
    st.plotly_chart(fig, use_container_width=True)

with t2:
    section("Traffic & Top-3 trend", "Följ utvecklingen månad för månad.")
    fig = px.line(def_trend, x="month", y=["traffic","top3"], markers=True)
    st.plotly_chart(fig, use_container_width=True)

with t3:
    section("Top Performing Pages", "Använd interna länkar från dessa sidor för att stötta kommersiella landningar.")
    fig = px.bar(pages, x="url", y="traffic")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(pages, use_container_width=True)

with t4:
    section("Keyword Opportunities", "Filtrera och hitta Quick Wins baserat på volym, position och KD.")
    kw_filter = st.text_input("Filtrera sökord")
    opps_view = def_opps.copy()
    if kw_filter:
        opps_view = opps_view[opps_view["keyword"].str.contains(kw_filter, case=False, na=False)]
    fig = px.bar(opps_view, x="keyword", y="volume", color="intent")
    st.plotly_chart(fig, use_container_width=True)
    qw = def_opps[(def_opps["position"]>10) & (def_opps["volume"]>=1000) & (def_opps["kd"]<=35)].copy()
    qw["impactScore"] = (qw["volume"] * (qw["position"]-3) / qw["position"]).round().astype(int)
    st.markdown("#### Quick Wins (Impact & Lönsamhet)")
    st.dataframe(qw[["keyword","volume","position","kd","intent","impactScore"]], use_container_width=True)

with t5:
    section("Technical Site Audit", "Rekommendationerna är kopplade till SEO-impact och lönsamhet.")
    fig = px.bar(audit.melt(id_vars=["issue"], value_vars=["affected","impact"], var_name="metric", value_name="value"),
                 x="issue", y="value", color="metric", barmode="group")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(audit[["issue","affected","weight","impact","recommendation"]], use_container_width=True)

with t6:
    section("ROI-simulator & Prioriteringsmatris", "Sätt antaganden för CTR/CR/LTV och se estimerad intäkt.")
    st.subheader("Antaganden")
    colA, colB, colC = st.columns(3)
    with colA:
        cr_lead = st.number_input("CR besök→lead", 0.0, 1.0, 0.03)
    with colB:
        cr_sale = st.number_input("CR lead→kund", 0.0, 1.0, 0.25)
    with colC:
        ltv = st.number_input("LTV / ordervärde (SEK)", 0.0, 1e9, 25000.0)

    ctr_defaults = {1:0.28, 2:0.15, 3:0.11, 4:0.08, 5:0.06, 6:0.05, 7:0.04, 8:0.03, 9:0.025, 10:0.02, 15:0.01, 20:0.008}
    def ctr_for_pos(p):
        keys = sorted(ctr_defaults.keys())
        if p in ctr_defaults: return ctr_defaults[p]
        k = min(keys, key=lambda x: abs(x-p))
        return ctr_defaults[k]

    def revenue_gain(volume, pos_now, pos_target):
        clicks_now = volume * ctr_for_pos(pos_now)
        clicks_tar = volume * ctr_for_pos(pos_target)
        delta = max(clicks_tar - clicks_now, 0)
        return delta * cr_lead * cr_sale * ltv

    st.subheader("What-if: förbättra ranking")
    target_pos = st.slider("Målposition", 1, 10, 3)
    sim = def_opps.copy()
    sim["Est_SEK_gain"] = sim.apply(lambda r: round(revenue_gain(r["volume"], r["position"], target_pos)), axis=1)
    sim = sim.sort_values("Est_SEK_gain", ascending=False)
    st.dataframe(sim[["keyword","volume","position","kd","intent","Est_SEK_gain"]], use_container_width=True)

    csv_bytes = sim.to_csv(index=False).encode("utf-8-sig")
    st.download_button("💾 Ladda ner ROI-simulator (CSV)", data=csv_bytes, file_name="roi_simulator.csv", mime="text/csv")

    st.markdown("---")
    st.subheader("Prioriteringsmatris (Impact vs Effort)")
    if "effort_state" not in st.session_state:
        st.session_state.effort_state = {row.issue: 3 for _, row in audit.iterrows()}
    for issue in audit["issue"].tolist():
        st.session_state.effort_state[issue] = st.slider(issue, 1, 5, st.session_state.effort_state.get(issue, 3))
    prio = audit.copy()
    prio["effort"] = prio["issue"].map(st.session_state.effort_state)
    prio["roi_score"] = (prio["impact"] / prio["effort"]).round(1)
    figp = px.scatter(prio, x="effort", y="impact", size="impact", color="roi_score",
                      hover_name="issue", size_max=40, color_continuous_scale="RdYlGn")
    figp.update_layout(xaxis_title="Effort (lägre är bättre)", yaxis_title="Impact (högre är bättre)")
    st.plotly_chart(figp, use_container_width=True)
    st.dataframe(prio[["issue","affected","weight","impact","effort","roi_score","recommendation"]], use_container_width=True)

st.success("✅ Klart! Ladda upp dina CSV-filer i sidopanelen, eller lägg 'sveasolar_data.csv' / 'site_audit.csv' i samma mapp som app.py.")
