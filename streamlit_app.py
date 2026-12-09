import streamlit as st
import sqlite3
from pathlib import Path
from datetime import date, datetime
import pandas as pd
import io, zipfile
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "rekap_sosialisasi.db"
UPLOAD_DIR = APP_DIR / "dokumentasi"
UPLOAD_DIR.mkdir(exist_ok=True)

st.set_page_config(page_title="SIPANDA — Rekap Sosialisasi", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background:linear-gradient(135deg,#f4f5ef 0%,#edf1e7 100%);}
.block-container {padding-top:1.35rem; padding-bottom:2rem; max-width:1500px;}
[data-testid="stSidebar"] {background:#263b2c;}
[data-testid="stSidebar"] * {color:#f5f6ef !important;}
.hero {background:linear-gradient(115deg,#263b2c,#526b43);padding:26px 30px;border-radius:20px;color:#fff;margin-bottom:20px;box-shadow:0 10px 28px #243b2b22;}
.hero h1 {font-size:30px;font-weight:800;margin:0 0 5px 0;color:#fff;}
.hero p {margin:0;color:#e5eadc;font-size:14px;}
.eyebrow {font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#d6dfc9;font-weight:700;}
.metric {background:#fff;border:1px solid #e1e7d9;border-radius:16px;padding:17px 19px;box-shadow:0 5px 16px #243b2b0b;min-height:112px;}
.metric .label {font-size:12px;color:#697466;font-weight:600;}
.metric .value {font-size:27px;font-weight:800;color:#2c4430;margin-top:6px;}
.metric .hint {font-size:11px;color:#8b9586;margin-top:2px;}
.section-title {font-size:19px;font-weight:800;color:#2c4430;margin:8px 0 12px;}
div.stButton > button {background:#526b43;color:white;border:0;border-radius:10px;font-weight:700;padding:.55rem 1rem;}
div.stButton > button:hover {background:#344d36;color:white;border:0;}
.stTabs [data-baseweb="tab"] {font-weight:700;color:#526b43;}
div[data-testid="stForm"] {background:#fff;padding:18px;border-radius:16px;border:1px solid #e1e7d9;}
small {color:#6f7a6b;}
</style>
""", unsafe_allow_html=True)

def conn():
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS laws(
            id INTEGER PRIMARY KEY AUTOINCREMENT, jenis TEXT NOT NULL, nomor TEXT, tahun TEXT, tentang TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS activities(
            id INTEGER PRIMARY KEY AUTOINCREMENT, tanggal TEXT NOT NULL, nama TEXT NOT NULL,
            lokasi TEXT, jenis_kegiatan TEXT, law_id INTEGER, peserta INTEGER DEFAULT 0,
            target_peserta INTEGER DEFAULT 0, target_kegiatan INTEGER DEFAULT 0,
            anggaran REAL DEFAULT 0, realisasi_keuangan REAL DEFAULT 0,
            catatan TEXT, foto TEXT, FOREIGN KEY(law_id) REFERENCES laws(id))""")
init_db()

def get_laws():
    with conn() as c:
        return pd.read_sql_query("SELECT * FROM laws ORDER BY tahun DESC, nomor", c)

def get_activities():
    with conn() as c:
        return pd.read_sql_query("""SELECT a.*, l.jenis AS jenis_regulasi,
            CASE WHEN l.id IS NULL THEN 'Belum ditautkan' ELSE l.jenis||' No. '||COALESCE(l.nomor,'')||' Tahun '||COALESCE(l.tahun,'')||' — '||l.tentang END AS regulasi
            FROM activities a LEFT JOIN laws l ON a.law_id=l.id ORDER BY a.tanggal DESC, a.id DESC""", c)

def rupiah(v):
    try: return "Rp " + f"{float(v):,.0f}".replace(",", ".")
    except: return "Rp 0"

def period_filter(df, period, year):
    if df.empty: return df
    d = pd.to_datetime(df["tanggal"], errors="coerce")
    df = df.copy()
    df["_date"] = d
    df = df[df["_date"].dt.year == int(year)]
    if period == "Bulanan":
        month = st.session_state.get("filter_month", date.today().month)
        df = df[df["_date"].dt.month == int(month)]
    elif period == "Triwulan":
        q = st.session_state.get("filter_quarter", 1)
        df = df[((df["_date"].dt.month-1)//3+1) == int(q)]
    elif period == "Semester":
        s = st.session_state.get("filter_semester", 1)
        df = df[df["_date"].dt.month.isin(range(1,7) if int(s)==1 else range(7,13))]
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
    doc = SimpleDocTemplate(buff, pagesize=landscape(A4), rightMargin=28,leftMargin=28,topMargin=28,bottomMargin=28)
    styles = getSampleStyleSheet()
    title = ParagraphStyle("title", parent=styles["Title"], textColor=colors.HexColor("#2c4430"), alignment=TA_CENTER)
    story = [Paragraph("REKAP SOSIALISASI PERDA DAN PERKADA", title),
             Paragraph(f"Periode: {period_name} | Tahun: {year}", styles["Normal"]), Spacer(1,12)]
    headers = ["Tanggal","Nama Kegiatan","Lokasi","Regulasi","Peserta","Target Peserta","Anggaran","Realisasi"]
    data = [headers]
    for _,r in df.iterrows():
        data.append([str(r.get("tanggal","")),str(r.get("nama",""))[:35],str(r.get("lokasi",""))[:22],
                     str(r.get("regulasi",""))[:45],str(int(r.get("peserta") or 0)),
                     str(int(r.get("target_peserta") or 0)),rupiah(r.get("anggaran",0)),rupiah(r.get("realisasi_keuangan",0))])
    if len(data)==1: data.append(["—","Belum ada data","","","","","",""])
    t=Table(data, repeatRows=1, colWidths=[58,130,85,190,48,60,85,85])
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#526b43")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("FONTSIZE",(0,0),(-1,-1),7),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#cbd4c4")),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f1f4ec")]),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6)
    ]))
    story.append(t)
    doc.build(story)
    buff.seek(0)
    return buff.getvalue()

st.markdown("""
<div class="hero">
 <div class="eyebrow">Satuan Polisi Pamong Praja</div>
 <h1>SIPANDA</h1>
 <p>Sistem Informasi Pelaporan dan Administrasi Sosialisasi Perda &amp; Perkada</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 🛡️ SIPANDA")
    st.caption("Pusat kendali kegiatan sosialisasi")
    page = st.radio("NAVIGASI", ["Dashboard", "Input Kegiatan", "Data Kegiatan", "Daftar Perda & Perkada", "Laporan & Ekspor", "Petunjuk"])
    st.divider()
    st.caption("Versi awal • Penyimpanan lokal di komputer")
    st.caption("Tema hijau khaki Satpol PP")

laws = get_laws()
acts = get_activities()

if page == "Dashboard":
    st.markdown('<div class="section-title">Ringkasan kinerja</div>', unsafe_allow_html=True)
    c1,c2,c3 = st.columns([1,1,1])
    with c1: year = st.selectbox("Tahun", list(range(date.today().year, date.today().year-6,-1)), index=0)
    with c2: period = st.selectbox("Periode laporan", ["Tahunan","Bulanan","Triwulan","Semester"])
    with c3:
        if period=="Bulanan": st.selectbox("Bulan", list(range(1,13)), index=date.today().month-1, key="filter_month")
        elif period=="Triwulan": st.selectbox("Triwulan", [1,2,3,4], key="filter_quarter")
        elif period=="Semester": st.selectbox("Semester", [1,2], key="filter_semester")
    filtered = period_filter(acts, period, year)
    total = len(filtered); peserta = int(filtered["peserta"].fillna(0).sum()) if total else 0
    target = int(filtered["target_peserta"].fillna(0).sum()) if total else 0
    anggaran = float(filtered["anggaran"].fillna(0).sum()) if total else 0
    real = float(filtered["realisasi_keuangan"].fillna(0).sum()) if total else 0
    cols=st.columns(4)
    metrics=[("Jumlah kegiatan",f"{total}","kegiatan tercatat"),("Jumlah peserta",f"{peserta:,}".replace(",","."),f"Target {target:,}".replace(",",".")),("Anggaran",rupiah(anggaran),"total anggaran"),("Realisasi keuangan",rupiah(real),f"{(real/anggaran*100 if anggaran else 0):.1f}% dari anggaran")]
    for col,(lab,val,hint) in zip(cols,metrics):
        with col: st.markdown(f'<div class="metric"><div class="label">{lab}</div><div class="value">{val}</div><div class="hint">{hint}</div></div>',unsafe_allow_html=True)
    st.markdown("### Capaian kegiatan")
    target_keg = int(filtered["target_kegiatan"].fillna(0).sum()) if total else 0
    a,b=st.columns(2)
    with a:
        st.metric("Target kegiatan", target_keg)
        st.metric("Capaian peserta", f"{peserta:,}".replace(",","."), f"{(peserta/target*100 if target else 0):.1f}% dari target")
    with b:
        st.metric("Realisasi kegiatan", total, f"{(total/target_keg*100 if target_keg else 0):.1f}% dari target")
        st.metric("Sisa anggaran", rupiah(max(anggaran-real,0)))
    st.markdown("### Kegiatan terbaru")
    if acts.empty: st.info("Belum ada kegiatan. Mulai dengan menambahkan data melalui menu Input Kegiatan.")
    else: st.dataframe(acts[["tanggal","nama","lokasi","regulasi","peserta","anggaran","realisasi_keuangan"]].head(8), use_container_width=True, hide_index=True)

elif page == "Input Kegiatan":
    st.markdown('<div class="section-title">Tambah kegiatan sosialisasi</div>', unsafe_allow_html=True)
    if laws.empty: st.warning("Tambahkan data Perda/Perkada terlebih dahulu pada menu Daftar Perda & Perkada. Kegiatan tetap dapat disimpan tanpa tautan regulasi.")
    law_opts = {"— Tidak ditautkan —": None}
    for _,r in laws.iterrows(): law_opts[f"{r['jenis']} No. {r['nomor']} Tahun {r['tahun']} — {r['tentang']}"] = int(r["id"])
    with st.form("activity_form", clear_on_submit=True):
        a,b=st.columns(2)
        with a:
            nama=st.text_input("Nama kegiatan *", placeholder="Contoh: Sosialisasi Perda tentang Ketertiban Umum")
            tanggal=st.date_input("Tanggal kegiatan", value=date.today(), format="DD/MM/YYYY")
            lokasi=st.text_input("Lokasi kegiatan")
            jenis=st.selectbox("Bentuk kegiatan",["Sosialisasi langsung","Penyuluhan","Rapat koordinasi","Kampanye / publikasi","Lainnya"])
            law_label=st.selectbox("Perda / Perkada terkait",list(law_opts.keys()))
        with b:
            peserta=st.number_input("Jumlah peserta hadir",min_value=0,step=1)
            target_peserta=st.number_input("Target peserta",min_value=0,step=1)
            target_kegiatan=st.number_input("Target jumlah kegiatan dalam periode",min_value=0,step=1)
            anggaran=st.number_input("Anggaran (Rp)",min_value=0.0,step=100000.0,format="%.0f")
            realisasi=st.number_input("Realisasi keuangan (Rp)",min_value=0.0,step=100000.0,format="%.0f")
        catatan=st.text_area("Catatan / uraian kegiatan")
        foto=st.file_uploader("Dokumentasi foto (JPG / PNG)",type=["jpg","jpeg","png"])
        submitted=st.form_submit_button("Simpan kegiatan",use_container_width=True)
        if submitted:
            if not nama.strip(): st.error("Nama kegiatan wajib diisi.")
            else:
                foto_path=""
                if foto:
                    safe_name=f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{Path(foto.name).name}"
                    dest=UPLOAD_DIR/safe_name
                    dest.write_bytes(foto.getbuffer())
                    foto_path=str(Path("dokumentasi")/safe_name)
                with conn() as c:
                    c.execute("""INSERT INTO activities(tanggal,nama,lokasi,jenis_kegiatan,law_id,peserta,target_peserta,target_kegiatan,anggaran,realisasi_keuangan,catatan,foto)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",(tanggal.isoformat(),nama.strip(),lokasi,jenis,law_opts[law_label],int(peserta),int(target_peserta),int(target_kegiatan),float(anggaran),float(realisasi),catatan,foto_path))
                st.success("Kegiatan berhasil disimpan.")
                st.rerun()

elif page == "Data Kegiatan":
    st.markdown('<div class="section-title">Basis data kegiatan</div>', unsafe_allow_html=True)
    if acts.empty: st.info("Belum ada data kegiatan.")
    else:
        q=st.text_input("Cari nama kegiatan, lokasi, atau regulasi")
        view=acts.copy()
        if q: view=view[view.astype(str).apply(lambda col: col.str.contains(q,case=False,na=False)).any(axis=1)]
        st.dataframe(view[["id","tanggal","nama","lokasi","jenis_kegiatan","regulasi","peserta","target_peserta","anggaran","realisasi_keuangan","catatan"]],use_container_width=True,hide_index=True)
        st.markdown("### Detail / hapus data")
        ids=view["id"].astype(int).tolist()
        if ids:
            chosen=st.selectbox("Pilih ID kegiatan",ids)
            rec=view[view.id==chosen].iloc[0]
            st.write(f"**{rec['nama']}** • {rec['tanggal']}")
            if rec.get("foto") and (APP_DIR/str(rec["foto"])).exists(): st.image(str(APP_DIR/str(rec["foto"])),width=360)
            if st.button("Hapus kegiatan terpilih",type="secondary"):
                with conn() as c: c.execute("DELETE FROM activities WHERE id=?",(int(chosen),))
                st.success("Data kegiatan dihapus."); st.rerun()

elif page == "Daftar Perda & Perkada":
    st.markdown('<div class="section-title">Master data regulasi</div>', unsafe_allow_html=True)
    with st.form("law_form",clear_on_submit=True):
        a,b=st.columns(2)
        with a:
            jenis=st.selectbox("Jenis regulasi",["Perda","Perkada (Perbup)","Perkada lainnya"])
            nomor=st.text_input("Nomor")
            tahun=st.text_input("Tahun",value=str(date.today().year))
        with b: tentang=st.text_input("Tentang / judul regulasi")
        save=st.form_submit_button("Tambah regulasi",use_container_width=True)
        if save:
            if not tentang.strip(): st.error("Judul regulasi wajib diisi.")
            else:
                with conn() as c: c.execute("INSERT INTO laws(jenis,nomor,tahun,tentang) VALUES(?,?,?,?)",(jenis,nomor,tahun,tentang))
                st.success("Regulasi ditambahkan."); st.rerun()
    st.markdown("### Regulasi terdaftar")
    if laws.empty: st.info("Belum ada regulasi.")
    else:
        st.dataframe(laws[["id","jenis","nomor","tahun","tentang"]],use_container_width=True,hide_index=True)
        delid=st.selectbox("Pilih ID regulasi untuk dihapus",laws.id.astype(int).tolist())
        if st.button("Hapus regulasi terpilih"):
            with conn() as c: c.execute("UPDATE activities SET law_id=NULL WHERE law_id=?",(int(delid),)); c.execute("DELETE FROM laws WHERE id=?",(int(delid),))
            st.success("Regulasi dihapus. Data kegiatan tetap tersimpan."); st.rerun()

elif page == "Laporan & Ekspor":
    st.markdown('<div class="section-title">Laporan dan ekspor data</div>', unsafe_allow_html=True)
    year=st.selectbox("Tahun laporan",list(range(date.today().year,date.today().year-6,-1)))
    period=st.selectbox("Jenis periode",["Tahunan","Bulanan","Triwulan","Semester"],key="report_period")
    if period=="Bulanan": st.selectbox("Bulan",list(range(1,13)),index=date.today().month-1,key="report_month")
    if period=="Triwulan": st.selectbox("Triwulan",[1,2,3,4],key="report_quarter")
    if period=="Semester": st.selectbox("Semester",[1,2],key="report_semester")
    # use dedicated values without dashboard widget state
    f=acts.copy()
    if not f.empty:
        dt=pd.to_datetime(f.tanggal)
        f=f[dt.dt.year==year]
        if period=="Bulanan": f=f[pd.to_datetime(f.tanggal).dt.month==st.session_state["report_month"]]
        elif period=="Triwulan": f=f[((pd.to_datetime(f.tanggal).dt.month-1)//3+1)==st.session_state["report_quarter"]]
        elif period=="Semester": f=f[pd.to_datetime(f.tanggal).dt.month.isin(range(1,7) if st.session_state["report_semester"]==1 else range(7,13))]
    pname=period
    if period=="Bulanan": pname=f"Bulan {st.session_state['report_month']}"
    elif period=="Triwulan": pname=f"Triwulan {st.session_state['report_quarter']}"
    elif period=="Semester": pname=f"Semester {st.session_state['report_semester']}"
    st.write(f"Data terpilih: **{len(f)} kegiatan**")
    st.dataframe(f[["tanggal","nama","lokasi","regulasi","peserta","target_peserta","anggaran","realisasi_keuangan"]] if not f.empty else pd.DataFrame(),use_container_width=True,hide_index=True)
    c1,c2=st.columns(2)
    with c1: st.download_button("⬇️ Unduh Excel",data=make_excel(f,laws),file_name=f"Rekap_Sosialisasi_{year}.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True)
    with c2: st.download_button("⬇️ Unduh PDF",data=make_pdf(f,year,pname),file_name=f"Rekap_Sosialisasi_{year}.pdf",mime="application/pdf",use_container_width=True)
    st.caption("Ekspor Excel memuat rekap kegiatan, daftar regulasi, dan ringkasan. PDF memuat tabel kegiatan sesuai periode.")

elif page == "Petunjuk":
    st.markdown('<div class="section-title">Petunjuk penggunaan SIPANDA</div>', unsafe_allow_html=True)
    st.markdown("""
**Alur penggunaan**
1. Buka **Daftar Perda & Perkada**, lalu masukkan regulasi yang akan disosialisasikan.
2. Buka **Input Kegiatan** untuk mencatat tanggal, lokasi, regulasi, jumlah peserta, target, anggaran, realisasi, catatan, dan foto.
3. Pantau ringkasan pada **Dashboard** berdasarkan bulanan, triwulan, semester, atau tahunan.
4. Gunakan **Laporan & Ekspor** untuk mengunduh laporan PDF atau Excel.

**Penyimpanan dan keamanan data**
- Data tersimpan secara lokal pada file `rekap_sosialisasi.db` di folder aplikasi.
- Foto disimpan di folder `dokumentasi`.
- Jangan menghapus file database atau folder dokumentasi jika ingin mempertahankan data.
- Buat salinan cadangan folder aplikasi secara berkala.

**Catatan versi awal**
- Aplikasi ini dirancang untuk satu pengguna pada satu komputer.
- Koneksi internet tidak diperlukan untuk mengolah data setelah dependensi terpasang; tampilan font dapat memakai font cadangan jika internet tidak tersedia.
- Simpan data anggaran dan realisasi dalam rupiah.
""")
