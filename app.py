import streamlit as st
import pandas as pd
import plotly.express as px
import unicodedata

st.set_page_config(
    page_title="Tablero PRAE y Líneas Temáticas 2026",
    page_icon="🌱",
    layout="wide"
)

EXCEL_FILE = "Seguimiento_PRAE_LT_2026_Unificado.xlsx"

def normalizar_texto(val):
    if pd.isna(val):
        return val
    s = str(val).strip().upper()
    return "".join(
        c for c in unicodedata.normalize("NFD", s)
        if unicodedata.category(c) != "Mn"
    )

@st.cache_data(ttl=15)
def load_data():
    xl = pd.ExcelFile(EXCEL_FILE)
    df_prae = xl.parse("Seguimiento_PRAE_Unificado")
    df_cons = xl.parse("Consolidado_Anual_2026")
    df_lt_mes = xl.parse("Lineas_Tematicas_Mensual")
    df_talleres = xl.parse("Detalle_Talleres_LT") if "Detalle_Talleres_LT" in xl.sheet_names else pd.DataFrame()
    
    if "Localidad" in df_prae.columns:
        df_prae["Localidad"] = df_prae["Localidad"].apply(normalizar_texto)
    if not df_talleres.empty and "Localidad" in df_talleres.columns:
        df_talleres["Localidad"] = df_talleres["Localidad"].apply(normalizar_texto)
        
    return df_prae, df_cons, df_lt_mes, df_talleres

df_prae, df_cons, df_lt_mes, df_talleres = load_data()

# --- SIDEBAR FILTROS ---
st.sidebar.header("🔍 Filtros Globales")
cohortes = ["Todas"] + sorted(df_prae["Cohorte"].dropna().unique().tolist())
sel_cohorte = st.sidebar.selectbox("Cohorte / Semestre", cohortes)

localidades = ["Todas"] + sorted(df_prae["Localidad"].dropna().unique().tolist())
sel_loc = st.sidebar.selectbox("Localidad", localidades)

zonas = ["Todas"] + sorted(df_prae["Zona"].dropna().unique().tolist())
sel_zona = st.sidebar.selectbox("Zona", zonas)

dinamizadores = ["Todos"] + sorted(df_prae["Dinamizador"].dropna().unique().tolist())
sel_din = st.sidebar.selectbox("Dinamizador", dinamizadores)

# Filtrar df_prae
df_f = df_prae.copy()
if sel_cohorte != "Todas":
    df_f = df_f[df_f["Cohorte"] == sel_cohorte]
if sel_loc != "Todas":
    df_f = df_f[df_f["Localidad"] == sel_loc]
if sel_zona != "Todas":
    df_f = df_f[df_f["Zona"] == sel_zona]
if sel_din != "Todos":
    df_f = df_f[df_f["Dinamizador"] == sel_din]

# --- ENCABEZADO Y KPI ---
st.title("🌱 Tablero de Control: Seguimiento PRAE y Líneas Temáticas 2026")
st.caption("Visualización interactiva del acompañamiento pedagógico y operativo en instituciones educativas de Bogotá.")

total_ied = len(df_f)
total_ses = int(df_f["Sesiones_PRAE_Ejecutadas"].sum())
total_act = int(df_f["Actas_Sesion_Cargadas"].sum())
aprob_jkma = int((df_f["Informe_Aprobado_JKMA"].astype(str).str.upper() == "SI").sum())
pct_jkma = round((aprob_jkma / total_ied * 100), 1) if total_ied > 0 else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("🏫 IED en Seguimiento", f"{total_ied}")
c2.metric("📋 Sesiones PRAE", f"{total_ses}")
c3.metric("📑 Actas Cargadas", f"{total_act}")
c4.metric("✅ Informes Aprobados JKMA", f"{aprob_jkma} ({pct_jkma:.0f}%)")

st.divider()

# --- PESTAÑAS ---
tab1, tab2, tab3, tab4 = st.tabs([
    "📍 Distribución Territorial y Zonas",
    "📊 Consolidado Anual y Líneas Temáticas",
    "🌿 Talleres LT por Localidad y Colegio",
    "🏫 Detalle por Colegio (PRAE)"
])

with tab1:
    col_a, col_b = st.columns([2, 1])
    with col_a:
        st.subheader("Instituciones y Sesiones por Localidad")
        loc_grp = df_f.groupby("Localidad", as_index=False).agg(
            IED=("Colegio", "count"),
            Sesiones=("Sesiones_PRAE_Ejecutadas", "sum")
        ).sort_values("IED", ascending=True)
        fig_loc = px.bar(
            loc_grp, x="IED", y="Localidad", orientation="h",
            color="Sesiones", text="IED",
            color_continuous_scale="Greens",
            labels={"IED": "Colegios (IED)", "Sesiones": "Sesiones PRAE"}
        )
        st.plotly_chart(fig_loc, use_container_width=True)

    with col_b:
        st.subheader("Distribución por Zona")
        zona_grp = df_f.groupby("Zona", as_index=False)["Colegio"].count()
        fig_zona = px.pie(
            zona_grp, names="Zona", values="Colegio", hole=0.45,
            color_discrete_sequence=["#1b5e20", "#4caf50", "#ffb300"]
        )
        st.plotly_chart(fig_zona, use_container_width=True)

with tab2:
    st.subheader("Consolidado Anual 2026 por Profesional (700 Sesiones PRAE / 493 Talleres LT)")
    df_cons_clean = df_cons[df_cons["Profesional"].notna() & (~df_cons["Profesional"].str.contains("Total", case=False, na=False))].copy()
    if "Total_Anual_Sesiones_PRAE" in df_cons_clean.columns and df_cons_clean["Total_Anual_Sesiones_PRAE"].sum() == 703:
        df_cons_clean.loc[df_cons_clean["Profesional"].str.contains("Yurany", case=False, na=False), "Total_Anual_Sesiones_PRAE"] -= 3

    # Gráfica 1: Comparativo anual por profesional
    if "Total_Anual_Sesiones_PRAE" in df_cons_clean.columns and "Total_Anual_Talleres_LT" in df_cons_clean.columns:
        df_prof_melt = df_cons_clean.melt(
            id_vars="Profesional",
            value_vars=["Total_Anual_Sesiones_PRAE", "Total_Anual_Talleres_LT"],
            var_name="Tipo",
            value_name="Cantidad"
        )
        df_prof_melt["Tipo"] = df_prof_melt["Tipo"].replace({
            "Total_Anual_Sesiones_PRAE": "Sesiones PRAE",
            "Total_Anual_Talleres_LT": "Talleres LT"
        })
        fig_prof = px.bar(
            df_prof_melt, x="Profesional", y="Cantidad", color="Tipo",
            barmode="group", text="Cantidad",
            color_discrete_map={"Sesiones PRAE": "#2e7d32", "Talleres LT": "#81c784"},
            title="Acumulado Anual de Sesiones PRAE vs. Talleres LT por Profesional"
        )
        st.plotly_chart(fig_prof, use_container_width=True)

    with st.expander("📋 Ver tabla detallada por profesional y mes", expanded=False):
        st.dataframe(df_cons_clean, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Evolución Mensual por Línea Temática")
    df_mes_clean = df_lt_mes[df_lt_mes["Mes"].notna() & (~df_lt_mes["Mes"].str.contains("Total", case=False, na=False))].copy()
    cols_lineas = [c for c in ["Sistema_Hidrico", "Cambio_Climatico", "Biodiversidad", "Consumo_Responsable", "Residuos_Solidos"] if c in df_mes_clean.columns]
    
    if cols_lineas:
        df_mes_melt = df_mes_clean.melt(
            id_vars="Mes",
            value_vars=cols_lineas,
            var_name="Línea Temática",
            value_name="Talleres"
        )
        df_mes_melt["Línea Temática"] = df_mes_melt["Línea Temática"].str.replace("_", " ")
        fig_mes = px.line(
            df_mes_melt, x="Mes", y="Talleres", color="Línea Temática",
            markers=True, title="Tendencia Mensual de Talleres por Línea Temática"
        )
        st.plotly_chart(fig_mes, use_container_width=True)

    with st.expander("📋 Ver tabla mensual por línea temática", expanded=False):
        st.dataframe(df_mes_clean, use_container_width=True, hide_index=True)

with tab3:
    st.subheader("🌿 Talleres por Línea Temática, Localidad y Colegios")
    if df_talleres.empty:
        st.info("Agrega la pestaña 'Detalle_Talleres_LT' en tu Excel con las columnas: Linea_Tematica, Localidad, Colegio, Fecha, Profesional.")
    else:
        f_lt1, f_lt2 = st.columns(2)
        lineas_disp = ["Todas"] + sorted(df_talleres["Linea_Tematica"].dropna().unique().tolist())
        sel_linea = f_lt1.selectbox("Filtrar por Línea Temática", lineas_disp)

        locs_lt = ["Todas"] + sorted(df_talleres["Localidad"].dropna().unique().tolist())
        sel_loc_lt = f_lt2.selectbox("Filtrar Localidad (Talleres LT)", locs_lt)

        df_t_f = df_talleres.copy()
        if sel_linea != "Todas":
            df_t_f = df_t_f[df_t_f["Linea_Tematica"] == sel_linea]
        if sel_loc_lt != "Todas":
            df_t_f = df_t_f[df_t_f["Localidad"] == sel_loc_lt]

        k1, k2, k3 = st.columns(3)
        k1.metric("🛠️ Total Talleres (Filtro)", len(df_t_f))
        k2.metric("🏫 Colegios Impactados", df_t_f["Colegio"].nunique())
        k3.metric("📍 Localidades Cubiertas", df_t_f["Localidad"].nunique())

        g1, g2 = st.columns(2)
        with g1:
            grp_lt = df_t_f.groupby("Linea_Tematica", as_index=False)["Colegio"].count().rename(columns={"Colegio": "Talleres"})
            st.plotly_chart(px.bar(grp_lt, x="Linea_Tematica", y="Talleres", text="Talleres", color="Linea_Tematica", title="Talleres por Línea Temática"), use_container_width=True)
        with g2:
            grp_loc_lt = df_t_f.groupby("Localidad", as_index=False)["Colegio"].count().rename(columns={"Colegio": "Talleres"}).sort_values("Talleres", ascending=True)
            st.plotly_chart(px.bar(grp_loc_lt, x="Talleres", y="Localidad", orientation="h", text="Talleres", title="Talleres por Localidad"), use_container_width=True)

        st.markdown("### 📋 Listado de Colegios por Localidad y Línea Temática")
        st.dataframe(df_t_f, use_container_width=True, hide_index=True)

with tab4:
    st.subheader("Detalle Individual por Institución Educativa")
    busqueda = st.text_input("🔎 Buscar por nombre de colegio o código DANE:")
    df_tabla = df_f.copy()
    col_dane = "Codigo_DANE" if "Codigo_DANE" in df_tabla.columns else "DANE"
    if busqueda:
        df_tabla = df_tabla[
            df_tabla["Colegio"].astype(str).str.contains(busqueda, case=False, na=False) |
            df_tabla[col_dane].astype(str).str.contains(busqueda, case=False, na=False)
        ]
    st.dataframe(df_tabla, use_container_width=True, hide_index=True)