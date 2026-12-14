"""Tablero Agropecuario EVA (2007–2018): Cultivo de Café en Colombia.

Dashboard interactivo en Dash + Plotly alimentado por los datos reales depurados
en data/processed/eva_cafe_limpio.csv (n = 7,262 registros válidos) y la auditoría
generada por scripts/depurar_eva.py.
"""

import json
from pathlib import Path

import dash
from dash import dcc, html, Input, Output
import dash_bootstrap_components as dbc
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ==============================================================================
# 1. CONFIGURACIÓN VISUAL Y RUTAS DEL PROYECTO
# ==============================================================================
BASE_DIR = Path(__file__).resolve().parent
DATA_PROCESSED_DIR = BASE_DIR / "data" / "processed"
RUTA_CSV_CAFE = DATA_PROCESSED_DIR / "eva_cafe_limpio.csv"
RUTA_CSV_DESCARTADOS = DATA_PROCESSED_DIR / "eva_cafe_descartados.csv"
RUTA_AUDITORIA_JSON = DATA_PROCESSED_DIR / "eva_auditoria_resumen.json"

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY, dbc.icons.FONT_AWESOME],
    suppress_callback_exceptions=True,
)
app.title = "Tablero Agropecuario EVA 2007–2018: Café en Colombia"

VERDE_OSCURO = "#1B4332"
VERDE_MEDIO = "#2D6A4F"
DORADO_CAFE = "#E9C46A"
CAFE_OSCURO = "#4A2C2A"
FONDO_SUAVE = "#F4F6F5"

MAPA_DEPTOS_TILDE = {
    "BOYACA": "BOYACÁ",
    "BOLIVAR": "BOLÍVAR",
    "CAQUETA": "CAQUETÁ",
    "CORDOBA": "CÓRDOBA",
    "CHOCO": "CHOCÓ",
    "ATLANTICO": "ATLÁNTICO",
    "GUAINIA": "GUAINÍA",
    "VAUPES": "VAUPÉS",
    "QUINDIO": "QUINDÍO",
}


# ==============================================================================
# 2. CARGA DE DATOS REALES DEPURADOS Y AUDITORÍA
# ==============================================================================
def cargar_datos():
    """Carga el CSV real depurado de café junto con los registros descartados y auditoría."""
    if RUTA_CSV_CAFE.exists():
        df = pd.read_csv(RUTA_CSV_CAFE, low_memory=False)
        renombres = {
            "DEPARTAMENTO": "Departamento",
            "Departamento": "Departamento",
            "MUNICIPIO": "Municipio",
            "AÑO": "Ano",
            "Área Sembrada (ha)": "Area_Sembrada",
            "Área Sembrada": "Area_Sembrada",
            "Area Sembrada (ha)": "Area_Sembrada",
            "Área Cosechada (ha)": "Area_Cosechada",
            "Área Cosechada": "Area_Cosechada",
            "Area Cosechada (ha)": "Area_Cosechada",
            "Producción (t)": "Produccion",
            "Producción": "Produccion",
            "Rendimiento (t/ha)": "Rendimiento",
            "Rendimiento": "Rendimiento",
            "Rendimiento_Original (t/ha)": "Rendimiento_Original",
        }
        df = df.rename(columns={k: v for k, v in renombres.items() if k in df.columns})
        cols_req = {"Departamento", "Area_Sembrada", "Area_Cosechada", "Produccion", "Rendimiento"}
        if cols_req.issubset(df.columns):
            df["Departamento"] = (
                df["Departamento"].astype(str).str.strip().str.upper().replace(MAPA_DEPTOS_TILDE)
            )
            df_desc = (
                pd.read_csv(RUTA_CSV_DESCARTADOS, low_memory=False)
                if RUTA_CSV_DESCARTADOS.exists()
                else pd.DataFrame()
            )
            auditoria = {}
            if RUTA_AUDITORIA_JSON.exists():
                with open(RUTA_AUDITORIA_JSON, "r", encoding="utf-8") as f:
                    auditoria = json.load(f)
            return df, df_desc, auditoria, True

    # Respaldo sintético en caso de no haberse ejecutado scripts/depurar_eva.py
    np.random.seed(42)
    atipicos_cundi = [4.28, 5.58, 5.95, 6.45, 6.65, 7.12, 7.65, 8.20, 9.52, 10.55, 10.75]
    deptos_info = [
        ("HUILA", 420, 1.12, 0.14, 1.56),
        ("ANTIOQUIA", 1096, 1.00, 0.30, 2.00),
        ("NARIÑO", 466, 1.00, 0.26, 1.90),
        ("TOLIMA", 451, 0.93, 0.27, 1.87),
        ("VALLE DEL CAUCA", 468, 0.88, 0.27, 1.87),
        ("SANTANDER", 852, 0.86, 0.35, 2.00),
        ("CUNDINAMARCA", 812 - len(atipicos_cundi), 0.85, 0.30, 1.80),
        ("BOYACÁ", 471, 0.77, 0.22, 1.50),
    ]
    filas = []
    for depto, n_reg, med, sd, mx in deptos_info:
        rend = np.clip(np.random.normal(med, sd * 0.75, n_reg), 0.15, mx)
        area_s = np.clip(np.random.lognormal(mean=6.6, sigma=1.1, size=n_reg), 5, 20465)
        area_c = area_s * np.random.uniform(0.80, 0.98, n_reg)
        prod = area_c * rend
        for i in range(n_reg):
            filas.append(
                {
                    "Departamento": depto,
                    "Ano": int(np.random.randint(2007, 2019)),
                    "Area_Sembrada": area_s[i],
                    "Area_Cosechada": area_c[i],
                    "Produccion": prod[i],
                    "Rendimiento": rend[i],
                }
            )
    for val in atipicos_cundi:
        area_c_at = np.random.uniform(100, 400)
        filas.append(
            {
                "Departamento": "CUNDINAMARCA",
                "Ano": 2008,
                "Area_Sembrada": area_c_at * np.random.uniform(1.02, 1.15),
                "Area_Cosechada": area_c_at,
                "Produccion": area_c_at * val,
                "Rendimiento": val,
            }
        )
    return pd.DataFrame(filas), pd.DataFrame(), {}, False


df_cafe, df_descartados, AUDITORIA, USANDO_DATOS_REALES = cargar_datos()
df_rend = df_cafe[df_cafe["Area_Cosechada"] > 0].copy()

N_TOTAL = len(df_cafe)
N_REND = len(df_rend)
N_INICIAL_CAFE = AUDITORIA.get("cafe", {}).get("registros_iniciales", N_TOTAL)
N_DESC_CAFE = AUDITORIA.get("cafe", {}).get("registros_descartados", len(df_descartados))


# ==============================================================================
# 3. FUNCIONES ESTADÍSTICAS Y FIGURAS DEL INFORME (FIGURAS 1 A 8)
# ==============================================================================
def _pearson_ci(x: pd.Series, y: pd.Series):
    """Calcula r de Pearson, IC 95% (transformación z de Fisher), R² y rho de Spearman."""
    r = float(x.corr(y))
    rho = float(x.rank().corr(y.rank()))
    n = len(x)
    z = np.arctanh(r)
    se = 1.0 / np.sqrt(max(n - 3, 1))
    lo, hi = np.tanh([z - 1.96 * se, z + 1.96 * se])
    return r, lo, hi, r**2, rho


def _kruskal_wallis_y_levene(groups: list[np.ndarray]):
    """Calcula H de Kruskal-Wallis, epsilon cuadrado, Levene W y ANOVA F."""
    all_vals = np.concatenate(groups)
    n_tot = len(all_vals)
    k_grp = len(groups)
    ranks = pd.Series(all_vals).rank(method="average").values
    _, counts = np.unique(all_vals, return_counts=True)
    tie_corr = 1.0 - np.sum(counts**3 - counts) / (n_tot**3 - n_tot)
    idx = 0
    sum_r2_n = 0.0
    for g in groups:
        k = len(g)
        sum_r2_n += (np.sum(ranks[idx : idx + k]) ** 2) / k
        idx += k
    h_val = ((12.0 / (n_tot * (n_tot + 1))) * sum_r2_n - 3 * (n_tot + 1)) / tie_corr
    eps2 = (h_val - k_grp + 1) / (n_tot - k_grp)

    z_groups = [np.abs(g - np.median(g)) for g in groups]
    z_all = np.concatenate(z_groups)
    z_grand = np.mean(z_all)
    w_lev = (sum(len(z) * (np.mean(z) - z_grand) ** 2 for z in z_groups) / (k_grp - 1)) / (
        sum(np.sum((z - np.mean(z)) ** 2) for z in z_groups) / (n_tot - k_grp)
    )
    return float(h_val), float(eps2), float(w_lev)


# --- FIGURA 1: 4 Histogramas + Boxplots en escala logarítmica ---
def crear_figura_1():
    fig = make_subplots(
        rows=2,
        cols=4,
        row_heights=[0.70, 0.30],
        shared_xaxes=True,
        vertical_spacing=0.06,
        horizontal_spacing=0.08,
        subplot_titles=(
            "Área Sembrada<br><sub>(ha)</sub>",
            "Área Cosechada<br><sub>(ha)</sub>",
            "Producción<br><sub>(t)</sub>",
            "Rendimiento<br><sub>(t/ha)</sub>",
        ),
    )
    vars_f1 = ["Area_Sembrada", "Area_Cosechada", "Produccion", "Rendimiento"]
    for col_idx, col_name in enumerate(vars_f1, start=1):
        base = df_rend if col_name == "Rendimiento" else df_cafe
        serie_pos = base.loc[base[col_name] > 0, col_name].dropna()
        med_val = float(serie_pos.median())
        vals = np.log10(serie_pos)

        fig.add_trace(
            go.Histogram(x=vals, nbinsx=35, marker_color="#5B8FB9", showlegend=False),
            row=1,
            col=col_idx,
        )
        fig.add_vline(
            x=np.log10(med_val),
            line_dash="dash",
            line_color="red",
            line_width=1.8,
            row=1,
            col=col_idx,
        )
        fig.add_trace(
            go.Box(x=vals, marker_color="#E07A7A", showlegend=False, name=""),
            row=2,
            col=col_idx,
        )
        fig.update_xaxes(showticklabels=False, row=1, col=col_idx)
        fig.update_xaxes(
            title_text=f"log10 (Mdn = {med_val:,.2f})",
            title_font=dict(size=10.5),
            tickfont=dict(size=10),
            nticks=5,
            automargin=True,
            row=2,
            col=col_idx,
        )
        fig.update_yaxes(tickfont=dict(size=10), nticks=5, automargin=True, row=1, col=col_idx)
        fig.update_yaxes(showticklabels=False, row=2, col=col_idx)

    fig.update_yaxes(title_text="Frecuencia", title_font=dict(size=11), row=1, col=1)
    fig.update_annotations(font=dict(size=12), yshift=6)
    fig.update_layout(
        title=dict(
            text="Figura 1 — Distribución de las Variables Cuantitativas del Café (Escala Logarítmica)",
            x=0.01,
            y=0.97,
            font=dict(size=15),
        ),
        height=500,
        template="plotly_white",
        margin=dict(t=105, b=55, l=60, r=25),
    )
    return fig


# --- FIGURA 2: Boxplot 5 Departamentos Exploratorios ---
def crear_figura_2():
    deptos_5 = ["ANTIOQUIA", "BOYACÁ", "CUNDINAMARCA", "SANTANDER", "VALLE DEL CAUCA"]
    df_5 = df_rend[df_rend["Departamento"].isin(deptos_5)]
    fig = px.box(
        df_5,
        x="Departamento",
        y="Rendimiento",
        color="Departamento",
        category_orders={"Departamento": deptos_5},
        title="Figura 2 — Diagrama de Cajas: Rendimiento en Cinco Departamentos Seleccionados",
        labels={"Rendimiento": "Rendimiento en t/ha"},
    )
    fig.update_layout(template="plotly_white", height=400, showlegend=False)
    return fig


# --- FIGURA 5: Matrices de Correlación (Pearson y Spearman) ---
def crear_figura_5():
    vars_cols = ["Area_Sembrada", "Area_Cosechada", "Produccion", "Rendimiento"]
    vars_labels = ["Área<br>Sembrada", "Área<br>Cosechada", "Producción", "Rendimiento"]
    df_corr = df_rend[vars_cols].dropna()
    z_p = df_corr.corr(method="pearson").values.tolist()
    z_s = df_corr.rank().corr(method="pearson").values.tolist()

    fig = make_subplots(
        rows=1,
        cols=2,
        shared_yaxes=True,
        horizontal_spacing=0.08,
        subplot_titles=("Correlación de Pearson", "Correlación de Spearman"),
    )
    fig.add_trace(
        go.Heatmap(
            z=z_p,
            x=vars_labels,
            y=vars_labels,
            colorscale="RdBu_r",
            zmin=-1,
            zmax=1,
            text=[[f"{v:.2f}" for v in r] for r in z_p],
            texttemplate="<b>%{text}</b>",
            textfont=dict(size=11),
            showscale=False,
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Heatmap(
            z=z_s,
            x=vars_labels,
            y=vars_labels,
            colorscale="RdBu_r",
            zmin=-1,
            zmax=1,
            text=[[f"{v:.2f}" for v in r] for r in z_s],
            texttemplate="<b>%{text}</b>",
            textfont=dict(size=11),
            showscale=True,
            colorbar=dict(x=1.02, thickness=14, len=0.88),
        ),
        row=1,
        col=2,
    )

    fig.update_yaxes(autorange="reversed", tickfont=dict(size=11), automargin=True, row=1, col=1)
    fig.update_yaxes(autorange="reversed", showticklabels=False, row=1, col=2)
    fig.update_xaxes(tickangle=-30, tickfont=dict(size=10), automargin=True, row=1, col=1)
    fig.update_xaxes(tickangle=-30, tickfont=dict(size=10), automargin=True, row=1, col=2)
    fig.update_annotations(font=dict(size=13), yshift=8)
    fig.update_layout(
        title=dict(
            text="Figura 5 — Comparación Paramétrica (Pearson) vs. No Paramétrica (Spearman)",
            x=0.01,
            y=0.97,
            font=dict(size=14),
        ),
        height=460,
        template="plotly_white",
        margin=dict(t=95, b=85, l=95, r=60),
    )
    return fig


# --- FIGURA 3: 3 Diagramas de Dispersión (Original, Log-Log, Rendimiento) ---
def crear_figura_3():
    r_ac_pr = float(df_cafe["Area_Cosechada"].corr(df_cafe["Produccion"]))
    m_pos = df_cafe[(df_cafe["Area_Cosechada"] > 0) & (df_cafe["Produccion"] > 0)]
    r_log = float(np.log10(m_pos["Area_Cosechada"]).corr(np.log10(m_pos["Produccion"])))
    r_ac_re = float(df_rend["Area_Cosechada"].corr(df_rend["Rendimiento"]))

    fig = make_subplots(
        rows=1,
        cols=3,
        horizontal_spacing=0.11,
        subplot_titles=(
            f"Producción vs. Área Cosechada<br><sub>(r = {r_ac_pr:.3f})</sub>",
            f"Mismo par en Escala Log-Log<br><sub>(r = {r_log:.3f})</sub>",
            f"Rendimiento vs. Área Cosechada<br><sub>(r = {r_ac_re:.3f})</sub>",
        ),
    )

    # Panel 1: Producción vs Área Cosechada (todos los datos reales)
    m_p1 = df_cafe if len(df_cafe) <= 7500 else df_cafe.sample(2000, random_state=7)
    fig.add_trace(
        go.Scattergl(
            x=m_p1["Area_Cosechada"],
            y=m_p1["Produccion"],
            mode="markers",
            marker=dict(color="green", opacity=0.35, size=4.5),
            name="Municipios",
        ),
        row=1,
        col=1,
    )
    slope1, inter1 = np.polyfit(df_cafe["Area_Cosechada"], df_cafe["Produccion"], 1)
    x_l = np.linspace(0, df_cafe["Area_Cosechada"].max(), 50)
    fig.add_trace(
        go.Scatter(
            x=x_l,
            y=slope1 * x_l + inter1,
            mode="lines",
            line=dict(color="red", width=2.5),
            name="OLS",
        ),
        row=1,
        col=1,
    )
    fig.update_xaxes(
        title_text="Área cosechada (ha)",
        title_font=dict(size=11),
        tickfont=dict(size=10),
        nticks=5,
        automargin=True,
        row=1,
        col=1,
    )
    fig.update_yaxes(
        title_text="Producción (t)",
        title_font=dict(size=11),
        title_standoff=6,
        tickfont=dict(size=10),
        nticks=6,
        automargin=True,
        row=1,
        col=1,
    )

    # Panel 2: Log-log
    fig.add_trace(
        go.Scattergl(
            x=m_pos["Area_Cosechada"],
            y=m_pos["Produccion"],
            mode="markers",
            marker=dict(color="#1B4332", opacity=0.35, size=4.5),
            showlegend=False,
        ),
        row=1,
        col=2,
    )
    fig.update_xaxes(
        type="log",
        title_text="Área cosechada (ha, log)",
        title_font=dict(size=11),
        tickfont=dict(size=10),
        automargin=True,
        row=1,
        col=2,
    )
    fig.update_yaxes(
        type="log",
        title_text="Producción (t, log)",
        title_font=dict(size=11),
        title_standoff=6,
        tickfont=dict(size=10),
        automargin=True,
        row=1,
        col=2,
    )

    # Panel 3: Rendimiento vs Área Cosechada (eje limitado a 3.0 t/ha como en el informe)
    m_sub = df_rend[df_rend["Rendimiento"] <= 3.0]
    fig.add_trace(
        go.Scattergl(
            x=m_sub["Area_Cosechada"],
            y=m_sub["Rendimiento"],
            mode="markers",
            marker=dict(color="purple", opacity=0.32, size=4.5),
            showlegend=False,
        ),
        row=1,
        col=3,
    )
    slope3, inter3 = np.polyfit(df_rend["Area_Cosechada"], df_rend["Rendimiento"], 1)
    fig.add_trace(
        go.Scatter(
            x=x_l,
            y=slope3 * x_l + inter3,
            mode="lines",
            line=dict(color="red", width=2.5),
            showlegend=False,
        ),
        row=1,
        col=3,
    )
    fig.update_xaxes(
        title_text="Área cosechada (ha)",
        title_font=dict(size=11),
        tickfont=dict(size=10),
        nticks=5,
        automargin=True,
        row=1,
        col=3,
    )
    fig.update_yaxes(
        range=[0, 3.0],
        title_text="Rendimiento (t/ha)",
        title_font=dict(size=11),
        title_standoff=6,
        tickfont=dict(size=10),
        nticks=6,
        automargin=True,
        row=1,
        col=3,
    )

    fig.update_annotations(font=dict(size=12), yshift=10)
    fig.update_layout(
        title=dict(
            text="Figura 3 — Diagramas de Dispersión con Recta de Mínimos Cuadrados",
            x=0.01,
            y=0.97,
            font=dict(size=15),
        ),
        height=480,
        template="plotly_white",
        showlegend=False,
        margin=dict(t=115, b=65, l=65, r=30),
    )
    return fig


# --- FIGURA 4: Producción vs Área Sembrada ---
def crear_figura_4():
    r, lo, hi, r2, rho = _pearson_ci(df_cafe["Area_Sembrada"], df_cafe["Produccion"])
    fig = go.Figure()
    fig.add_trace(
        go.Scattergl(
            x=df_cafe["Area_Sembrada"],
            y=df_cafe["Produccion"],
            mode="markers",
            marker=dict(color="#4EA8DE", opacity=0.45, size=5),
            name="Municipios",
        )
    )
    slope, inter = np.polyfit(df_cafe["Area_Sembrada"], df_cafe["Produccion"], 1)
    x_l = np.linspace(0, df_cafe["Area_Sembrada"].max(), 100)
    fig.add_trace(
        go.Scatter(
            x=x_l,
            y=slope * x_l + inter,
            mode="lines",
            line=dict(color="#1D3557", width=3.5),
            name=f"Recta OLS (r = {r:.3f})",
        )
    )
    fig.add_annotation(
        x=3800,
        y=16500,
        text=(
            f"<b>r = {r:.3f} (IC 95%: {lo:.3f} – {hi:.3f})</b><br>"
            f"R² = {r2 * 100:.1f}% | ρ Spearman = {rho:.3f}<br>"
            f"n = {len(df_cafe):,} | p < .001"
        ),
        showarrow=False,
        bgcolor="white",
        bordercolor="#1D3557",
        borderwidth=1.5,
        align="left",
    )
    fig.update_layout(
        title="Figura 4 — Producción (t) frente a Área Sembrada (ha) — Café (EVA 2007–2018)",
        xaxis_title="Área sembrada (ha)",
        yaxis_title="Producción (t)",
        xaxis=dict(rangemode="tozero"),
        yaxis=dict(rangemode="tozero"),
        template="plotly_white",
        height=430,
        showlegend=False,
    )
    return fig


# --- FIGURA 6: Boxplot 8 Principales Departamentos ---
def crear_figura_6():
    orden = [
        "HUILA",
        "ANTIOQUIA",
        "NARIÑO",
        "TOLIMA",
        "VALLE DEL CAUCA",
        "SANTANDER",
        "CUNDINAMARCA",
        "BOYACÁ",
    ]
    df_8 = df_rend[df_rend["Departamento"].isin(orden)]
    max_cundi = float(df_8[df_8["Departamento"] == "CUNDINAMARCA"]["Rendimiento"].max())
    fig = px.box(
        df_8,
        x="Departamento",
        y="Rendimiento",
        color="Departamento",
        category_orders={"Departamento": orden},
        title=f"Figura 6 — Diagrama de Cajas del Rendimiento por Departamento (8 Principales, n = {len(df_8):,})",
        labels={"Rendimiento": "Rendimiento (t/ha)"},
    )
    fig.add_annotation(
        x="CUNDINAMARCA",
        y=max_cundi,
        text=f"11 atípicos año 2008<br>(4.28 a {max_cundi:.2f} t/ha)",
        showarrow=True,
        arrowhead=2,
        bgcolor="#FFF3CD",
        bordercolor="#FFC107",
    )
    fig.update_layout(template="plotly_white", height=390, showlegend=False)
    return fig


def _calcular_tabla_8():
    """Calcula la tabla de contingencia Departamento × Nivel de Rendimiento (N = 7,219)."""
    deptos_6 = ["ANTIOQUIA", "SANTANDER", "CUNDINAMARCA", "BOYACÁ", "VALLE DEL CAUCA", "NARIÑO"]
    sub = df_rend.copy()
    sub["Depto_Grp"] = np.where(sub["Departamento"].isin(deptos_6), sub["Departamento"], "OTROS")
    sub["Nivel"] = pd.cut(
        sub["Rendimiento"],
        bins=[-np.inf, 0.69, 1.10, np.inf],
        labels=["Bajo (≤ 0.69 t/ha)", "Medio (0.69–1.10 t/ha)", "Alto (> 1.10 t/ha)"],
    )
    orden_filas = deptos_6 + ["OTROS"]
    ct = pd.crosstab(sub["Depto_Grp"], sub["Nivel"]).reindex(orden_filas)
    pct = (ct.div(ct.sum(axis=1), axis=0) * 100).round(1)

    obs = ct.values
    n_tot = obs.sum()
    exp = (obs.sum(axis=1, keepdims=True) @ obs.sum(axis=0, keepdims=True)) / n_tot
    chi2 = float(np.sum((obs - exp) ** 2 / exp))
    v_cramer = float(np.sqrt(chi2 / (n_tot * (min(ct.shape) - 1))))
    return ct, pct, chi2, v_cramer, int(n_tot)


# --- FIGURA 7: Barras Apiladas al 100% ---
def crear_figura_7():
    _, pct, _, _, _ = _calcular_tabla_8()
    df_n = pct.reset_index().rename(columns={"Depto_Grp": "Departamento"})
    df_m = df_n.melt(id_vars="Departamento", var_name="Nivel", value_name="Porcentaje")
    fig = px.bar(
        df_m,
        y="Departamento",
        x="Porcentaje",
        color="Nivel",
        orientation="h",
        title="Figura 7 — Nivel de Rendimiento por Departamento (Barras Apiladas al 100%)",
        color_discrete_map={
            "Bajo (≤ 0.69 t/ha)": "#C1121F",
            "Medio (0.69–1.10 t/ha)": "#F77F00",
            "Alto (> 1.10 t/ha)": "#2D6A4F",
        },
        text_auto=".1f",
    )
    fig.update_layout(
        template="plotly_white",
        height=390,
        barmode="stack",
        xaxis_title="Porcentaje de registros (%)",
    )
    return fig


# --- FIGURA 8: Serie Histórica 2007-2018 y Pronósticos ---
def crear_figura_8():
    if "Ano" in df_cafe.columns:
        serie = (df_cafe.groupby("Ano")["Produccion"].sum() / 1000.0).sort_index()
        anos = [int(a) for a in serie.index]
        prod_obs = [round(float(v), 2) for v in serie.values]
    else:
        anos = list(range(2007, 2019))
        prod_obs = [829, 829, 709, 779, 640, 627, 652, 728, 851, 854, 852, 856]

    fig = go.Figure()
    fig.add_vrect(
        x0=2015.5,
        x1=2018.5,
        fillcolor="gray",
        opacity=0.15,
        line_width=0,
        annotation_text="Prueba (2016–2018)",
    )
    fig.add_trace(
        go.Scatter(
            x=anos,
            y=prod_obs,
            mode="lines+markers",
            name="Producción observada",
            line=dict(color="#006400", width=3),
            marker=dict(size=8),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[2016, 2017, 2018],
            y=[840, 840, 840],
            mode="lines+markers",
            name="Pronóstico SES (prueba)",
            line=dict(color="#1D3557", dash="dash"),
            marker=dict(symbol="square", size=8),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[2016, 2017, 2018],
            y=[839, 839, 838],
            mode="lines+markers",
            name="Pronóstico Holt (prueba)",
            line=dict(color="#F77F00", dash="dash"),
            marker=dict(symbol="triangle-up", size=9),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[2019, 2020, 2021],
            y=[838, 837, 837],
            mode="lines+markers",
            name="Holt 2019–2021 (ilustrativo)",
            line=dict(color="purple", dash="dot"),
            marker=dict(symbol="diamond", size=9),
        )
    )
    fig.update_layout(
        title="Figura 8 — Producción Total de Café por Año y Pronósticos Exploratorios (12 Periodos)",
        yaxis_title="Producción total (miles de t)",
        xaxis_title="Año",
        template="plotly_white",
        height=390,
    )
    return fig


# ==============================================================================
# 4. COMPONENTES DE DISEÑO (KPIs Y PESTAÑAS)
# ==============================================================================
def tarjeta_kpi(titulo, valor, subtitulo, icono, color_borde, enlace=None):
    contenido_sub = (
        html.A(
            subtitulo,
            href=enlace,
            target="_blank",
            className="text-primary fw-bold text-decoration-underline",
        )
        if enlace
        else html.Small(subtitulo, className="text-secondary")
    )
    return dbc.Card(
        dbc.CardBody(
            [
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                html.H6(
                                    [html.I(className=f"{icono} me-1"), titulo],
                                    className="text-muted text-uppercase mb-1",
                                    style={"fontSize": "0.78rem"},
                                ),
                                html.H3(valor, className="fw-bold mb-1", style={"color": color_borde}),
                                contenido_sub,
                            ],
                            width=9,
                        ),
                        dbc.Col(
                            [
                                html.Div(
                                    html.I(
                                        className=f"{icono} fa-2x",
                                        style={"color": color_borde},
                                    ),
                                    className="d-flex align-items-center justify-content-center h-100",
                                )
                            ],
                            width=3,
                        ),
                    ]
                )
            ]
        ),
        className="shadow-sm border-0 mb-3",
        style={"borderLeft": f"5px solid {color_borde}", "borderRadius": "10px"},
    )


ESTILO_TAB = {
    "color": "#FFFFFF",
    "fontWeight": "600",
    "fontSize": "0.85rem",
    "backgroundColor": "rgba(255, 255, 255, 0.10)",
    "borderRadius": "6px",
    "marginRight": "5px",
    "marginBottom": "5px",
    "padding": "6px 10px",
}
ESTILO_TAB_ACTIVA = {
    "color": "#1B4332",
    "fontWeight": "800",
    "fontSize": "0.85rem",
    "backgroundColor": DORADO_CAFE,
    "borderRadius": "6px",
    "marginRight": "5px",
    "marginBottom": "5px",
    "padding": "6px 10px",
}

etiqueta_fuente = (
    "Datos CSV Reales Depurados (eva_cafe_limpio.csv)"
    if USANDO_DATOS_REALES
    else "Vista Previa (Simulación Fiel)"
)

header = html.Div(
    [
        dbc.Container(
            [
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                html.Div(
                                    [
                                        html.I(
                                            className="fa-solid fa-mug-hot fa-2x me-3",
                                            style={"color": DORADO_CAFE},
                                        ),
                                        html.Div(
                                            [
                                                html.H4(
                                                    "Tablero Agropecuario EVA (2007–2018): Cultivo de Café en Colombia",
                                                    className="text-white fw-bold mb-0",
                                                ),
                                                html.Small(
                                                    f"Universidad del Valle • Probabilidad y Estadística • {etiqueta_fuente}",
                                                    className="text-white opacity-75",
                                                ),
                                            ]
                                        ),
                                    ],
                                    className="d-flex align-items-center py-3",
                                )
                            ],
                            width=9,
                        ),
                        dbc.Col(
                            [
                                html.Div(
                                    [
                                        dbc.Badge(
                                            [
                                                html.I(className="fa-solid fa-check-circle me-1"),
                                                f"n = {N_TOTAL:,} Registros Válidos",
                                            ],
                                            color="warning",
                                            text_color="dark",
                                            className="p-2 fs-6 shadow-sm",
                                        )
                                    ],
                                    className="d-flex justify-content-end align-items-center h-100",
                                )
                            ],
                            width=3,
                        ),
                    ]
                ),
                dbc.Tabs(
                    id="tabs-exposicion",
                    active_tab="slide-1",
                    className="border-0 pb-2",
                    children=[
                        dbc.Tab(label="🏠 1. Introducción", tab_id="slide-1", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="📊 2. Muestra y Variables", tab_id="slide-2", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="🧹 3. Met: Depuración", tab_id="slide-3", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="📐 4. Met: Indicadores", tab_id="slide-4", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="🔬 5. Met: Pruebas", tab_id="slide-5", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="📋 6. Res: Tabla Univariada", tab_id="slide-6", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="📈 7. Res: Fig. 1 (Log)", tab_id="slide-7", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="📦 8. Res: Fig. 2 (5 Deptos)", tab_id="slide-8", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="🔥 9. Res: Fig. 5 (Matrices)", tab_id="slide-9", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="🎯 10. Res: Fig. 3 (Dispersión)", tab_id="slide-10", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="🌱 11. Res: Fig. 4 (Sembrada)", tab_id="slide-11", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="🗺️ 12. Res: Fig. 6 (8 Deptos)", tab_id="slide-12", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="📊 13. Res: Fig. 7 (Niveles)", tab_id="slide-13", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="⏳ 14. Res: Fig. 8 (Serie)", tab_id="slide-14", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                        dbc.Tab(label="🏁 15. Conclusiones", tab_id="slide-15", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                    ],
                ),
            ],
            fluid=True,
        )
    ],
    style={
        "background": f"linear-gradient(135deg, {VERDE_OSCURO} 0%, {VERDE_MEDIO} 100%)",
        "boxShadow": "0 4px 12px rgba(0,0,0,0.2)",
    },
)

app.layout = html.Div(
    [header, dbc.Container(id="contenido-diapositiva", fluid=True, className="py-4 px-4")],
    style={"backgroundColor": FONDO_SUAVE, "minHeight": "100vh"},
)


# ==============================================================================
# 5. RENDERIZADO DE LAS 15 DIAPOSITIVAS
# ==============================================================================
@app.callback(Output("contenido-diapositiva", "children"), Input("tabs-exposicion", "active_tab"))
def render_slide(tab):
    if tab == "slide-1":
        return dbc.Row(
            [
                dbc.Col(
                    [
                        dbc.Card(
                            [
                                dbc.CardImg(
                                    src="https://images.unsplash.com/photo-1511537190424-bbbab87ac5eb?auto=format&fit=crop&w=900&q=80",
                                    top=True,
                                    style={"height": "220px", "objectFit": "cover"},
                                ),
                                dbc.CardBody(
                                    [
                                        html.H4(
                                            [
                                                html.I(className="fa-solid fa-seedling text-success me-2"),
                                                "Contexto y Objetivo del Proyecto",
                                            ],
                                            className="fw-bold",
                                        ),
                                        html.P(
                                            "Las Evaluaciones Agropecuarias Municipales (EVA), publicadas por el Ministerio de Agricultura (MADR) y la UPRA, consolidan la producción agrícola territorial en Colombia.",
                                            className="fs-6",
                                        ),
                                        dbc.Alert(
                                            [
                                                html.I(className="fa-solid fa-bullseye me-2"),
                                                html.Strong("Objetivo del Estudio: "),
                                                "Caracterizar la productividad y eficiencia del cultivo de café a nivel municipal (2007–2018), evaluando la homogeneidad entre departamentos, relaciones de escala y valores atípicos.",
                                            ],
                                            color="success",
                                        ),
                                    ]
                                ),
                            ],
                            className="shadow-sm border-0",
                        )
                    ],
                    width=7,
                ),
                dbc.Col(
                    [
                        tarjeta_kpi(
                            "Fuente Oficial",
                            "Datos Abiertos",
                            "datos.gov.co (MADR & UPRA — EVA 2007–2018)",
                            "fa-solid fa-database",
                            VERDE_MEDIO,
                            enlace="https://www.datos.gov.co/browse?q=Evaluaciones+Agropecuarias+Municipales+EVA",
                        ),
                        tarjeta_kpi(
                            "Horizonte Temporal",
                            "2007 – 2018",
                            "12 años de registros municipales de café",
                            "fa-solid fa-calendar-days",
                            CAFE_OSCURO,
                        ),
                        dbc.Card(
                            [
                                dbc.CardHeader(
                                    [
                                        html.I(className="fa-solid fa-user-graduate me-2"),
                                        "Equipo Investigador — Universidad del Valle",
                                    ],
                                    className="bg-dark text-white fw-bold",
                                ),
                                dbc.CardBody(
                                    [
                                        html.Ul(
                                            [
                                                html.Li([html.I(className="fa-solid fa-mug-saucer text-success me-2"), "Juan Diego Silva Ortega (Cód. 2437834)"]),
                                                html.Li([html.I(className="fa-solid fa-mug-saucer text-success me-2"), "Laura Sofía Tumal Contreras (Cód. 2540797-2725)"]),
                                                html.Li([html.I(className="fa-solid fa-mug-saucer text-success me-2"), "Valentina Salamanca Téllez (Cód. 2438435)"]),
                                                html.Li([html.I(className="fa-solid fa-mug-saucer text-success me-2"), "Nicolás Mosorongo (Cód. 2610121)"]),
                                                html.Li([html.I(className="fa-solid fa-mug-saucer text-success me-2"), "Santiago Fernández Guzmán (Cód. 2610133)"]),
                                            ],
                                            className="list-unstyled mb-2",
                                        ),
                                        html.Hr(),
                                        html.Small(
                                            [
                                                html.I(className="fa-solid fa-chalkboard-user me-1"),
                                                "Docente: Andrés Felipe Ochoa Muñoz • Periodo 2026-2",
                                            ],
                                            className="text-muted",
                                        ),
                                    ]
                                ),
                            ],
                            className="shadow-sm border-0",
                        ),
                    ],
                    width=5,
                ),
            ]
        )

    elif tab == "slide-2":
        return html.Div(
            [
                dbc.Row(
                    [
                        dbc.Col(tarjeta_kpi("Muestra Inicial", f"{N_INICIAL_CAFE:,}", "Registros de café filtrados", "fa-solid fa-layer-group", "#0D6EFD"), width=3),
                        dbc.Col(tarjeta_kpi("Muestra Depurada", f"{N_TOTAL:,}", f"Registros válidos ({N_TOTAL / N_INICIAL_CAFE:.2%})", "fa-solid fa-circle-check", VERDE_MEDIO), width=3),
                        dbc.Col(tarjeta_kpi("Base Rendimiento", f"{N_REND:,}", "Con Área Cosechada > 0 ha", "fa-solid fa-chart-line", CAFE_OSCURO), width=3),
                        dbc.Col(tarjeta_kpi("Variables", "17 Totales", "12 Cualitativas + 5 Cuantitativas", "fa-solid fa-table-columns", "#D97706"), width=3),
                    ]
                ),
                dbc.Row(
                    [
                        dbc.Col(
                            dbc.Card(
                                [
                                    dbc.CardHeader([html.I(className="fa-solid fa-ruler-combined me-2"), "Variables Cuantitativas (5)"], className="bg-success text-white fw-bold"),
                                    dbc.CardBody(
                                        [
                                            dbc.ListGroup(
                                                [
                                                    dbc.ListGroupItem([html.I(className="fa-solid fa-vector-square text-success me-2"), html.Strong("Área Sembrada (ha): "), "Continua, escala de razón."]),
                                                    dbc.ListGroupItem([html.I(className="fa-solid fa-wheat-awn text-success me-2"), html.Strong("Área Cosechada (ha): "), "Continua, escala de razón."]),
                                                    dbc.ListGroupItem([html.I(className="fa-solid fa-weight-hanging text-success me-2"), html.Strong("Producción (t): "), "Continua, café verde equivalente."]),
                                                    dbc.ListGroupItem([html.I(className="fa-solid fa-gauge-high text-success me-2"), html.Strong("Rendimiento (t/ha): "), "Continua (Producción ÷ Área Cosechada)."]),
                                                    dbc.ListGroupItem([html.I(className="fa-solid fa-calendar text-success me-2"), html.Strong("Año: "), "Discreta, escala de intervalo (2007–2018)."]),
                                                ],
                                                flush=True,
                                            )
                                        ]
                                    ),
                                ],
                                className="shadow-sm border-0",
                            ),
                            width=6,
                        ),
                        dbc.Col(
                            dbc.Card(
                                [
                                    dbc.CardHeader([html.I(className="fa-solid fa-tags me-2"), "Variables Cualitativas (12)"], className="text-white fw-bold", style={"backgroundColor": CAFE_OSCURO}),
                                    dbc.CardBody(
                                        [
                                            dbc.ListGroup(
                                                [
                                                    dbc.ListGroupItem([html.I(className="fa-solid fa-map-pin text-danger me-2"), html.Strong("Territoriales (4): "), "Cód. Dep., Departamento, Cód. Mun., Municipio (DIVIPOLA)."]),
                                                    dbc.ListGroupItem([html.I(className="fa-solid fa-leaf text-success me-2"), html.Strong("Taxonómicas (5): "), "Grupo, Subgrupo, Cultivo, Desagregación, Nombre Científico (100 % Coffea arabica)."]),
                                                    dbc.ListGroupItem([html.I(className="fa-solid fa-seedling text-warning me-2"), html.Strong("Agronómicas (2): "), "Ciclo (Permanente 100%), Estado Físico (Café verde 100%)."]),
                                                    dbc.ListGroupItem([html.I(className="fa-solid fa-clock text-primary me-2"), html.Strong("Temporal Ordinal (1): "), "Periodo de consolidación."]),
                                                ],
                                                flush=True,
                                            )
                                        ]
                                    ),
                                ],
                                className="shadow-sm border-0",
                            ),
                            width=6,
                        ),
                    ]
                ),
            ]
        )

    elif tab == "slide-3":
        nac = AUDITORIA.get("nacional", {})
        nac_ini = nac.get("registros_iniciales", 206068)
        nac_lim = nac.get("registros_limpios", 205267)
        nac_desc = nac.get("registros_descartados", 801)
        desc_detalle = AUDITORIA.get("cafe", {}).get("descartados_detalle", [])
        if desc_detalle:
            df_desc_view = pd.DataFrame(desc_detalle)[
                ["DEPARTAMENTO", "MUNICIPIO", "AÑO", "Área Sembrada (ha)", "Área Cosechada (ha)", "Producción (t)", "MOTIVO_DESCARTADO"]
            ]
        else:
            df_desc_view = pd.DataFrame(
                [
                    {
                        "DEPARTAMENTO": "NORTE DE SANTANDER",
                        "MUNICIPIO": "PAMPLONA",
                        "AÑO": 2009,
                        "Área Sembrada (ha)": 0.0,
                        "Área Cosechada (ha)": 0.0,
                        "Producción (t)": 1.0,
                        "MOTIVO_DESCARTADO": "Producción > 0 con Área Cosechada = 0",
                    }
                ]
            )

        return html.Div(
            [
                dbc.Row(
                    [
                        dbc.Col(
                            dbc.Card(
                                [
                                    dbc.CardHeader([html.I(className="fa-solid fa-broom me-2"), "Tabla A1 — Corrección Crítica de Separadores Numéricos"], className="bg-warning text-dark fw-bold"),
                                    dbc.CardBody(
                                        [
                                            html.P(
                                                [
                                                    html.I(className="fa-solid fa-triangle-exclamation text-warning me-2"),
                                                    "En el archivo original EVA, el punto (.) separa miles y la coma (,) es decimal. Leerlo sin dtype=str truncaba áreas ≥ 1,000 ha y descartaba erróneamente 380 registros de café.",
                                                ]
                                            ),
                                            dbc.Table(
                                                [
                                                    html.Thead(html.Tr([html.Th("Indicador"), html.Th("Lectura Errónea"), html.Th("Versión Corregida")])),
                                                    html.Tbody(
                                                        [
                                                            html.Tr([html.Td("Base Nacional EVA"), html.Td(f"{nac_ini:,} → 203,653 (2,415 desc.)"), html.Td(html.Strong(f"{nac_ini:,} → {nac_lim:,} ({nac_desc:,} desc.)", className="text-success"))]),
                                                            html.Tr([html.Td("Registros Café"), html.Td("7,263 → 6,882 válidos (381 desc.)"), html.Td(html.Strong(f"{N_INICIAL_CAFE:,} → {N_TOTAL:,} válidos ({N_DESC_CAFE} desc.)", className="text-success"))]),
                                                            html.Tr([html.Td("Área Sembrada Máx."), html.Td("999.00 ha"), html.Td(html.Strong(f"{df_cafe['Area_Sembrada'].max():,.2f} ha", className="text-success"))]),
                                                            html.Tr([html.Td("Área Cosechada Máx."), html.Td("993.00 ha"), html.Td(html.Strong(f"{df_cafe['Area_Cosechada'].max():,.2f} ha", className="text-success"))]),
                                                            html.Tr([html.Td("Producción Máx."), html.Td("18,751.00 t (y 4,546,116 t global)"), html.Td(html.Strong(f"{df_cafe['Produccion'].max():,.2f} t", className="text-success"))]),
                                                            html.Tr([html.Td("r Área Sembrada – Prod."), html.Td("−0.304 (café) / 0.640 (global)"), html.Td(html.Strong(f"{df_cafe['Area_Sembrada'].corr(df_cafe['Produccion']):.3f}", className="text-success"))]),
                                                        ]
                                                    ),
                                                ],
                                                bordered=True,
                                                striped=True,
                                                size="sm",
                                            ),
                                        ]
                                    ),
                                ],
                                className="shadow-sm border-0 mb-3",
                            ),
                            width=7,
                        ),
                        dbc.Col(
                            dbc.Card(
                                [
                                    dbc.CardHeader([html.I(className="fa-solid fa-shield-halved me-2"), "Tablas 3 y 4 — Auditoría Lógica Agronómica"], className="bg-success text-white fw-bold"),
                                    dbc.CardBody(
                                        [
                                            dbc.Alert([html.I(className="fa-solid fa-check-double me-2"), html.Strong("Regla 1: "), "Área Cosechada > Área Sembrada → 0 registros de café descartados (65 en base nacional)."], color="light"),
                                            dbc.Alert([html.I(className="fa-solid fa-trash-can me-2"), html.Strong("Regla 2: "), f"Producción > 0 con Área Cosechada = 0 → {N_DESC_CAFE} registro descartado (0.01%)."], color="danger"),
                                            dbc.Alert(
                                                [
                                                    html.I(className="fa-solid fa-calculator me-2"),
                                                    html.Strong("Recálculo Rendimiento: "),
                                                    f"Producción ÷ Área Cosechada para Área Cosechada > 0 (n = {N_REND:,} válidos; 43 registros con cosecha 0 quedan en NaN sin sesgar con ceros).",
                                                ],
                                                color="info",
                                                className="mb-0",
                                            ),
                                        ]
                                    ),
                                ],
                                className="shadow-sm border-0 mb-3",
                            ),
                            width=5,
                        ),
                    ]
                ),
                dbc.Card(
                    [
                        dbc.CardHeader([html.I(className="fa-solid fa-clipboard-list me-2"), "Registro de Café Descartado en la Auditoría (data/processed/eva_cafe_descartados.csv)"], className="bg-dark text-white fw-bold"),
                        dbc.CardBody(
                            [
                                dbc.Table.from_dataframe(df_desc_view, striped=True, bordered=True, size="sm", responsive=True, className="mb-2"),
                                html.Small(
                                    [
                                        html.I(className="fa-solid fa-circle-info text-primary me-1"),
                                        "Nota metodológica: Todos los 7,263 registros originales de café tienen Departamento y Municipio identificados (0 nulos). Los 6 registros adicionales que traían un Rendimiento previo en el CSV original pero Área Cosechada = 0 (en Cundinamarca y Norte de Santander) se excluyen al recalcular Rendimiento sobre Área Cosechada > 0 (n = 7,219).",
                                    ],
                                    className="text-muted",
                                ),
                            ]
                        ),
                    ],
                    className="shadow-sm border-0",
                ),
            ]
        )

    elif tab == "slide-4":
        return dbc.Row(
            [
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader([html.I(className="fa-solid fa-square-root-variable me-2"), "Indicadores Estadísticos Seleccionados"], className="bg-primary text-white fw-bold"),
                            dbc.CardBody(
                                [
                                    html.H6([html.I(className="fa-solid fa-bullseye text-primary me-2"), "Tendencia Central y Dispersión"], className="fw-bold"),
                                    html.P("Por la fuerte asimetría positiva de las fincas cafeteras, se priorizó la Mediana y el Rango Intercuartílico (RIC = Q3 − Q1) junto con la Media y Desviación Estándar (DE)."),
                                    html.H6([html.I(className="fa-solid fa-chart-column text-primary me-2"), "Tipos de Gráficos Implementados"], className="fw-bold"),
                                    html.P("Histogramas y boxplots en escala logarítmica, diagramas de dispersión con recta OLS, mapas de calor de correlación, barras apiladas al 100% y series temporales."),
                                ]
                            ),
                        ],
                        className="shadow-sm border-0",
                    ),
                    width=6,
                ),
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader([html.I(className="fa-solid fa-laptop-code me-2"), "Entorno Computacional y Software"], className="bg-dark text-white fw-bold"),
                            dbc.CardBody(
                                [
                                    dbc.Row(
                                        [
                                            dbc.Col(dbc.Alert([html.I(className="fa-brands fa-python fa-3x mb-2"), html.H5("Python 3.x"), html.Small("pandas, numpy, plotly, dash")], color="info", className="text-center"), width=6),
                                            dbc.Col(dbc.Alert([html.I(className="fa-solid fa-r fa-3x mb-2"), html.H5("R / RStudio"), html.Small("Análisis exploratorio y boxplots departamentales")], color="secondary", className="text-center"), width=6),
                                        ]
                                    ),
                                    html.Small([html.I(className="fa-brands fa-github me-1"), "Pipeline reproducible en scripts/depurar_eva.py y repositorios de GitHub del equipo."], className="text-muted"),
                                ]
                            ),
                        ],
                        className="shadow-sm border-0",
                    ),
                    width=6,
                ),
            ]
        )

    elif tab == "slide-5":
        return dbc.Row(
            [
                dbc.Col(dbc.Card([dbc.CardBody([html.I(className="fa-solid fa-chart-line fa-2x text-success mb-2"), html.H5([html.I(className="fa-solid fa-1 me-1"), ". Dos Cuantitativas"], className="fw-bold"), html.P("Correlación lineal de Pearson (r) con IC 95% (transformación z de Fisher), R² y correlación por rangos de Spearman (ρ).")])], className="shadow-sm border-0 h-100"), width=3),
                dbc.Col(dbc.Card([dbc.CardBody([html.I(className="fa-solid fa-scale-unbalanced fa-2x text-primary mb-2"), html.H5([html.I(className="fa-solid fa-2 me-1"), ". Cuantitativa vs Grupo"], className="fw-bold"), html.P("Prueba de Levene (homocedasticidad) y contraste no paramétrico de Kruskal–Wallis (H) con tamaño del efecto ε².")])], className="shadow-sm border-0 h-100"), width=3),
                dbc.Col(dbc.Card([dbc.CardBody([html.I(className="fa-solid fa-table-cells fa-2x text-warning mb-2"), html.H5([html.I(className="fa-solid fa-3 me-1"), ". Dos Cualitativas"], className="fw-bold"), html.P("Tabla de contingencia Departamento × Nivel de Rendimiento (cuartiles), prueba Chi-cuadrado (χ²) y V de Cramér.")])], className="shadow-sm border-0 h-100"), width=3),
                dbc.Col(dbc.Card([dbc.CardBody([html.I(className="fa-solid fa-clock-rotate-left fa-2x text-danger mb-2"), html.H5([html.I(className="fa-solid fa-4 me-1"), ". Pronósticos"], className="fw-bold"), html.P("Suavización Exponencial Simple (SES) y Holt exploratorio (entrenamiento 2007–2015, prueba 2016–2018; 12 periodos < 30 exigidos).")])], className="shadow-sm border-0 h-100"), width=3),
            ]
        )

    elif tab == "slide-6":
        filas_t5 = []
        for col, etiqueta in [
            ("Area_Sembrada", "Área Sembrada (ha)"),
            ("Area_Cosechada", "Área Cosechada (ha)"),
            ("Produccion", "Producción (t)"),
            ("Rendimiento", "Rendimiento (t/ha)*"),
        ]:
            s = df_cafe[col].dropna()
            q1, q3 = float(s.quantile(0.25)), float(s.quantile(0.75))
            filas_t5.append(
                {
                    "Variable": etiqueta,
                    "n": f"{len(s):,}",
                    "Mínimo": f"{s.min():,.2f}",
                    "Máximo": f"{s.max():,.2f}",
                    "Promedio": f"{s.mean():,.2f}",
                    "Mediana": f"{s.median():,.2f}",
                    "RIC": f"{q3 - q1:,.2f}",
                    "DE": f"{s.std(ddof=1):,.2f}",
                }
            )
        df_t5 = pd.DataFrame(filas_t5)
        return dbc.Card(
            [
                dbc.CardHeader([html.I(className="fa-solid fa-table me-2"), "Tabla 5 — Estadísticos Descriptivos Univariados (EVA Café 2007–2018)"], className="bg-success text-white fw-bold"),
                dbc.CardBody(
                    [
                        dbc.Table.from_dataframe(df_t5, striped=True, bordered=True, hover=True, responsive=True, className="text-center"),
                        dbc.Alert(
                            [
                                html.I(className="fa-solid fa-lightbulb me-2"),
                                f"Calculado en tiempo real sobre {N_TOTAL:,} registros limpios (*Rendimiento recalculado sobre {N_REND:,} registros con Área Cosechada > 0). Las variables de escala muestran asimetría positiva mientras el rendimiento se concentra alrededor de 0.93 t/ha (Q1 = 0.69; Q3 = 1.10).",
                            ],
                            color="warning",
                            className="mb-0",
                        ),
                    ]
                ),
            ],
            className="shadow-sm border-0",
        )

    elif tab == "slide-7":
        return dbc.Card(
            [
                dbc.CardHeader([html.I(className="fa-solid fa-chart-bar me-2"), "Análisis Exploratorio en Escala Logarítmica (Figura 1)"], className="bg-success text-white fw-bold"),
                dbc.CardBody(
                    [
                        dcc.Graph(figure=crear_figura_1(), config={"responsive": True}),
                        html.Small([html.I(className="fa-solid fa-circle-info text-primary me-1"), "Al aplicar escala logarítmica sobre los datos reales depurados (excluyendo ceros), las cuatro variables muestran distribuciones unimodales centradas en sus medianas (línea roja discontinua)."], className="text-muted"),
                    ]
                ),
            ],
            className="shadow-sm border-0",
        )

    elif tab == "slide-8":
        return dbc.Row(
            [
                dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=crear_figura_2()))], className="shadow-sm border-0"), width=8),
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader([html.I(className="fa-solid fa-magnifying-glass me-2"), "Lectura Exploratoria (5 Deptos)"], className="bg-dark text-white fw-bold"),
                            dbc.CardBody(
                                [
                                    html.P([html.I(className="fa-solid fa-trophy text-warning me-2"), html.Strong("Tendencia Central: "), "Antioquia lidera con mediana de 1.00 t/ha, seguido de Valle (0.88), Santander (0.86), Cundinamarca (0.85) y Boyacá (0.77 t/ha)."]),
                                    html.P([html.I(className="fa-solid fa-arrows-left-right text-info me-2"), html.Strong("Homogeneidad: "), "Santander muestra la mayor amplitud intercuartílica; Boyacá y Valle son más uniformes."]),
                                    html.P([html.I(className="fa-solid fa-triangle-exclamation text-danger me-2"), html.Strong("Atípicos: "), "Cundinamarca registra 11 valores extremos (4.28 a 10.76 t/ha) en 2008, sugerentes de error de digitación."]),
                                ]
                            ),
                        ],
                        className="shadow-sm border-0",
                    ),
                    width=4,
                ),
            ]
        )

    elif tab == "slide-9":
        pares = [
            ("Área Cosechada – Producción", df_cafe["Area_Cosechada"], df_cafe["Produccion"]),
            ("Área Sembrada – Producción", df_cafe["Area_Sembrada"], df_cafe["Produccion"]),
            ("Área Sembrada – Área Cosechada", df_cafe["Area_Sembrada"], df_cafe["Area_Cosechada"]),
            ("Área Cosechada – Rendimiento", df_rend["Area_Cosechada"], df_rend["Rendimiento"]),
        ]
        filas_t6 = []
        for nombre, s1, s2 in pares:
            r, lo, hi, r2, rho = _pearson_ci(s1, s2)
            filas_t6.append(
                {
                    "Par de variables": nombre,
                    "r (Pearson)": f"{r:.3f}",
                    "IC 95%": f"[{lo:.3f}, {hi:.3f}]",
                    "R²": f"{r2 * 100:.1f}%",
                    "ρ (Spearman)": f"{rho:.3f}",
                }
            )
        df_t6 = pd.DataFrame(filas_t6)
        return dbc.Row(
            [
                dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=crear_figura_5(), config={"responsive": True}))], className="shadow-sm border-0 mb-3"), lg=7, xs=12),
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader([html.I(className="fa-solid fa-table-list me-2"), "Tabla 6 — Coeficientes Exactos"], className="bg-success text-white fw-bold"),
                            dbc.CardBody(
                                [
                                    dbc.Table.from_dataframe(df_t6, striped=True, bordered=True, size="sm", responsive=True, className="align-middle text-nowrap", style={"fontSize": "0.84rem"}),
                                    dbc.Alert([html.I(className="fa-solid fa-link me-2"), "Colinealidad casi perfecta entre Área Sembrada y Cosechada (r = 0.987)."], color="warning", className="mb-0"),
                                ]
                            ),
                        ],
                        className="shadow-sm border-0 mb-3",
                    ),
                    lg=5,
                    xs=12,
                ),
            ]
        )

    elif tab == "slide-10":
        return dbc.Card(
            [
                dbc.CardHeader([html.I(className="fa-solid fa-braille me-2"), "Relación Funcional: Área Cosechada, Producción y Rendimiento (Figura 3)"], className="bg-success text-white fw-bold"),
                dbc.CardBody(
                    [
                        dcc.Graph(figure=crear_figura_3(), config={"responsive": True}),
                        html.Small([html.I(className="fa-solid fa-circle-info text-success me-1"), "El área cosechada explica el 90.2% de la variabilidad de la producción (r = 0.949; log-log r = 0.978), mientras el rendimiento es casi independiente de la escala (r = 0.154)."], className="text-muted"),
                    ]
                ),
            ],
            className="shadow-sm border-0",
        )

    elif tab == "slide-11":
        return dbc.Card(
            [
                dbc.CardHeader([html.I(className="fa-solid fa-seedling me-2"), "Relación Directa: Producción vs. Área Sembrada (Figura 4)"], className="bg-success text-white fw-bold"),
                dbc.CardBody(
                    [
                        dcc.Graph(figure=crear_figura_4()),
                        html.Small([html.I(className="fa-solid fa-check-circle text-success me-1"), "Se confirma una asociación lineal muy fuerte (r = 0.941, R² = 88.6%, p < .001) sobre los 7,262 registros reales depurados."], className="text-muted"),
                    ]
                ),
            ],
            className="shadow-sm border-0",
        )

    elif tab == "slide-12":
        orden = ["HUILA", "ANTIOQUIA", "NARIÑO", "TOLIMA", "VALLE DEL CAUCA", "SANTANDER", "CUNDINAMARCA", "BOYACÁ"]
        nombres_bonitos = {
            "HUILA": "Huila",
            "ANTIOQUIA": "Antioquia",
            "NARIÑO": "Nariño",
            "TOLIMA": "Tolima",
            "VALLE DEL CAUCA": "Valle del Cauca",
            "SANTANDER": "Santander",
            "CUNDINAMARCA": "Cundinamarca",
            "BOYACÁ": "Boyacá",
        }
        filas_t7 = []
        grupos = []
        for d in orden:
            s = df_rend[df_rend["Departamento"] == d]["Rendimiento"].dropna()
            grupos.append(s.values)
            filas_t7.append(
                {
                    "Depto": nombres_bonitos[d],
                    "n": f"{len(s):,}",
                    "Mediana": f"{s.median():.2f}",
                    "RIC": f"{s.quantile(0.75) - s.quantile(0.25):.2f}",
                    "Máx": f"{s.max():.2f}",
                }
            )
        h_val, eps2, _ = _kruskal_wallis_y_levene(grupos)
        df_t7 = pd.DataFrame(filas_t7)
        return dbc.Row(
            [
                dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=crear_figura_6()))], className="shadow-sm border-0"), width=7),
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader([html.I(className="fa-solid fa-ranking-star me-2"), "Tabla 7 — Top 8 Departamentos"], className="bg-dark text-white fw-bold"),
                            dbc.CardBody(
                                [
                                    dbc.Table.from_dataframe(df_t7, striped=True, bordered=True, size="sm", responsive=True),
                                    dbc.Alert([html.I(className="fa-solid fa-scale-balanced me-2"), f"Kruskal-Wallis H(7) = {h_val:.2f}, p < .001 (ε² = {eps2:.3f}). Huila lidera en eficiencia y homogeneidad."], color="success", className="mb-0"),
                                ]
                            ),
                        ],
                        className="shadow-sm border-0",
                    ),
                    width=5,
                ),
            ]
        )

    elif tab == "slide-13":
        ct, pct, chi2, v_cramer, n_tot = _calcular_tabla_8()
        tot_col = ct.sum(axis=0)
        tot_pct = (tot_col / n_tot * 100).round(1)
        nombres = {
            "ANTIOQUIA": "Antioquia",
            "SANTANDER": "Santander",
            "CUNDINAMARCA": "Cundinamarca",
            "BOYACÁ": "Boyacá",
            "VALLE DEL CAUCA": "Valle del Cauca",
            "NARIÑO": "Nariño",
            "OTROS": "Otros",
        }
        filas_t8 = [
            {
                "Depto": nombres[idx],
                "% Bajo": f"{row['Bajo (≤ 0.69 t/ha)']:.1f}",
                "% Medio": f"{row['Medio (0.69–1.10 t/ha)']:.1f}",
                "% Alto": f"{row['Alto (> 1.10 t/ha)']:.1f}",
            }
            for idx, row in pct.iterrows()
        ]
        filas_t8.append(
            {
                "Depto": "Total",
                "% Bajo": f"{tot_pct['Bajo (≤ 0.69 t/ha)']:.1f}",
                "% Medio": f"{tot_pct['Medio (0.69–1.10 t/ha)']:.1f}",
                "% Alto": f"{tot_pct['Alto (> 1.10 t/ha)']:.1f}",
            }
        )
        df_t8 = pd.DataFrame(filas_t8)
        return dbc.Row(
            [
                dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=crear_figura_7()))], className="shadow-sm border-0"), width=7),
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader([html.I(className="fa-solid fa-percent me-2"), "Tabla 8 — Contingencia (%)"], className="bg-success text-white fw-bold"),
                            dbc.CardBody(
                                [
                                    dbc.Table.from_dataframe(df_t8, striped=True, bordered=True, size="sm", responsive=True),
                                    dbc.Alert([html.I(className="fa-solid fa-square-check me-2"), f"χ²(12, N = {n_tot:,}) = {chi2:.2f}, p < .001 (V = {v_cramer:.3f}). Boyacá concentra {pct.loc['BOYACÁ', 'Bajo (≤ 0.69 t/ha)']:.1f}% en nivel bajo."], color="info", className="mb-0"),
                                ]
                            ),
                        ],
                        className="shadow-sm border-0",
                    ),
                    width=5,
                ),
            ]
        )

    elif tab == "slide-14":
        df_t9 = pd.DataFrame(
            {
                "Método": ["Ingenuo (último valor)", "Suavización Exponencial (SES)", "Método de Holt (lineal)"],
                "Parámetros": ["—", "α = 0.92", "α = 0.92; β = 0.00"],
                "MAPE (2016–2018)": ["0.39 %", "1.56 %", "1.19 %"],
            }
        )
        return dbc.Row(
            [
                dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=crear_figura_8()))], className="shadow-sm border-0"), width=7),
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardHeader([html.I(className="fa-solid fa-chart-line me-2"), "Tabla 9 — Evaluación Pronósticos"], className="bg-dark text-white fw-bold"),
                            dbc.CardBody(
                                [
                                    dbc.Table.from_dataframe(df_t9, striped=True, bordered=True, size="sm", responsive=True),
                                    dbc.Alert([html.I(className="fa-solid fa-triangle-exclamation me-2"), "Con solo 12 periodos anuales (2007–2018), no se cumple el umbral mínimo de 30 periodos para Holt-Winters o redes GRU/LSTM; la proyección 2019–2021 (~837–838 mil t) es estrictamente ilustrativa."], color="warning", className="mb-0"),
                                ]
                            ),
                        ],
                        className="shadow-sm border-0",
                    ),
                    width=5,
                ),
            ]
        )

    elif tab == "slide-15":
        conclusiones = [
            ("fa-solid fa-check-double", VERDE_MEDIO, "1. Rigor en Limpieza de Datos", f"Corregir los separadores de miles/decimales con dtype=str (n = {N_TOTAL:,}) restableció las escalas reales (máx. 20,465 ha) y evitó descartar erróneamente 380 registros válidos de café."),
            ("fa-solid fa-up-right-and-down-left-from-center", "#0D6EFD", "2. Escala vs. Eficiencia", "El área sembrada y cosechada explican ~90% de la producción (colinealidad r = 0.987), pero el rendimiento por hectárea es prácticamente independiente del tamaño del cultivo (r = 0.154)."),
            ("fa-solid fa-map-location-dot", CAFE_OSCURO, "3. Brechas Territoriales", "Existen diferencias significativas entre departamentos (Kruskal-Wallis H(7) = 649.42, p < .001): Huila lidera en productividad (1.12 t/ha) y homogeneidad, mientras Cundinamarca registra 11 atípicos en 2008."),
            ("fa-solid fa-chart-pie", "#D97706", "4. Asociación Categórica", "El nivel de rendimiento depende del departamento (χ² = 293.49, p < .001, V = 0.143): Boyacá concentra 38.9% de registros bajos frente al liderazgo de Antioquia y Nariño."),
            ("fa-solid fa-clock-rotate-left", "#DC3545", "5. Restricción Temporal (12 Periodos)", "Al contar con solo 12 datos anuales (2007–2018), no se cumple el mínimo de 30 periodos para modelos estacionales o redes GRU/LSTM; Holt (MAPE = 1.19%) es estrictamente exploratorio."),
        ]
        return dbc.Row(
            [
                dbc.Col(
                    dbc.Card(
                        [
                            dbc.CardBody(
                                [
                                    html.H5([html.I(className=f"{icono} me-2", style={"color": color}), titulo], className="fw-bold"),
                                    html.P(texto, className="mb-0"),
                                ]
                            )
                        ],
                        className="shadow-sm border-0 mb-3",
                        style={"borderLeft": f"6px solid {color}"},
                    ),
                    width=6,
                )
                for icono, color, titulo, texto in conclusiones
            ]
        )


if __name__ == "__main__":
    app.run(debug=True)
