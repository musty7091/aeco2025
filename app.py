import streamlit as st
import pandas as pd
import plotly.express as px

# ------------------------------------------------------------
# SAYFA AYARLARI
# ------------------------------------------------------------
st.set_page_config(page_title="Satış Analiz Portalı v14 - Multi Metrik (Final)", layout="wide")

# ------------------------------------------------------------
# CSS
# ------------------------------------------------------------
st.markdown("""
<style>
.kpi-container { display:flex; justify-content:space-between; gap:15px; margin-bottom:25px; }
.kpi-card {
    flex:1; background:#fff; border-radius:12px; padding:25px;
    box-shadow:0 4px 15px rgba(0,0,0,.08);
    text-align:center; border-bottom:6px solid #ccc; transition:transform .3s;
}
.kpi-card:hover { transform: translateY(-5px); }
.kpi-card h3 { margin:0; color:#666; font-size:15px; font-weight:600; text-transform:uppercase; }
.kpi-card p { margin:12px 0 0; color:#222; font-size:26px; font-weight:800; }

.ciro-box { border-color:#27ae60; }
.hacim-box { border-color:#2980b9; }
.miktar-box { border-color:#f39c12; }
.nokta-box { border-color:#e74c3c; }

.stTable, .stDataFrame { border-radius:10px; overflow:hidden; }

div.row-widget.stRadio > div { flex-direction: row; gap: 20px; }
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------
# FORMAT / HELPERS
# ------------------------------------------------------------
METRICS = ["TOPLAM LT", "MİKTAR", "TUTAR"]

METRIC_MAP = {
    "Ciro (TL)": "TUTAR",
    "Hacim (LT)": "TOPLAM LT",
    "Miktar (Adet)": "MİKTAR",
}
COLOR_MAP = {
    "TUTAR": "Greens",
    "TOPLAM LT": "Blues",
    "MİKTAR": "Oranges",
}
LINE_COLOR_MAP = {
    "TUTAR": "#27ae60",
    "TOPLAM LT": "#2980b9",
    "MİKTAR": "#f39c12",
}

def tr_num(val, decimals=2, suffix=""):
    """TR sayı formatı: 1.234,56"""
    try:
        s = f"{float(val):,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"{s}{(' ' + suffix) if suffix else ''}"
    except Exception:
        return f"0{(' ' + suffix) if suffix else ''}"

def tr_int(val, suffix=""):
    """TR tam sayı formatı: 1.234"""
    try:
        s = f"{float(val):,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"{s}{(' ' + suffix) if suffix else ''}"
    except Exception:
        return f"0{(' ' + suffix) if suffix else ''}"

def tr_tl(val):
    """TR para formatı: 1.234,56tl"""
    return tr_num(val, 2, "") + "tl"

def prepare_table(df_to_show):
    df_to_show = df_to_show.copy()
    df_to_show.index = range(1, len(df_to_show) + 1)
    return df_to_show

def ensure_metrics(df_in: pd.DataFrame) -> pd.DataFrame:
    """Eksik metrik kolonları 0 ile tamamlar."""
    df = df_in.copy()
    for c in METRICS:
        if c not in df.columns:
            df[c] = 0.0
    return df

def agg_3(df: pd.DataFrame, by_cols: list[str]) -> pd.DataFrame:
    """
    by_cols'a göre TOPLAM LT + MİKTAR + TUTAR özetler.
    Eksik metrik kolonları varsa 0 ile tamamlar.
    """
    df = ensure_metrics(df)
    out = df.groupby(by_cols, as_index=False).agg({
        "TOPLAM LT": "sum",
        "MİKTAR": "sum",
        "TUTAR": "sum",
    })
    return out

def format_metrics_for_table(df_in: pd.DataFrame) -> pd.DataFrame:
    """Tablo için 3 metriği TR formatlar."""
    df = df_in.copy()
    if "TOPLAM LT" in df.columns:
        df["TOPLAM LT"] = df["TOPLAM LT"].apply(lambda x: tr_num(x, 2))
    if "MİKTAR" in df.columns:
        df["MİKTAR"] = df["MİKTAR"].apply(lambda x: tr_int(x))
    if "TUTAR" in df.columns:
        df["TUTAR"] = df["TUTAR"].apply(tr_tl)
    return df

# ------------------------------------------------------------
# RESET (VERSİYONLU KEY)
# ------------------------------------------------------------
st.session_state.setdefault("page", "Genel Bakış")
st.session_state.setdefault("flt_v", 0)

def reset_all_filters():
    st.session_state["flt_v"] += 1

def go_to_page(page_name: str):
    st.session_state["page"] = page_name
    reset_all_filters()

# ------------------------------------------------------------
# DATA LOAD
# ------------------------------------------------------------
@st.cache_data
def load_data(file):
    if file.name.endswith(".csv"):
        df = pd.read_csv(file)
    else:
        df = pd.read_excel(file)

    df.columns = [c.strip() for c in df.columns]

    # Sayısal dönüşümler
    for col in ["TUTAR", "TOPLAM LT", "MİKTAR", "FİYAT"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    if "TARİH" in df.columns:
        df["TARİH"] = pd.to_numeric(df["TARİH"], errors="coerce").fillna(0).astype(int)
        df = df[df["TARİH"] > 0]

    return df

# ------------------------------------------------------------
# SIDEBAR
# ------------------------------------------------------------
st.sidebar.title("📁 Veri Kaynağı")
uploaded_file = st.sidebar.file_uploader("Excel veya CSV Dosyası Yükleyin", type=["xlsx", "xls", "csv"])

if uploaded_file is None:
    st.info("Lütfen bir dosya yükleyin.")
    st.stop()

df = load_data(uploaded_file)

st.sidebar.divider()
st.sidebar.subheader("📌 Menü Paneli")

menu_items = [
    "Genel Bakış", "İlk 10 Müşteri", "Lt Bazlı Satışlar",
    "Ciro Bazlı Satışlar", "Çok Satanlar", "Az Satanlar",
    "Pareto Analizi", "Müşteri Detaylı", "Temsilci Detaylı"
]

for item in menu_items:
    st.sidebar.button(item, use_container_width=True, on_click=go_to_page, args=(item,), key=f"btn_menu_{item}")

# ------------------------------------------------------------
# FILTER BAR (VERSİYONLU KEY)
# ------------------------------------------------------------
st.title(f"🔍 {st.session_state.page}")

f1, f2, f3, f4 = st.columns([2, 2, 2, 1])

v = st.session_state["flt_v"]
ay_key  = f"sb_ay_{v}"
st_key  = f"sb_st_{v}"
kat_key = f"sb_kat_{v}"

with f1:
    ay_ops = ["Tümü"] + ([str(a) for a in sorted(df["TARİH"].unique())] if "TARİH" in df.columns else [])
    st.selectbox("📅 Ay Filtresi", options=ay_ops, key=ay_key)

with f2:
    st_ops = ["Tümü"] + (sorted(df["ST"].dropna().unique().tolist()) if "ST" in df.columns else [])
    st.selectbox("👤 Temsilci Filtresi", options=st_ops, key=st_key)

with f3:
    kat_ops = ["Tümü"] + (sorted(df["KATEGORİ"].dropna().unique().tolist()) if "KATEGORİ" in df.columns else [])
    st.selectbox("📦 Kategori Filtresi", options=kat_ops, key=kat_key)

with f4:
    st.write("")
    st.write("")
    st.button("🔄 Sıfırla", use_container_width=True, on_click=reset_all_filters, key="btn_reset_filters")

sec_ay  = st.session_state.get(ay_key, "Tümü")
sec_st  = st.session_state.get(st_key, "Tümü")
sec_kat = st.session_state.get(kat_key, "Tümü")

# Apply filters
f_df = df.copy()

if "TARİH" in f_df.columns and sec_ay != "Tümü":
    f_df = f_df[f_df["TARİH"] == int(sec_ay)]
if "ST" in f_df.columns and sec_st != "Tümü":
    f_df = f_df[f_df["ST"] == sec_st]
if "KATEGORİ" in f_df.columns and sec_kat != "Tümü":
    f_df = f_df[f_df["KATEGORİ"] == sec_kat]

st.divider()

# ------------------------------------------------------------
# PAGES
# ------------------------------------------------------------
if st.session_state.page == "Genel Bakış":
    f_df = ensure_metrics(f_df)

    c_ciro = tr_tl(f_df["TUTAR"].sum())
    c_hacim = tr_num(f_df["TOPLAM LT"].sum(), 2, "LT")
    c_miktar = tr_int(f_df["MİKTAR"].sum(), "Adet")
    c_nokta = f"{f_df['NOKTA ADI'].nunique()} Nokta" if "NOKTA ADI" in f_df.columns else "0 Nokta"

    st.markdown(f"""
        <div class="kpi-container">
            <div class="kpi-card ciro-box"><h3>Toplam Ciro</h3><p>{c_ciro}</p></div>
            <div class="kpi-card hacim-box"><h3>Toplam Hacim</h3><p>{c_hacim}</p></div>
            <div class="kpi-card miktar-box"><h3>Toplam Miktar</h3><p>{c_miktar}</p></div>
            <div class="kpi-card nokta-box"><h3>Aktif Nokta Sayısı</h3><p>{c_nokta}</p></div>
        </div>
    """, unsafe_allow_html=True)

    st.divider()
    st.subheader("🏆 Dashboard Ekleri")

    colA, colB = st.columns(2)

    # -------------------------
    # (1) TOP 10 MÜŞTERİ (3 metrik)
    # -------------------------
    with colA:
        st.markdown("### 🥇 Top 10 Müşteri")

        if "NOKTA ADI" in f_df.columns:
            top10_cust = (
                agg_3(f_df, ["NOKTA ADI"])
                .sort_values("TUTAR", ascending=False)
                .head(10)
            )

            show = format_metrics_for_table(top10_cust[["NOKTA ADI", "TOPLAM LT", "MİKTAR", "TUTAR"]])
            st.dataframe(prepare_table(show), use_container_width=True)
        else:
            st.info("Top 10 için 'NOKTA ADI' kolonu gerekli.")

    # -------------------------
    # (2) TEMSİLCİ SIRALAMASI (3 metrik)
    # -------------------------
    with colB:
        st.markdown("### 👤 Temsilci Sıralaması ")

        # Sıralama kriteri seçici
        rep_rank_metric = st.radio(
            "Sıralama Kriteri:",
            ["Ciro (TL)", "Hacim (LT)", "Miktar (Adet)"],
            horizontal=True,
            key="rb_dash_rep_rank"
        )
        rep_sort_col = METRIC_MAP[rep_rank_metric]

        if "ST" in f_df.columns:
            rep_rank = (
                agg_3(f_df, ["ST"])
                .sort_values(rep_sort_col, ascending=False)
                .head(15)   # istersen 10 yaparız
            )

            show = format_metrics_for_table(rep_rank[["ST", "TOPLAM LT", "MİKTAR", "TUTAR"]])
            st.dataframe(prepare_table(show), use_container_width=True)
        else:
            st.info("Temsilci sıralaması için 'ST' kolonu gerekli.")


    st.subheader("📈 Aylık Satış Trendi")
    selected_metric_label = st.radio(
        "Grafik Verisi Seçin:",
        options=["Ciro (TL)", "Hacim (LT)", "Miktar (Adet)"],
        horizontal=True,
        key="rb_genel_trend"
    )
    y_col = METRIC_MAP[selected_metric_label]

    if "TARİH" in f_df.columns and not f_df.empty:
        trend = f_df.groupby("TARİH", as_index=False)[y_col].sum()
        fig = px.line(trend, x="TARİH", y=y_col, markers=True, color_discrete_sequence=[LINE_COLOR_MAP[y_col]])
        fig.update_traces(hovertemplate=f"Ay: %{{x}}<br>{selected_metric_label}: %{{y:,.2f}}")
        fig.update_yaxes(tickformat=",.2f")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Trend grafiği için yeterli veri yok.")

elif st.session_state.page == "İlk 10 Müşteri":
    st.subheader("🏆 İlk 10 Müşteri Analizi")

    sort_metric = st.radio(
        "Sıralama Kriteri:",
        ["Ciro (TL)", "Hacim (LT)", "Miktar (Adet)"],
        horizontal=True,
        key="rb_top10"
    )
    sort_col = METRIC_MAP[sort_metric]

    if "NOKTA ADI" in f_df.columns:
        data = agg_3(f_df, ["NOKTA ADI"]).sort_values(by=sort_col, ascending=False).head(10)

        fig = px.bar(data, x=sort_col, y="NOKTA ADI", orientation="h",
                     color=sort_col, color_continuous_scale=COLOR_MAP[sort_col])
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        fig.update_traces(hovertemplate=f"Müşteri: %{{y}}<br>{sort_metric}: %{{x:,.2f}}")
        st.plotly_chart(fig, use_container_width=True)

        show = format_metrics_for_table(data[["NOKTA ADI", "TOPLAM LT", "MİKTAR", "TUTAR"]])
        st.dataframe(prepare_table(show), use_container_width=True)
    else:
        st.info("Bu sayfa için 'NOKTA ADI' gerekli.")

elif st.session_state.page == "Ciro Bazlı Satışlar":
    st.subheader("🏢 Firma Bazlı Satış Analizi")

    comp_metric = st.radio(
        "Analiz Metriği:",
        ["Ciro (TL)", "Hacim (LT)", "Miktar (Adet)"],
        horizontal=True,
        key="rb_comp"
    )
    comp_col = METRIC_MAP[comp_metric]

    if "FİRMA" in f_df.columns:
        data = agg_3(f_df, ["FİRMA"]).sort_values(by=comp_col, ascending=False)

        fig = px.bar(data, x="FİRMA", y=comp_col, color=comp_col, color_continuous_scale=COLOR_MAP[comp_col])
        fig.update_traces(hovertemplate=f"Firma: %{{x}}<br>{comp_metric}: %{{y:,.2f}}")
        st.plotly_chart(fig, use_container_width=True)

        show = format_metrics_for_table(data[["FİRMA", "TOPLAM LT", "MİKTAR", "TUTAR"]])
        st.dataframe(prepare_table(show), use_container_width=True)
    else:
        st.info("Bu sayfa için 'FİRMA' gerekli.")

elif st.session_state.page == "Lt Bazlı Satışlar":
    st.subheader("📦 Kategori Bazlı Dağılım")

    cat_metric = st.radio(
        "Pasta Grafik Metriği:",
        ["Hacim (LT)", "Ciro (TL)", "Miktar (Adet)"],
        horizontal=True,
        key="rb_cat"
    )
    cat_col = METRIC_MAP[cat_metric]

    if "KATEGORİ" in f_df.columns:
        data = agg_3(f_df, ["KATEGORİ"]).sort_values(by=cat_col, ascending=False)

        fig = px.pie(data, names="KATEGORİ", values=cat_col, hole=0.4)
        fig.update_traces(textinfo="percent+label", hovertemplate=f"Kategori: %{{label}}<br>{cat_metric}: %{{value:,.2f}}")
        st.plotly_chart(fig, use_container_width=True)

        show = format_metrics_for_table(data[["KATEGORİ", "TOPLAM LT", "MİKTAR", "TUTAR"]])
        st.dataframe(prepare_table(show), use_container_width=True)
    else:
        st.info("Bu sayfa için 'KATEGORİ' gerekli.")

elif st.session_state.page == "Pareto Analizi":
    st.subheader("⚖️ Pareto Analizi (80/20 Kuralı)")

    pareto_metric = st.radio(
        "Pareto Hesaplanacak Değer:",
        ["Ciro (TL)", "Hacim (LT)", "Miktar (Adet)"],
        horizontal=True,
        key="rb_pareto"
    )
    pareto_col = METRIC_MAP[pareto_metric]

    if "NOKTA ADI" in f_df.columns:
        # ✅ 3 metrik birlikte (tablo bunu gösterecek)
        data = agg_3(f_df, ["NOKTA ADI"]).sort_values(by=pareto_col, ascending=False)
        total = data[pareto_col].sum()

        if total > 0:
            data["Kümülatif %"] = (data[pareto_col].cumsum() / total * 100)
            vip = data[data["Kümülatif %"] <= 81].copy()

            st.info(f"Toplam {pareto_metric} değerinin %80'ini sağlayan {len(vip)} VIP müşteri")

            show = vip[["NOKTA ADI", "TOPLAM LT", "MİKTAR", "TUTAR"]].copy()
            show = format_metrics_for_table(show)
            st.dataframe(prepare_table(show), use_container_width=True)
        else:
            st.info("Veri 0 olduğu için pareto hesaplanamadı.")
    else:
        st.info("Bu sayfa için 'NOKTA ADI' gerekli.")

elif st.session_state.page == "Çok Satanlar":
    st.subheader("🔥 Çok Satan Ürünler (Top 20)")

    top_metric = st.radio(
        "Sıralama:",
        ["Miktar (Adet)", "Ciro (TL)", "Hacim (LT)"],
        horizontal=True,
        key="rb_best"
    )
    top_col = METRIC_MAP[top_metric]

    if "STOK ADI" in f_df.columns:
        data = agg_3(f_df, ["STOK ADI"]).sort_values(by=top_col, ascending=False).head(20)

        show = format_metrics_for_table(data[["STOK ADI", "TOPLAM LT", "MİKTAR", "TUTAR"]])
        st.dataframe(prepare_table(show), use_container_width=True)
    else:
        st.info("Bu sayfa için 'STOK ADI' gerekli.")

elif st.session_state.page == "Az Satanlar":
    st.subheader("❄️ Az Satan Ürünler (Bottom 20)")

    low_metric = st.radio(
        "Sıralama:",
        ["Miktar (Adet)", "Ciro (TL)", "Hacim (LT)"],
        horizontal=True,
        key="rb_worst"
    )
    low_col = METRIC_MAP[low_metric]

    if "STOK ADI" in f_df.columns:
        # düşük metrikte 0 olanları elemek istersen:
        temp_df = ensure_metrics(f_df)
        if low_col in temp_df.columns:
            temp_df = temp_df[temp_df[low_col] > 0]

        data = agg_3(temp_df, ["STOK ADI"]).sort_values(by=low_col, ascending=True).head(20)

        show = format_metrics_for_table(data[["STOK ADI", "TOPLAM LT", "MİKTAR", "TUTAR"]])
        st.dataframe(prepare_table(show), use_container_width=True)
    else:
        st.info("Bu sayfa için 'STOK ADI' gerekli.")

elif st.session_state.page == "Müşteri Detaylı":
    if "NOKTA ADI" not in df.columns:
        st.warning("Veride 'NOKTA ADI' kolonu bulunamadı.")
    else:
        nokta_list = sorted(df["NOKTA ADI"].dropna().unique())
        secilen_nokta = st.selectbox("Müşteri Seçin", nokta_list, key="sb_nokta_detay")

        # full_n_df = müşteri tüm geçmiş (filtrelerden bağımsız)
        full_n_df = df[df["NOKTA ADI"] == secilen_nokta].copy()

        # n_df = üst filtrelere göre süzülmüş müşteri verisi
        n_df = f_df[f_df["NOKTA ADI"] == secilen_nokta].copy()

        full_n_df = ensure_metrics(full_n_df)
        n_df = ensure_metrics(n_df)

        if full_n_df.empty:
            st.info("Seçilen müşteri için veri bulunamadı.")
        else:
            # -----------------------------
            # KPI'lar
            # -----------------------------
            # Filtreli metrikler
            filt_ciro = tr_tl(n_df["TUTAR"].sum())
            filt_lt = tr_num(n_df["TOPLAM LT"].sum(), 2, "LT")
            filt_miktar = tr_int(n_df["MİKTAR"].sum(), "Adet")

            # Toplam / müşteri geçmişi metrikleri (full_n_df)
            stok_sayisi = full_n_df["STOK ADI"].nunique() if "STOK ADI" in full_n_df.columns else 0
            fatura_sayisi = full_n_df["FATURA NO"].nunique() if "FATURA NO" in full_n_df.columns else 0
            son_fatura_ay = int(full_n_df["TARİH"].max()) if "TARİH" in full_n_df.columns and not full_n_df["TARİH"].empty else 0

            # Ürün evreni = tüm tabloda olan tüm ürünler
            all_products = set(df["STOK ADI"].dropna().unique()) if "STOK ADI" in df.columns else set()
            bought_products = set(full_n_df["STOK ADI"].dropna().unique()) if "STOK ADI" in full_n_df.columns else set()
            not_bought_products = sorted(list(all_products - bought_products))

            # Bu müşteri için (tüm geçmişte) alınan ürünler adedi
            bought_count = len(bought_products)
            not_bought_count = len(not_bought_products)

            # KPI satırı 1
            m1, m2, m3 = st.columns(3)
            m1.metric("Toplam Ciro (Filtreli)", filt_ciro)
            m2.metric("Toplam Hacim (Filtreli)", filt_lt)
            m3.metric("Toplam Miktar (Filtreli)", filt_miktar)

            # KPI satırı 2 (Yeni isteklerin)
            m4, m5, m6 = st.columns(3)
            m4.metric("Aldığı Stok Çeşidi (Toplam)", tr_int(stok_sayisi))
            m5.metric("Toplam Fatura Sayısı", tr_int(fatura_sayisi))
            m6.metric("Son Fatura (Ay)", f"{son_fatura_ay}. Ay" if son_fatura_ay else "-")

            # İstersen ekstra mini özet
            st.caption(f"Bu müşteri: **{bought_count}** ürün aldı • Evren: **{len(all_products)}** ürün • Almadığı: **{not_bought_count}** ürün")

            # -----------------------------
            # 12 Aylık Trend
            # -----------------------------
            st.subheader(f"📊 {secilen_nokta} - 12 Aylık Trend")

            trend_metric_label = st.radio(
                "Grafik Göstergesi:",
                ["Ciro (TL)", "Hacim (LT)", "Miktar (Adet)"],
                horizontal=True,
                key="sb_metrik_radio_cust"
            )
            y_col_trend = METRIC_MAP[trend_metric_label]

            if "TARİH" in full_n_df.columns and y_col_trend in full_n_df.columns:
                tmp = ensure_metrics(full_n_df)
                trend_data = tmp.groupby("TARİH", as_index=False)[y_col_trend].sum()

                all_months = pd.DataFrame({"TARİH": range(1, 13)})
                trend_data = pd.merge(all_months, trend_data, on="TARİH", how="left").fillna(0)

                fig = px.area(
                    trend_data, x="TARİH", y=y_col_trend, markers=True,
                    color_discrete_sequence=[LINE_COLOR_MAP[y_col_trend]]
                )
                fig.update_traces(hovertemplate=f"Ay: %{{x}}<br>{trend_metric_label}: %{{y:,.2f}}")
                fig.update_xaxes(dtick=1)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Trend verisi oluşturulamadı. ('TARİH' veya metrik kolonu eksik)")

            st.divider()

            # -----------------------------
            # (A) Filtreli Satış Detayı (3 metrik)  — senin mevcut mantığın
            # -----------------------------
            st.subheader("🧾 Satış Detay Tablosu ")

            base_cols = [c for c in ["TARİH", "FİRMA", "STOK ADI"] if c in n_df.columns]
            if base_cols:
                disp = agg_3(n_df, base_cols)
                # Tarih varsa sondan başa
                sort_col = "TARİH" if "TARİH" in disp.columns else "TUTAR"
                disp = disp.sort_values(sort_col, ascending=False)
                disp = format_metrics_for_table(disp)
                st.dataframe(prepare_table(disp), use_container_width=True)
            else:
                st.info("Detay tablo için gerekli kolonlar yok. (TARİH/FİRMA/STOK ADI)")

            st.divider()

            # -----------------------------
            # (B) Aldığı Ürünler — tüm geçmiş (full_n_df) ürün bazlı 3 metrik
            # -----------------------------
            st.subheader("✅ Aldığı Ürünler ")

            if "STOK ADI" in full_n_df.columns:
                bought_tbl = agg_3(full_n_df, ["STOK ADI"]).sort_values("TUTAR", ascending=False)
                bought_tbl = format_metrics_for_table(bought_tbl[["STOK ADI", "TOPLAM LT", "MİKTAR", "TUTAR"]])
                st.dataframe(prepare_table(bought_tbl), use_container_width=True)
            else:
                st.info("Ürün listesi için 'STOK ADI' kolonu gerekli.")

            st.divider()

            # -----------------------------
            # (C) Almadığı Ürünler — evrendeki ürünlerden hiç almamış oldukları
            # -----------------------------
            st.subheader("❌ Almadığı Ürünler ")

            if len(all_products) == 0:
                st.info("Evren ürün listesi oluşturulamadı. (df içinde STOK ADI yok)")
            else:
                nb_df = pd.DataFrame({"STOK ADI": not_bought_products})
                st.dataframe(prepare_table(nb_df), use_container_width=True)


elif st.session_state.page == "Temsilci Detaylı":
    if "ST" not in f_df.columns:
        st.warning("Veride 'ST' kolonu bulunamadı.")
    elif sec_st == "Tümü":
        st.warning("Lütfen üstten bir Temsilci seçin.")
    else:
        # Temsilcinin filtreli verisi
        rep_df = ensure_metrics(f_df[f_df["ST"] == sec_st].copy())

        # Temsilcinin tüm geçmiş verisi (üst filtrelerden bağımsız) -> ürün sattı/satmadı için lazım
        full_rep_df = ensure_metrics(df[df["ST"] == sec_st].copy())

        # -----------------------------
        # Ürün/Firma Evrenleri
        # -----------------------------
        all_products = set(df["STOK ADI"].dropna().unique()) if "STOK ADI" in df.columns else set()

        sold_products = set(full_rep_df["STOK ADI"].dropna().unique()) if "STOK ADI" in full_rep_df.columns else set()
        not_sold_products = sorted(list(all_products - sold_products))

        firm_count = full_rep_df["FİRMA"].nunique() if "FİRMA" in full_rep_df.columns else 0
        sold_product_count = len(sold_products)
        not_sold_product_count = len(not_sold_products)

        # -----------------------------
        # Üst KPI (Filtreli satışlar)
        # -----------------------------
        m1, m2, m3 = st.columns(3)
        m1.metric("Toplam Ciro", tr_tl(rep_df["TUTAR"].sum()))
        m2.metric("Toplam Hacim", tr_num(rep_df["TOPLAM LT"].sum(), 2, "LT"))
        m3.metric("Toplam Miktar", tr_int(rep_df["MİKTAR"].sum(), "Adet"))

        # -----------------------------
        # Yeni KPI'lar (Tüm geçmişe göre)
        # -----------------------------
        m4, m5, m6 = st.columns(3)
        m4.metric("Sattığı Firma Sayısı (Toplam)", tr_int(firm_count))
        m5.metric("Sattığı Ürün Sayısı (Toplam)", tr_int(sold_product_count))
        m6.metric("Satmadığı Ürün Sayısı (Evrene Göre)", tr_int(not_sold_product_count))

        st.caption(
            f"Ürün evreni: **{len(all_products)}** • Bu temsilci sattı: **{sold_product_count}** • Satmadı: **{not_sold_product_count}**"
        )

        st.subheader("Firma Performans Analizi")

        # Grafik için metrik seçimi
        rep_metric = st.radio(
            "Grafik Bazı:",
            ["Ciro (TL)", "Hacim (LT)", "Miktar (Adet)"],
            horizontal=True,
            key="rb_rep_metric"
        )
        rep_col = METRIC_MAP[rep_metric]

        if "FİRMA" in rep_df.columns and rep_col in rep_df.columns:
            f_data = rep_df.groupby("FİRMA", as_index=False)[rep_col].sum().sort_values(rep_col, ascending=False)
            fig = px.bar(f_data, x="FİRMA", y=rep_col, color=rep_col, color_continuous_scale=COLOR_MAP[rep_col])
            fig.update_traces(hovertemplate=f"Firma: %{{x}}<br>{rep_metric}: %{{y:,.2f}}")
            st.plotly_chart(fig, use_container_width=True)

        # -----------------------------
        # Filtreli Ürün Bazlı Satış Detayı (3 metrik)
        # -----------------------------
        st.subheader("Ürün Bazlı Satış Detayı ")

        if "FİRMA" in rep_df.columns and "STOK ADI" in rep_df.columns:
            rep_table = agg_3(rep_df, ["FİRMA", "STOK ADI"]).sort_values("TUTAR", ascending=False)
            show = format_metrics_for_table(rep_table[["FİRMA", "STOK ADI", "TOPLAM LT", "MİKTAR", "TUTAR"]])
            st.dataframe(prepare_table(show), use_container_width=True)
        else:
            st.info("Detay tablo için 'FİRMA' ve 'STOK ADI' gerekli.")

        st.divider()

        # -----------------------------
        # (A) Sattığı Ürünler — tüm geçmiş (full_rep_df) ürün bazlı 3 metrik
        # -----------------------------
        st.subheader("✅ Sattığı Ürünler ")

        if "STOK ADI" in full_rep_df.columns:
            sold_tbl = agg_3(full_rep_df, ["STOK ADI"]).sort_values("TUTAR", ascending=False)
            sold_tbl = format_metrics_for_table(sold_tbl[["STOK ADI", "TOPLAM LT", "MİKTAR", "TUTAR"]])
            st.dataframe(prepare_table(sold_tbl), use_container_width=True)
        else:
            st.info("Ürün listesi için 'STOK ADI' kolonu gerekli.")

        st.divider()

        # -----------------------------
        # (B) Satmadığı Ürünler — evrendeki ürünlerden hiç satmadıkları
        # -----------------------------
        st.subheader("❌ Satmadığı Ürünler ")

        if len(all_products) == 0:
            st.info("Evren ürün listesi oluşturulamadı. (df içinde STOK ADI yok)")
        else:
            ns_df = pd.DataFrame({"STOK ADI": not_sold_products})
            st.dataframe(prepare_table(ns_df), use_container_width=True)

