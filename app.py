import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Tablero PRAE y Líneas Temáticas 2026",
    page_icon="🌱",
    layout="wide"
)

@st.cache_data
def cargar_datos():
    archivo = "Seguimiento_PRAE_LT_2026_Unificado.xlsx"
    df_seg = pd.read_excel(archivo, sheet_name="Seguimiento_PRAE_Unificado")
    df_cons = pd.read_excel(archivo, sheet_name="Consolidado_Anual_2026")
    df_lt = pd.read_excel(archivo, sheet_name="Lineas_Tematicas_Mensual")
    return df_seg, df_cons, df_lt

try:
    df_seg, df_cons, df_lt = cargar_datos()
except Exception as e:
    st.error(f"No se pudo cargar 'Seguimiento_PRAE_LT_2026_Unificado.xlsx'. Asegúrate de subirlo junto a app.py. Detalle: {e}")
    st.stop()

st.title("🌱 Tablero de Control: Seguimiento PRAE y Líneas Temáticas 2026")
st.markdown("Visualización interactiva del acompañamiento pedagógico y operativo en instituciones educativas de Bogotá.")

# --- BARRA LATERAL DE FILTROS ---
st.sidebar.header("🔎 Filtros de Seguimiento")

cohortes = ["Todas"] + sorted(df_seg["Cohorte"].dropna().unique().tolist())
cohorte_sel = st.sidebar.selectbox("Cohorte", cohortes)

localidades = ["Todas"] + sorted(df_seg["Localidad"].dropna().unique().tolist())
localidad_sel = st.sidebar.selectbox("Localidad", localidades)

zonas = ["Todas"] + sorted(df_seg["Zona"].dropna().unique().tolist())
zona_sel = st.sidebar.selectbox("Zona", zonas)

dinamizadores = ["Todos"] + sorted(df_seg["Dinamizador"].dropna().unique().tolist())
dinamizador_sel = st.sidebar.selectbox("Dinamizador", dinamizadores)

# Aplicar filtros a df_seg
df_filtrado = df_seg.copy()
if cohorte_sel != "Todas":
    df_filtrado = df_filtrado[df_filtrado["Cohorte"] == cohorte_sel]
if localidad_sel != "Todas":
    df_filtrado = df_filtrado[df_filtrado["Localidad"] == localidad_sel]
if zona_sel != "Todas":
    df_filtrado = df_filtrado[df_filtrado["Zona"] == zona_sel]
if dinamizador_sel != "Todos":
    df_filtrado = df_filtrado[df_filtrado["Dinamizador"] == dinamizador_sel]

# --- TARJETAS KPI ---
col1, col2, col3, col4 = st.columns(4)

total_ied = len(df_filtrado)
sesiones_seg = int(df_filtrado["Sesiones_PRAE_Ejecutadas"].sum())
actas_seg = int(df_filtrado["Actas_Sesion_Cargadas"].sum())
aprobados_jkma = int((df_filtrado["Informe_Aprobado_JKMA"].astype(str).str.upper() == "SI").sum())
pct_aprobacion = (aprobados_jkma / total_ied * 100) if total_ied > 0 else 0

col1.metric("🏫 IED en Seguimiento", f"{total_ied}")
col2.metric("📋 Sesiones PRAE (Filtro)", f"{sesiones_seg}")
col3.metric("📑 Actas Cargadas", f"{actas_seg}")
col4.metric("✅ Informes Aprobados JKMA", f"{aprobados_jkma} ({pct_aprobacion:.0f}%)")

st.divider()

# --- PESTAÑAS PRINCIPALES ---
tab1, tab2, tab3 = st.tabs([
    "📍 Distribución Territorial y Zonas",
    "📊 Consolidado Anual y Líneas Temáticas",
    "🏫 Detalle por Colegio"
])

with tab1:
    c1, c2 = st.columns([2, 1])
    
    with c1:
        st.subheader("Instituciones y Sesiones por Localidad")
        res_loc = df_filtrado.groupby("Localidad", as_index=False).agg(
            Colegios=("Codigo_DANE", "count"),
            Sesiones=("Sesiones_PRAE_Ejecutadas", "sum")
        ).sort_values("Colegios", ascending=True)
        
        fig_loc = px.bar(
            res_loc,
            x="Colegios",
            y="Localidad",
            orientation="h",
            text="Colegios",
            color="Sesiones",
            color_continuous_scale="Greens",
            labels={"Colegios": "Número de IED", "Localidad": "Localidad", "Sesiones": "Sesiones PRAE"}
        )
        fig_loc.update_layout(height=480, margin=dict(l=10, r=10, t=30, b=10))
        st.plotly_chart(fig_loc, use_container_width=True)

    with c2:
        st.subheader("Distribución por Zona")
        res_zona = df_filtrado.groupby("Zona", as_index=False).agg(
            Colegios=("Codigo_DANE", "count")
        )
        fig_zona = px.pie(
            res_zona,
            names="Zona",
            values="Colegios",
            hole=0.45,
            color_discrete_sequence=["#2E7D32", "#66BB6A", "#FFA726"]
        )
        fig_zona.update_traces(textinfo="percent+label+value")
        fig_zona.update_layout(height=480, margin=dict(l=10, r=10, t=30, b=10))
        st.plotly_chart(fig_zona, use_container_width=True)

    st.subheader("Acompañamientos por Dinamizador (Según filtros)")
    res_din = df_filtrado.groupby(["Dinamizador", "Cohorte"], as_index=False).agg(
        Colegios=("Codigo_DANE", "count"),
        Sesiones_PRAE=("Sesiones_PRAE_Ejecutadas", "sum"),
        Talleres_PRAE=("Talleres_PRAE_Ejecutados", "sum")
    )
    fig_din = px.bar(
        res_din,
        x="Dinamizador",
        y="Sesiones_PRAE",
        color="Cohorte",
        barmode="group",
        text="Sesiones_PRAE",
        color_discrete_sequence=["#1B5E20", "#81C784"]
    )
    fig_din.update_layout(height=380)
    st.plotly_chart(fig_din, use_container_width=True)

with tab2:
    st.subheader("Acumulado Anual 2026 por Profesional (Sesiones PRAE vs. Talleres LT)")
    
    k1, k2, k3 = st.columns(3)
    k1.metric("Total Sesiones PRAE 2026", int(df_cons["Total_Anual_Sesiones_PRAE"].sum()))
    k2.metric("Total Talleres LT 2026", int(df_cons["Total_Anual_Talleres_LT"].sum()))
    k3.metric("Total Intervenciones 2026", int(df_cons["Total_Anual_Sesiones_PRAE"].sum() + df_cons["Total_Anual_Talleres_LT"].sum()))

    df_cons_melt = df_cons.melt(
        id_vars="Profesional",
        value_vars=["Total_Anual_Sesiones_PRAE", "Total_Anual_Talleres_LT"],
        var_name="Tipo_Actividad",
        value_name="Cantidad"
    )
    df_cons_melt["Tipo_Actividad"] = df_cons_melt["Tipo_Actividad"].replace({
        "Total_Anual_Sesiones_PRAE": "Sesiones PRAE",
        "Total_Anual_Talleres_LT": "Talleres Líneas Temáticas"
    })

    fig_cons = px.bar(
        df_cons_melt,
        x="Profesional",
        y="Cantidad",
        color="Tipo_Actividad",
        barmode="group",
        text="Cantidad",
        color_discrete_sequence=["#1B5E20", "#0288D1"]
    )
    fig_cons.update_layout(height=420)
    st.plotly_chart(fig_cons, use_container_width=True)

    st.subheader("Evolución Mensual por Línea Temática")
    lineas_cols = ["Sistema_Hidrico", "Cambio_Climatico", "Biodiversidad", "Consumo_Responsable", "Residuos_Solidos"]
    df_lt_melt = df_lt.melt(
        id_vars="Mes",
        value_vars=lineas_cols,
        var_name="Linea_Tematica",
        value_name="Talleres"
    )
    df_lt_melt["Linea_Tematica"] = df_lt_melt["Linea_Tematica"].str.replace("_", " ")

    fig_lt = px.line(
        df_lt_melt,
        x="Mes",
        y="Talleres",
        color="Linea_Tematica",
        markers=True
    )
    fig_lt.update_layout(height=420)
    st.plotly_chart(fig_lt, use_container_width=True)

with tab3:
    st.subheader("Consulta Detallada por Institución Educativa")
    busqueda = st.text_input("🔍 Buscar por nombre de colegio o código DANE:", "")
    
    df_tabla = df_filtrado.copy()
    if busqueda.strip():
        mask = (
            df_tabla["Colegio"].astype(str).str.contains(busqueda, case=False, na=False) |
            df_tabla["Codigo_DANE"].astype(str).str.contains(busqueda, case=False, na=False)
        )
        df_tabla = df_tabla[mask]

    columnas_mostrar = [
        "Cohorte", "Dinamizador", "Codigo_DANE", "Colegio", "Localidad", "Zona",
        "Sesiones_PRAE_Ejecutadas", "Actas_Sesion_Cargadas",
        "Talleres_PRAE_Ejecutados", "Informe_Aprobado_JKMA", "Informe_en_Drive"
    ]
    st.dataframe(df_tabla[columnas_mostrar], use_container_width=True, hide_index=True)
