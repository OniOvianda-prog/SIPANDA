import streamlit as st
from streamlit_gsheets import GSheetsConnection
from pathlib import Path
from datetime import date, datetime
import pandas as pd
import altair as alt
import io
import base64
import requests
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER

APP_DIR = Path(__file__).parent
UPLOAD_DIR = APP_DIR / "dokumentasi"
UPLOAD_DIR.mkdir(exist_ok=True)

st.set_page_config(
    page_title="SIPANDA — Rekap Sosialisasi",
    page_icon="logo_satpolpp.png.png" if (APP_DIR / "logo_satpolpp.png.png").exists() else "🛡️",
    layout="wide"
)

def get_img_base64(filename):
    path = APP_DIR / filename
    if path.exists():
        return base64.b64encode(path.read_bytes()).decode()
    return ""
from PIL import Image
import io

def proses_foto_galeri(file_gambar):
    img = Image.open(file_gambar)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    img.thumbnail((1000, 1000))
    q = 80
    while True:
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=q, optimize=True)
        b64_str = base64.b64encode(buf.getvalue()).decode("utf-8")
        hasil = f"data:image/jpeg;base64,{b64_str}"
        if len(hasil) <= 175000 or q <= 35:
            break
        q -= 10
    chunk = 44000
    return [
        hasil[0:chunk],
        hasil[chunk:chunk*2],
        hasil[chunk*2:chunk*3],
        hasil[chunk*3:chunk*4]
    ]

def get_galeri():
    cols = ["tanggal", "judul", "lokasi", "link_foto", "part2", "part3", "part4"]
    try:
        df = gs_conn.read(worksheet="Galeri", ttl=10)
        if df is None or df.empty:
            return pd.DataFrame(columns=cols)
        df = df.dropna(how="all")
        for c in cols:
            if c not in df.columns:
                df[c] = ""
        df = df[cols].fillna("")
        df["link_foto"] = (
            df["link_foto"].astype(str)
            + df["part2"].astype(str)
            + df["part3"].astype(str)
            + df["part4"].astype(str)
        )
        return df
    except Exception:
        return pd.DataFrame(columns=cols)

st.markdown("""
<style>
@import url('https://googleapis.com');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif; color:#263b2c;}
.stApp {background:linear-gradient(135deg,#f4f5ef 0%,#edf1e7 100%); color:#263b2c;}
.block-container {padding-top:1.35rem; padding-bottom:2rem; max-width:1500px;}
[data-testid="stSidebar"] {background:#263b2c;}
[data-testid="stSidebar"] * {color:#f5f6ef !important;}
.hero {background:linear-gradient(115deg,#263b2c,#526b43);padding:26px 30px;border-radius:20px;color:#ffffff !important;margin-bottom:20px;box-shadow:0 10px 28px #243b2b22;}
.hero h1 {font-size:32px;font-weight:800;margin:0 0 5px 0;color:#ffffff !important;}
.hero p {margin:0;color:#e5eadc !important;font-size:14px;}
.eyebrow {font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#d6dfc9 !important;font-weight:700;}
.metric {background:#fff;border:1px solid #e1e7d9;border-radius:16px;padding:17px 19px;box-shadow:0 5px 16px #243b2b0b;min-height:112px;}
.metric .label {font-size:12px;color:#697466 !important;font-weight:600;}
.metric .value {font-size:27px;font-weight:800;color:#2c4430 !important;margin-top:6px;}
.metric .hint {font-size:11px;color:#8b9586 !important;margin-top:2px;}
.section-title {font-size:19px;font-weight:800;color:#2c4430 !important;margin:8px 0 12px;}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] > div {color:#526b43 !important; font-weight:800 !important;}
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {color:#2c4430 !important; font-weight:600 !important;}
div.stButton > button, div[data-testid="stFormSubmitButton"] > button {background:#526b43 !important;color:#ffffff !important;border:0;border-radius:10px;font-weight:700;padding:.55rem 1rem;}
div.stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover {background:#344d36 !important;color:#ffffff !important;border:0;}
.stTabs [data-baseweb="tab"] {font-weight:700;color:#526b43 !important;}
div[data-testid="stForm"] {background:#ffffff !important;padding:18px;border-radius:16px;border:1px solid #d5decb;}
div[data-testid="stForm"] label, div[data-testid="stForm"] p, .stApp label, .stApp h2, .stApp h3 {color:#263b2c !important; font-weight:600;}
div[data-testid="stForm"] input, div[data-testid="stForm"] textarea, div[data-testid="stForm"] [data-baseweb="select"] > div {background-color:#f9faf7 !important; color:#1f2e23 !important; border-color:#cbd4c4 !important;}
[data-testid="stAlert"], [data-testid="stAlert"] * {color:#ffffff !important;}
small {color:#6f7a6b !important;}
div.stButton > button p, div[data-testid="stFormSubmitButton"] > button p {color:#ffffff !important;}
div[data-testid="stForm"] [data-testid="stFileUploader"] button, div[data-testid="stForm"] [data-testid="stFileUploader"] button * {color:#ffffff !important; border-color:#ffffff !important; -webkit-text-fill-color:#ffffff !important;}
div[data-testid="stForm"] [data-testid="stFileUploader"] button svg {fill:#ffffff !important; color:#ffffff !important;}
div[data-testid="stDownloadButton"] > button {background:#526b43 !important; color:#ffffff !important; border:0 !important;}
div[data-testid="stDownloadButton"] > button:hover {background:#344d36 !important; color:#ffffff !important;}
div[data-testid="stDownloadButton"] > button * {color:#ffffff !important; -webkit-text-fill-color:#ffffff !important;}
[data-testid="stVegaLiteChart"] {background:transparent !important; border:1px solid #d5d9ce !important; border-radius:12px !important; padding:12px !important;}
[data-testid="stVegaLiteChart"] canvas, [data-testid="stVegaLiteChart"] svg {background:transparent !important; filter:invert(0.88) hue-rotate(180deg) !important;}
[data-testid="stTable"] table, [data-testid="stTable"] th, [data-testid="stTable"] td {
    color: #1a241d !important;
    background-color: #ffffff !important;
}
[data-testid="stTable"] th {
    background-color: #e6efe8 !important;
    font-weight: 700 !important;
}
[data-testid="stAlert"], [data-testid="stAlert"] *, [data-testid="stAlertContainer"], [data-testid="stAlertContainer"] *, div[role="alert"], div[role="alert"] * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

/* Memaksa seluruh isi pop-up kalender (portal/popover/dialog) menjadi putih terang */
div[data-baseweb="popover"],
div[data-baseweb="popover"] *,
div[data-baseweb="calendar"],
div[data-baseweb="calendar"] *,
div[role="dialog"],
div[role="dialog"] * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

/* Mengatur warna latar belakang kotak kalender agar gelap & kontras */
div[data-baseweb="popover"] > div,
div[data-baseweb="calendar"],
div[role="dialog"] {
    background-color: #262730 !important;
}

/* Mencerahkan angka tanggal di luar bulan aktif agar sedikit redup namun tetap terbaca */
div[data-baseweb="calendar"] [aria-disabled="true"],
div[data-baseweb="calendar"] [aria-disabled="true"] *,
div[data-baseweb="popover"] [aria-disabled="true"],
div[data-baseweb="popover"] [aria-disabled="true"] * {
    color: #9e9e9e !important;
    -webkit-text-fill-color: #9e9e9e !important;
}

/* Memperjelas teks placeholder di kolom input agar tidak pudar */
div[data-testid="stForm"] input::placeholder,
div[data-testid="stForm"] textarea::placeholder {
    color: #6f7a6b !important;
    -webkit-text-fill-color: #6f7a6b !important;
    opacity: 1 !important;
}

</style>
""", unsafe_allow_html=True)

gs_conn = st.connection("gsheets", type=GSheetsConnection)

LAW_COLS = ["id", "jenis", "nomor", "tahun", "tentang"]
ACT_COLS = [
    "id", "tanggal", "nama", "lokasi", "jenis_kegiatan", "law_id", "regulasi",
    "peserta", "target_peserta", "target_kegiatan", "anggaran",
    "realisasi_keuangan", "catatan", "foto", "petugas"
]

def get_laws():
    try:
        df = gs_conn.read(worksheet="laws")
        if df is None or df.empty:
            return pd.DataFrame(columns=LAW_COLS)
        df = df.dropna(how="all")
        for c in LAW_COLS:
            if c not in df.columns:
                df[c] = ""
        df = df[LAW_COLS]
        df["id"] = pd.to_numeric(df["id"], errors="coerce").fillna(0).astype(int)
        df["tahun"] = df["tahun"].fillna("").astype(str).str.replace(".0", "", regex=False)
        df["nomor"] = df["nomor"].fillna("").astype(str).str.replace(".0", "", regex=False)
        df["_tahun_num"] = pd.to_numeric(df["tahun"], errors="coerce").fillna(0).astype(int)
        df["_nomor_num"] = pd.to_numeric(df["nomor"], errors="coerce").fillna(0).astype(int)
        df = df.sort_values(by=["_tahun_num", "_nomor_num"], ascending=[True, True]).drop(columns=["_tahun_num", "_nomor_num"])
        return df.reset_index(drop=True)
    except Exception:
        return pd.DataFrame(columns=LAW_COLS)

def get_activities(laws_df=None):
    try:
        df = gs_conn.read(worksheet="activities")
        if df is None or df.empty:
            return pd.DataFrame(columns=ACT_COLS)
        df = df.dropna(how="all")
        for c in ACT_COLS:
            if c not in df.columns:
                df[c] = ""
        df = df[ACT_COLS]
        df["petugas"] = df["petugas"].fillna("-").astype(str).replace(["", "nan", "None"], "-")
        df["id"] = pd.to_numeric(df["id"], errors="coerce").fillna(0).astype(int)
        for num_col in ["peserta", "target_peserta", "target_kegiatan"]:
            df[num_col] = pd.to_numeric(df[num_col], errors="coerce").fillna(0).astype(int)
        for flt_col in ["anggaran", "realisasi_keuangan"]:
            df[flt_col] = pd.to_numeric(df[flt_col], errors="coerce").fillna(0.0)
        if laws_df is not None and not laws_df.empty:
            law_map = {
                int(r["id"]): f"{r['jenis']} No. {r['nomor']} Tahun {r['tahun']} — {r['tentang']}"
                for _, r in laws_df.iterrows()
            }
            def map_reg(row):
                lid = pd.to_numeric(row["law_id"], errors="coerce")
                if pd.notna(lid) and int(lid) in law_map:
                    return law_map[int(lid)]
                return row["regulasi"] if str(row["regulasi"]).strip() else "Belum ditautkan"
            df["regulasi"] = df.apply(map_reg, axis=1)
        else:
            df["regulasi"] = df["regulasi"].fillna("Belum ditautkan").replace("", "Belum ditautkan")
        return df.sort_values(by=["tanggal", "id"], ascending=[False, False]).reset_index(drop=True)
    except Exception:
        return pd.DataFrame(columns=ACT_COLS)

def save_laws(df):
    if df is None or df.empty:
        return
    out = df[LAW_COLS].copy()
    gs_conn.update(worksheet="laws", data=out)
    if "data_laws" in st.session_state:
        del st.session_state["data_laws"]
    if "data_acts" in st.session_state:
        del st.session_state["data_acts"]

def save_activities(df):
    out = df[ACT_COLS].copy() if not df.empty else pd.DataFrame(columns=ACT_COLS)
    gs_conn.update(worksheet="activities", data=out)
    if "data_acts" in st.session_state:
        del st.session_state["data_acts"]
USER_COLS = ["username", "password", "role"]

def get_users():
    try:
        df = gs_conn.read(worksheet="Users")
        if df is None or df.empty:
            return pd.DataFrame(columns=USER_COLS)
        df = df.dropna(how="all")
        for c in USER_COLS:
            if c not in df.columns:
                df[c] = ""
        df = df[USER_COLS]
        df["username"] = df["username"].astype(str).str.strip()
        df["password"] = df["password"].astype(str).str.strip()
        df["role"] = df["role"].astype(str).str.strip()
        return df.reset_index(drop=True)
    except Exception:
        return pd.DataFrame(columns=USER_COLS)

def save_users(df):
    out = df[USER_COLS].copy() if not df.empty else pd.DataFrame(columns=USER_COLS)
    gs_conn.update(worksheet="Users", data=out)

def rupiah(v):
    try:
        return "Rp " + f"{float(v):,.0f}".replace(",", ".")
    except Exception:
        return "Rp 0"

def period_filter(df, period, year):
    if df.empty:
        return df
    d = pd.to_datetime(df["tanggal"], errors="coerce")
    df = df.copy()
    df["_date"] = d
    df = df[df["_date"].dt.year == int(year)]
    if period == "Bulanan":
        month = st.session_state.get("filter_month", date.today().month)
        df = df[df["_date"].dt.month == int(month)]
    elif period == "Triwulan":
        q = st.session_state.get("filter_quarter", 1)
        df = df[((df["_date"].dt.month - 1) // 3 + 1) == int(q)]
    elif period == "Semester":
        s = st.session_state.get("filter_semester", 1)
        df = df[df["_date"].dt.month.isin(range(1, 7) if int(s) == 1 else range(7, 13))]
    return df.drop(columns=["_date"])

def make_excel(df, laws_df):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Rekap Kegiatan")
        laws_df.to_excel(writer, index=False, sheet_name="Daftar Regulasi")
        summary = pd.DataFrame([{
            "Jumlah kegiatan": len(df),
            "Jumlah peserta": int(df["peserta"].fillna(0).sum()) if not df.empty else 0,
            "Target peserta": int(df["target_peserta"].fillna(0).sum()) if not df.empty else 0,
            "Anggaran": float(df["anggaran"].fillna(0).sum()) if not df.empty else 0,
            "Realisasi keuangan": float(df["realisasi_keuangan"].fillna(0).sum()) if not df.empty else 0
        }])
        summary.to_excel(writer, index=False, sheet_name="Ringkasan")
    output.seek(0)
    return output.getvalue()

def make_pdf(df, year, period_name):
    buff = io.BytesIO()
    doc = SimpleDocTemplate(buff, pagesize=landscape(A4), rightMargin=28, leftMargin=28, topMargin=28, bottomMargin=28)
    styles = getSampleStyleSheet()
    title = ParagraphStyle("title", parent=styles["Title"], textColor=colors.HexColor("#2c4430"), alignment=TA_CENTER)
    story = [
        Paragraph("REKAP SOSIALISASI PERDA DAN PERKADA", title),
        Paragraph(f"Periode: {period_name} | Tahun: {year}", styles["Normal"]),
        Spacer(1, 12)
    ]
    headers = ["Tanggal", "Nama Kegiatan", "Lokasi", "Regulasi", "Peserta", "Target Peserta", "Anggaran", "Realisasi"]
    data = [headers]
    for _, r in df.iterrows():
        data.append([
            str(r.get("tanggal", "")), str(r.get("nama", ""))[:35], str(r.get("lokasi", ""))[:22],
            str(r.get("regulasi", ""))[:45], str(int(r.get("peserta") or 0)),
            str(int(r.get("target_peserta") or 0)), rupiah(r.get("anggaran", 0)), rupiah(r.get("realisasi_keuangan", 0))
        ])
    if len(data) == 1:
        data.append(["—", "Belum ada data", "", "", "", "", "", ""])
    t = Table(data, repeatRows=1, colWidths=[58, 130, 85, 190, 48, 60, 85, 85])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#526b43")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("GRID", (0, 0), (-1, -1), .35, colors.HexColor("#cbd4c4")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f4ec")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6)
    ]))
    story.append(t)
    doc.build(story)
    buff.seek(0)
    return buff.getvalue()


b64_bulungan = get_img_base64("logo_bulungan.png.png")
b64_satpol = get_img_base64("logo_satpolpp.png.png")

logo_html = ""
if b64_bulungan:
    logo_html += f'<img src="data:image/png;base64,{b64_bulungan}" style="height:68px; width:auto; object-fit:contain;">'
if b64_satpol:
    logo_html += f'<img src="data:image/png;base64,{b64_satpol}" style="height:68px; width:auto; object-fit:contain;">'

st.markdown(f"""
<div class="hero" style="display:flex; align-items:center; gap:20px; flex-wrap:wrap;">
 <div style="display:flex; align-items:center; gap:14px;">
  {logo_html}
 </div>
 <div>
  <div class="eyebrow">Pemerintah Kabupaten Bulungan • Satuan Polisi Pamong Praja</div>
  <h1>SIPANDA</h1>
  <p>Sistem Informasi Pelaporan dan Administrasi Sosialisasi Perda &amp; Perkada</p>
 </div>
</div>
""", unsafe_allow_html=True)

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "is_admin" not in st.session_state:
    st.session_state.is_admin = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "role" not in st.session_state:
    st.session_state.role = ""

with st.sidebar:
    sidebar_logos = ""
    if b64_bulungan:
        sidebar_logos += f'<img src="data:image/png;base64,{b64_bulungan}" style="height:64px; width:auto; object-fit:contain;">'
    if b64_satpol:
        sidebar_logos += f'<img src="data:image/png;base64,{b64_satpol}" style="height:64px; width:auto; object-fit:contain;">'
    if sidebar_logos:
        st.markdown(f'<div style="display:flex; align-items:center; gap:14px; margin-bottom:10px;">{sidebar_logos}</div>', unsafe_allow_html=True)
    st.markdown("## SIPANDA")
    st.caption("Satuan Polisi Pamong Praja Kabupaten Bulungan")

    if st.session_state.logged_in:
        menu_list = ["Dashboard", "Input Kegiatan", "Data Kegiatan", "Daftar Perda & Perkada", "Laporan & Ekspor", "Petunjuk"]
        if st.session_state.role == "admin":
            menu_list.append("Kelola Akun")
            menu_list.append("Kelola Galeri")
    else:
        menu_list = ["Dashboard", "Data Kegiatan", "Daftar Perda & Perkada", "Laporan & Ekspor", "Petunjuk"]

    page = st.radio("NAVIGASI", menu_list)
    st.divider()

    if st.session_state.logged_in:
        st.success(f"Aktif: **{st.session_state.username}** ({st.session_state.role})")
        if st.button("Keluar (Logout)", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.is_admin = False
            st.session_state.username = ""
            st.session_state.role = ""
            st.rerun()
    else:
        with st.expander("Login Admin / Petugas"):
            in_user = st.text_input("Username")
            in_pass = st.text_input("Kata Sandi", type="password")
            if st.button("Masuk", use_container_width=True):
                df_u = get_users()
                match = df_u[(df_u["username"] == in_user.strip()) & (df_u["password"] == in_pass.strip())]
                if not match.empty:
                    st.session_state.logged_in = True
                    st.session_state.is_admin = True
                    st.session_state.username = match.iloc[0]["username"]
                    st.session_state.role = match.iloc[0]["role"]
                    st.rerun()
                else:
                    st.error("Username atau Kata Sandi salah!")

    st.divider()
    st.caption("Terhubung ke Google Sheets")
    st.caption("Created By Oni Ovianda,S.H")

if "data_laws" not in st.session_state:
    st.session_state.data_laws = get_laws()
if "data_acts" not in st.session_state:
    st.session_state.data_acts = get_activities(st.session_state.data_laws)

laws = st.session_state.data_laws
acts = st.session_state.data_acts

if page == "Dashboard":
    st.markdown('<div class="section-title">Ringkasan kinerja</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 1, 1])
    with c1:
        year = st.selectbox("Tahun", list(range(date.today().year, date.today().year - 6, -1)), index=0)
    with c2:
        period = st.selectbox("Periode laporan", ["Tahunan", "Bulanan", "Triwulan", "Semester"])
    with c3:
        if period == "Bulanan":
            st.selectbox("Bulan", list(range(1, 13)), index=date.today().month - 1, key="filter_month")
        elif period == "Triwulan":
            st.selectbox("Triwulan", [1, 2, 3, 4], key="filter_quarter")
        elif period == "Semester":
            st.selectbox("Semester", [1, 2], key="filter_semester")
    filtered = period_filter(acts, period, year)
    total = len(filtered)
    peserta = int(filtered["peserta"].fillna(0).sum()) if total else 0
    target = int(filtered["target_peserta"].fillna(0).sum()) if total else 0
    anggaran = float(filtered["anggaran"].fillna(0).max()) if total else 0
    real = float(filtered["realisasi_keuangan"].fillna(0).sum()) if total else 0
    cols = st.columns(4)
    metrics = [
        ("Jumlah kegiatan", f"{total}", "kegiatan tercatat"),
        ("Jumlah peserta", f"{peserta:,}".replace(",", "."), f"Target {target:,}".replace(",", ".")),
        ("Anggaran", rupiah(anggaran), "total anggaran"),
        ("Realisasi keuangan", rupiah(real), f"{(real/anggaran*100 if anggaran else 0):.1f}% dari anggaran")
    ]
    for col, (lab, val, hint) in zip(cols, metrics):
        with col:
            st.markdown(f'<div class="metric"><div class="label">{lab}</div><div class="value">{val}</div><div class="hint">{hint}</div></div>', unsafe_allow_html=True)
    st.markdown("### Capaian kegiatan")
    target_keg = int(filtered["target_kegiatan"].fillna(0).sum()) if total else 0
    a, b = st.columns(2)
    with a:
        st.metric("Target kegiatan", target_keg)
        st.metric("Capaian peserta", f"{peserta:,}".replace(",", "."), f"{(peserta/target*100 if target else 0):.1f}% dari target")
    with b:
        st.metric("Realisasi kegiatan", total, f"{(total/target_keg*100 if target_keg else 0):.1f}% dari target")
        st.metric("Sisa anggaran", rupiah(max(anggaran - real, 0)))
    st.markdown("### Grafik Ringkasan")
    g1, g2 = st.columns(2)
    with g1:
        st.caption("Pagu vs Realisasi Anggaran (Rp)")
        df_anggaran = pd.DataFrame({
            "Kategori": ["Total Anggaran", "Realisasi"],
            "Jumlah": [anggaran, real]
        })
        chart_anggaran = alt.Chart(df_anggaran).mark_bar(color="#526b43", size=70).encode(
            x=alt.X("Kategori:N", sort=None, title=None, axis=alt.Axis(labelAngle=0, labelLimit=200)),
            y=alt.Y("Jumlah:Q", title=None)
        ).configure_axis(
            labelAngle=0
        ).properties(height=280)
        st.altair_chart(chart_anggaran, use_container_width=True)
    with g2:
        st.caption("Target vs Capaian Peserta")
        df_peserta = pd.DataFrame({
            "Kategori": ["Target Peserta", "Peserta Hadir"],
            "Jumlah": [target, peserta]
        })
        chart_peserta = alt.Chart(df_peserta).mark_bar(color="#526b43", size=70).encode(
            x=alt.X("Kategori:N", sort=None, title=None, axis=alt.Axis(labelAngle=0, labelLimit=200)),
            y=alt.Y("Jumlah:Q", title=None)
        ).configure_axis(
            labelAngle=0
        ).properties(height=280)
        st.altair_chart(chart_peserta, use_container_width=True)
    st.markdown("### Kegiatan terbaru")
    if acts.empty:
        st.info("Belum ada kegiatan. Mulai dengan menambahkan data melalui menu Input Kegiatan.")
    else:
        st.dataframe(acts[["tanggal", "nama", "lokasi", "regulasi", "peserta", "anggaran", "realisasi_keuangan"]].head(8), use_container_width=True, hide_index=True)
    st.markdown("### Galeri Dokumentasi Pilihan")
    df_galeri = get_galeri()
    if df_galeri.empty:
        st.info("Belum ada foto dokumentasi pilihan di galeri.")
    else:
        galeri_tampil = df_galeri.iloc[::-1].head(6)
        g_cols = st.columns(3)
        for idx, (_, row) in enumerate(galeri_tampil.iterrows()):
            with g_cols[idx % 3]:
                if str(row["link_foto"]).strip():
                    st.image(str(row["link_foto"]).strip(), use_container_width=True)
                    st.caption(f"**{row['judul']}** — {row['lokasi']} ({row['tanggal']})")
elif page == "Input Kegiatan" and st.session_state.is_admin:
    st.markdown('<div class="section-title">Tambah kegiatan sosialisasi</div>', unsafe_allow_html=True)
    if laws.empty:
        st.warning("Tambahkan data Perda/Perkada terlebih dahulu pada menu Daftar Perda & Perkada. Kegiatan tetap dapat disimpan tanpa tautan regulasi.")
    law_opts = {"— Tidak ditautkan —": None}
    for _, r in laws.iterrows():
        law_opts[f"{r['jenis']} No. {r['nomor']} Tahun {r['tahun']} — {r['tentang']}"] = int(r["id"])
    with st.form("activity_form", clear_on_submit=True):
        a, b = st.columns(2)
        with a:
            nama = st.text_input("Nama kegiatan *", placeholder="Contoh: Sosialisasi Perda tentang Ketertiban Umum")
            tanggal = st.date_input("Tanggal kegiatan", value=date.today(), format="DD/MM/YYYY")
            lokasi = st.text_input("Lokasi kegiatan")
            jenis = st.selectbox("Bentuk kegiatan", ["Sosialisasi langsung", "Penyuluhan", "Rapat koordinasi", "Kampanye / publikasi", "Lainnya"])
            law_label = st.selectbox("Perda / Perkada terkait", list(law_opts.keys()))
        with b:
            peserta = st.number_input("Jumlah peserta hadir", min_value=0, step=1)
            target_peserta = st.number_input("Target peserta", min_value=0, step=1)
            target_kegiatan = st.number_input("Target jumlah kegiatan dalam periode", min_value=0, step=1)
            anggaran = st.number_input("Anggaran (Rp)", min_value=0.0, step=100000.0, format="%.0f")
            realisasi = st.number_input("Realisasi keuangan (Rp)", min_value=0.0, step=100000.0, format="%.0f")
        catatan = st.text_area("Catatan / uraian kegiatan")
        foto = st.file_uploader("Dokumentasi foto (JPG / PNG)", type=["jpg", "jpeg", "png"])
        submitted = st.form_submit_button("Simpan kegiatan", use_container_width=True)
        if submitted:
            if not nama.strip():
                st.error("Nama kegiatan wajib diisi.")
            else:
                foto_path = ""
                if foto:
                    safe_name = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{Path(foto.name).name}"
                    dest = UPLOAD_DIR / safe_name
                    dest.write_bytes(foto.getbuffer())
                    foto_path = str(Path("dokumentasi") / safe_name)
                next_id = int(acts["id"].max()) + 1 if not acts.empty else 1
                selected_law_id = law_opts[law_label]
                regulasi_str = law_label if selected_law_id is not None else "Belum ditautkan"
                new_row = pd.DataFrame([{
                    "id": next_id,
                    "tanggal": tanggal.isoformat(),
                    "nama": nama.strip(),
                    "lokasi": lokasi,
                    "jenis_kegiatan": jenis,
                    "law_id": selected_law_id if selected_law_id is not None else "",
                    "regulasi": regulasi_str,
                    "peserta": int(peserta),
                    "target_peserta": int(target_peserta),
                    "target_kegiatan": int(target_kegiatan),
                    "anggaran": float(anggaran),
                    "realisasi_keuangan": float(realisasi),
                    "catatan": catatan,
                    "foto": foto_path,
                    "petugas": st.session_state.username
                }])
                updated_acts = pd.concat([acts, new_row], ignore_index=True)
                save_activities(updated_acts)
                st.session_state.data_acts = get_activities(laws)
                st.success("Kegiatan berhasil disimpan secara permanen ke Google Sheets.")
                st.rerun()

elif page == "Data Kegiatan":
    st.markdown('<div class="section-title">Basis data kegiatan</div>', unsafe_allow_html=True)
    if acts.empty:
        st.info("Belum ada data kegiatan.")
    else:
        q = st.text_input("Cari nama kegiatan, lokasi, atau regulasi")
        view = acts.copy()
        if q:
            view = view[view.astype(str).apply(lambda col: col.str.contains(q, case=False, na=False)).any(axis=1)]
        st.table(view[["id", "tanggal", "nama", "lokasi", "jenis_kegiatan", "regulasi", "peserta", "target_peserta", "anggaran", "realisasi_keuangan", "catatan", "petugas"]])
        if st.session_state.is_admin:
            st.markdown("### Detail / hapus data")
            ids = view["id"].astype(int).tolist()
            if ids:
                chosen = st.selectbox("Pilih ID kegiatan", ids)
                rec = view[view.id == chosen].iloc[0]
                st.write(f"**{rec['nama']}** • {rec['tanggal']}")
                if rec.get("foto") and (APP_DIR / str(rec["foto"])).exists():
                    st.image(str(APP_DIR / str(rec["foto"])), width=360)
                if st.button("Hapus kegiatan terpilih", type="secondary"):
                    remaining_acts = acts[acts["id"] != int(chosen)].copy()
                    save_activities(remaining_acts)
                    st.success("Data kegiatan dihapus dari Google Sheets.")
                    st.rerun()

elif page == "Daftar Perda & Perkada":
    st.markdown('<div class="section-title">Master data regulasi</div>', unsafe_allow_html=True)
    if st.session_state.is_admin:
        with st.form("law_form", clear_on_submit=True):
            a, b = st.columns(2)
            with a:
                jenis = st.selectbox("Jenis regulasi", ["Perda", "Perkada (Perbup)", "Perkada lainnya"])
                nomor = st.text_input("Nomor")
                tahun = st.text_input("Tahun", value=str(date.today().year))
            with b:
                tentang = st.text_input("Tentang / judul regulasi")
                save = st.form_submit_button("Tambah regulasi", use_container_width=True)
            if save:
                if not tentang.strip():
                    st.error("Judul regulasi wajib diisi.")
                else:
                    next_law_id = int(laws["id"].max()) + 1 if not laws.empty else 1
                    new_law = pd.DataFrame([{
                        "id": next_law_id,
                        "jenis": jenis,
                        "nomor": nomor.strip(),
                        "tahun": tahun.strip(),
                        "tentang": tentang.strip()
                    }])
                    updated_laws = pd.concat([laws, new_law], ignore_index=True)
                    save_laws(updated_laws)
                    st.cache_data.clear()
                    st.session_state.data_laws = get_laws()
                    laws = st.session_state.data_laws
                    st.success("Regulasi ditambahkan ke Google Sheets.")
                    st.rerun()

    st.markdown("### Regulasi terdaftar")
    if laws.empty:
        st.info("Belum ada regulasi.")
    else:
        laws_tampil = laws.copy().reset_index(drop=True)
        laws_tampil["No"] = range(1, len(laws_tampil) + 1)
        st.dataframe(laws_tampil[["No", "jenis", "nomor", "tahun", "tentang"]], hide_index=True)
        if st.session_state.is_admin:
            pilihan_no = st.selectbox("Pilih nomor urut regulasi untuk dihapus", laws_tampil["No"].tolist(), key="hapus_regulasi_select")
            if st.button("Hapus regulasi terpilih"):
                delid = int(laws_tampil.loc[laws_tampil["No"] == pilihan_no, "id"].iloc[0])
                remaining_laws = laws[laws["id"] != delid].copy()
                save_laws(remaining_laws)
                st.session_state.data_laws = get_laws()
                laws = st.session_state.data_laws
                if not acts.empty:
                    acts_copy = acts.copy()
                    acts_copy["law_id"] = acts_copy["law_id"].astype(object)
                    acts_copy["regulasi"] = acts_copy["regulasi"].astype(object)
                    acts_copy.loc[acts_copy["law_id"].astype(str) == str(delid), "law_id"] = ""
                    acts_copy.loc[acts_copy["law_id"] == "", "regulasi"] = "Belum ditautkan"
                    save_activities(acts_copy)
                    st.session_state.data_acts = get_activities(laws)
                    st.success("Regulasi dihapus. Data kegiatan tetap tersimpan.")
                    st.cache_data.clear()
                    st.session_state.data_laws = get_laws()
                    st.rerun()

elif page == "Laporan & Ekspor":
    st.markdown('<div class="section-title">Laporan dan ekspor data</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        year = st.selectbox("Tahun laporan", list(range(date.today().year, date.today().year - 6, -1)), key="rep_year")
    with c2:
        period = st.selectbox("Jenis periode", ["Tahunan", "Bulanan", "Triwulan", "Semester"], key="rep_period")
    with c3:
        if period == "Bulanan":
            st.selectbox("Bulan", list(range(1, 13)), index=date.today().month - 1, key="filter_month")
        elif period == "Triwulan":
            st.selectbox("Triwulan", [1, 2, 3, 4], key="filter_quarter")
        elif period == "Semester":
            st.selectbox("Semester", [1, 2], key="filter_semester")
    rep_df = period_filter(acts, period, year)
    st.dataframe(rep_df[["tanggal", "nama", "lokasi", "regulasi", "peserta", "target_peserta", "anggaran", "realisasi_keuangan"]], use_container_width=True, hide_index=True)
    col_dl1, col_dl2 = st.columns(2)
    with col_dl1:
        st.download_button(
            "Unduh Rekap Excel (.xlsx)",
            data=make_excel(rep_df, laws),
            file_name=f"Rekap_SIPANDA_{period}_{year}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
    with col_dl2:
        st.download_button(
            "Unduh Laporan PDF (.pdf)",
            data=make_pdf(rep_df, year, period),
            file_name=f"Laporan_SIPANDA_{period}_{year}.pdf",
            mime="application/pdf",
            use_container_width=True
        )

elif page == "Petunjuk":
    st.markdown('<div class="section-title">Petunjuk penggunaan SIPANDA</div>', unsafe_allow_html=True)
    st.markdown("""
    1. **Mode Pengunjung (Publik)**: Masyarakat dan pimpinan dapat langsung melihat ringkasan capaian, mencari data kegiatan, melihat daftar regulasi, serta mengunduh laporan Excel/PDF tanpa perlu login.
    2. **Mode Admin**: Klik **Login Admin** di bilah kiri dan masukkan kata sandi untuk mengakses menu **Input Kegiatan**, menambah **Daftar Perda & Perkada**, serta menghapus data yang keliru.
    3. **Penyimpanan Permanen**: Seluruh data yang diinput otomatis tersimpan ke **Google Sheets** Satuan Polisi Pamong Praja Kabupaten Bulungan.
    """)

elif page == "Kelola Akun":
    if st.session_state.logged_in and st.session_state.role == "admin":
        st.markdown('<div class="section-title">Kelola Akun Rekan Kerja</div>', unsafe_allow_html=True)
        st.write("Tambahkan akun baru untuk rekan kerja agar dapat masuk dan menginput kegiatan.")

        with st.form("form_tambah_user", clear_on_submit=True):
            new_user = st.text_input("Username Baru")
            new_pass = st.text_input("Kata Sandi Baru", type="password")
            submit_user = st.form_submit_button("Simpan Akun User")

            if submit_user:
                if new_user.strip() and new_pass.strip():
                    df_u = get_users()
                    if new_user.strip() in df_u["username"].values:
                        st.warning("Username sudah digunakan. Silakan pilih nama lain.")
                    else:
                        new_row = pd.DataFrame([{
                            "username": new_user.strip(),
                            "password": new_pass.strip(),
                            "role": "user"
                        }])
                        df_u = pd.concat([df_u, new_row], ignore_index=True)
                        save_users(df_u)
                        st.success(f"Akun **{new_user.strip()}** berhasil dibuat sebagai User!")
                        st.rerun()
                else:
                    st.error("Username dan Kata Sandi wajib diisi.")

        st.markdown('<div class="section-title">Daftar Akun Terdaftar</div>', unsafe_allow_html=True)
        df_daftar = get_users()
        if not df_daftar.empty:
            st.dataframe(df_daftar[["username", "role"]], use_container_width=True, hide_index=True)

            st.divider()
            col_ubah, col_hapus = st.columns(2)

            with col_ubah:
                st.markdown('<div class="section-title">Ubah Kata Sandi</div>', unsafe_allow_html=True)
                with st.form("form_ubah_sandi", clear_on_submit=True):
                    pilih_user_ubah = st.selectbox("Pilih Akun", df_daftar["username"].tolist(), key="ubah_u")
                    sandi_baru = st.text_input("Kata Sandi Baru", type="password", key="ubah_p")
                    btn_ubah = st.form_submit_button("Perbarui Kata Sandi")

                    if btn_ubah:
                        if sandi_baru.strip():
                            df_u = get_users()
                            df_u.loc[df_u["username"] == pilih_user_ubah, "password"] = sandi_baru.strip()
                            save_users(df_u)
                            st.success(f"Kata sandi untuk **{pilih_user_ubah}** berhasil diperbarui!")
                        else:
                            st.error("Kata sandi baru tidak boleh kosong.")

            with col_hapus:
                st.markdown('<div class="section-title">Hapus Akun User</div>', unsafe_allow_html=True)
                akun_user_saja = df_daftar[df_daftar["role"] != "admin"]["username"].tolist()
                if akun_user_saja:
                    with st.form("form_hapus_akun"):
                        pilih_user_hapus = st.selectbox("Pilih Akun User", akun_user_saja, key="hapus_u")
                        btn_hapus = st.form_submit_button("Hapus Akun")

                        if btn_hapus:
                            df_u = get_users()
                            df_u = df_u[df_u["username"] != pilih_user_hapus].reset_index(drop=True)
                            save_users(df_u)
                            st.success(f"Akun **{pilih_user_hapus}** berhasil dihapus!")
                            st.rerun()
                else:
                    st.markdown(
                        '<div style="background:#263b2c; color:#ffffff; padding:14px 16px; border-radius:10px; font-weight:600; font-size:14px;">Belum ada akun user biasa yang dapat dihapus.</div>',
                        unsafe_allow_html=True
                    )

elif page == "Kelola Galeri" and st.session_state.role == "admin":
    st.markdown('<div class="section-title">Kelola Galeri Foto Dashboard</div>', unsafe_allow_html=True)
    with st.form("form_upload_galeri", clear_on_submit=True):
        tgl_g = st.date_input("Tanggal Kegiatan", value=date.today(), format="DD/MM/YYYY")
        judul_g = st.text_input("Judul Foto / Kegiatan *")
        lokasi_g = st.text_input("Lokasi Kegiatan")
        file_g = st.file_uploader("Pilih Foto Pilihan (JPG/PNG)", type=["jpg", "jpeg", "png"])
        simpan_g = st.form_submit_button("Unggah ke Galeri Dashboard")

        if simpan_g:
            if file_g is not None and judul_g.strip():
                with st.spinner("Memproses foto kualitas HD..."):
                    bagian_foto = proses_foto_galeri(file_g)
                df_raw = gs_conn.read(worksheet="Galeri", ttl=10)
                cols = ["tanggal", "judul", "lokasi", "link_foto", "part2", "part3", "part4"]
                if df_raw is None or df_raw.empty:
                    df_raw = pd.DataFrame(columns=cols)
                else:
                    df_raw = df_raw.dropna(how="all")
                    for c in cols:
                        if c not in df_raw.columns:
                            df_raw[c] = ""
                    df_raw = df_raw[cols].fillna("")

                baris_baru = pd.DataFrame([{
                    "tanggal": tgl_g.strftime("%d/%m/%Y"),
                    "judul": judul_g.strip(),
                    "lokasi": lokasi_g.strip(),
                    "link_foto": bagian_foto[0],
                    "part2": bagian_foto[1],
                    "part3": bagian_foto[2],
                    "part4": bagian_foto[3]
                }])
                df_update = pd.concat([df_raw, baris_baru], ignore_index=True)
                gs_conn.update(worksheet="Galeri", data=df_update)
                st.cache_data.clear()
                st.success("Foto kualitas HD berhasil ditambahkan ke Galeri Dashboard!")
                st.rerun()

            else:
                st.warning("Judul foto dan file gambar wajib diisi.")

    st.markdown("### Kelola & Hapus Foto Galeri")
    df_galeri_admin = get_galeri()
    if df_galeri_admin.empty:
        st.info("Belum ada foto di galeri.")
    else:
        for idx, row in df_galeri_admin.iterrows():
            c1, c2, c3 = st.columns([1.2, 3.8, 1])
            with c1:
                if str(row["link_foto"]).strip():
                    st.image(str(row["link_foto"]).strip(), use_container_width=True)
            with c2:
                st.markdown(f"**{row['judul']}**")
                st.caption(f"Lokasi: {row['lokasi']} | Tanggal: {row['tanggal']}")
            with c3:
                if st.button("Hapus", key=f"hapus_galeri_{idx}"):
                    df_raw = gs_conn.read(worksheet="Galeri", ttl=10).dropna(how="all")
                    df_sisa = df_raw.drop(index=idx).reset_index(drop=True)
                    cols = ["tanggal", "judul", "lokasi", "link_foto", "part2", "part3", "part4"]
                    for c in cols:
                        if c not in df_sisa.columns:
                            df_sisa[c] = ""
                    gs_conn.update(worksheet="Galeri", data=df_sisa[cols].fillna(""))
                    st.cache_data.clear()
                    st.success("Foto berhasil dihapus!")
                    st.rerun()
            st.divider()
