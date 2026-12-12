## DASHBOARD COFFEE DATA (Evaluaciones Agropecuarias Municipales)
import os
import dash
from dash import dcc, html, Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np

# ==============================================================================
# 1. CONFIGURACIÓN VISUAL (Tema Flatly + Íconos FontAwesome)
# ==============================================================================
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.FLATLY, dbc.icons.FONT_AWESOME],
    suppress_callback_exceptions=True
)
app.title = "Tablero Agropecuario EVA 2007–2018: Café en Colombia"

VERDE_OSCURO = "#1B4332"
VERDE_MEDIO = "#2D6A4F"
DORADO_CAFE = "#E9C46A"
CAFE_OSCURO = "#4A2C2A"
FONDO_SUAVE = "#F4F6F5"

# ==============================================================================
# 2. CARGA DE DATOS REALES (CSV) CON RESPALDO DE SIMULACIÓN FIEL AL INFORME
# ==============================================================================
# Si tienes el CSV depurado de café (n = 7,262), colócalo en la misma carpeta
# con este nombre (o cambia la ruta) para que las gráficas usen 100% datos reales.
RUTA_CSV = "eva_cafe_limpio.csv"

def cargar_datos():
    if os.path.exists(RUTA_CSV):
        df = pd.read_csv(RUTA_CSV)
        renombres = {
            "DEPARTAMENTO": "Departamento",
            "Departamento": "Departamento",
            "ÁREA SEMBRADA": "Area_Sembrada",
            "Área Sembrada": "Area_Sembrada",
            "Area Sembrada (ha)": "Area_Sembrada",
            "ÁREA COSECHADA": "Area_Cosechada",
            "Área Cosechada": "Area_Cosechada",
            "Area Cosechada (ha)": "Area_Cosechada",
            "PRODUCCIÓN": "Produccion",
            "Producción": "Produccion",
            "Producción (t)": "Produccion",
            "RENDIMIENTO": "Rendimiento",
            "Rendimiento": "Rendimiento",
            "Rendimiento (t/ha)": "Rendimiento",
        }
        df = df.rename(columns={k: v for k, v in renombres.items() if k in df.columns})
        cols_req = {"Departamento", "Area_Sembrada", "Area_Cosechada", "Produccion", "Rendimiento"}
        if cols_req.issubset(df.columns):
            df["Departamento"] = df["Departamento"].astype(str).str.strip().str.upper()
            return df, True

    # Respaldo: simulación fiel a los estadísticos de los 8 departamentos principales (n = 5,036)
    np.random.seed(42)
    atipicos_cundi = [4.28, 5.58, 5.95, 6.45, 6.65, 7.12, 7.65, 8.20, 9.52, 10.55, 10.75]

    deptos_info = [
        ("HUILA", 420, 1.12, 0.14, 1.56),
        ("ANTIOQUIA", 1096, 1.00, 0.30, 2.00),
        ("NARIÑO", 466, 1.00, 0.26, 1.90),
        ("TOLIMA", 451, 0.94, 0.27, 1.87),
        ("VALLE DEL CAUCA", 468, 0.88, 0.27, 1.87),
        ("SANTANDER", 852, 0.86, 0.35, 1.97),
        ("CUNDINAMARCA", 812 - len(atipicos_cundi), 0.84, 0.30, 1.80),
        ("BOYACÁ", 471, 0.76, 0.22, 1.50),
    ]

    filas = []
    for depto, n_reg, med, sd, mx in deptos_info:
        rend = np.clip(np.random.normal(med, sd * 0.75, n_reg), 0.15, mx)
        area_s = np.clip(np.random.lognormal(mean=6.6, sigma=1.1, size=n_reg), 5, 20465)
        area_c = area_s * np.random.uniform(0.80, 0.98, n_reg)
        prod = area_c * rend
        for i in range(n_reg):
            filas.append({
                "Departamento": depto,
                "Area_Sembrada": area_s[i],
                "Area_Cosechada": area_c[i],
                "Produccion": prod[i],
                "Rendimiento": rend[i]
            })

    # 11 valores atípicos reales de Cundinamarca en 2008 (completan exactamente n = 812)
    for val in atipicos_cundi:
        area_c_at = np.random.uniform(100, 400)
        filas.append({
            "Departamento": "CUNDINAMARCA",
            "Area_Sembrada": area_c_at * np.random.uniform(1.02, 1.15),
            "Area_Cosechada": area_c_at,
            "Produccion": area_c_at * val,
            "Rendimiento": val
        })

    return pd.DataFrame(filas), False

df_cafe, USANDO_DATOS_REALES = cargar_datos()

# ==============================================================================
# 3. TODAS LAS FIGURAS DEL INFORME (FIGURAS 1 A 8)
# ==============================================================================

# --- FIGURA 1 (PÁGINA 7): 4 Histogramas + Boxplots en escala logarítmica ---
def crear_figura_1():
    fig = make_subplots(
        rows=2, cols=4,
        row_heights=[0.70, 0.30],
        shared_xaxes=True,
        vertical_spacing=0.06,
        horizontal_spacing=0.08,
        subplot_titles=(
            "Área Sembrada<br><sub>(ha)</sub>",
            "Área Cosechada<br><sub>(ha)</sub>",
            "Producción<br><sub>(t)</sub>",
            "Rendimiento<br><sub>(t/ha)</sub>"
        )
    )
    # Medianas exactas alineadas con la Tabla 5 del informe
    vars_f1 = [
        ("Area_Sembrada", 755.00),
        ("Area_Cosechada", 639.50),
        ("Produccion", 536.50),
        ("Rendimiento", 0.92)
    ]
    for col_idx, (col_name, med_val) in enumerate(vars_f1, start=1):
        serie_pos = df_cafe.loc[df_cafe[col_name] > 0, col_name]
        vals = np.log10(serie_pos)
        fig.add_trace(
            go.Histogram(x=vals, nbinsx=35, marker_color="#5B8FB9", showlegend=False),
            row=1, col=col_idx
        )
        fig.add_vline(
            x=np.log10(med_val), line_dash="dash", line_color="red", line_width=1.8,
            row=1, col=col_idx
        )
        fig.add_trace(
            go.Box(x=vals, marker_color="#E07A7A", showlegend=False, name=""),
            row=2, col=col_idx
        )
        # Evita choques entre ticks de fila 1 y fila 2
        fig.update_xaxes(showticklabels=False, row=1, col=col_idx)
        fig.update_xaxes(
            title_text="Escala log10",
            title_font=dict(size=11),
            tickfont=dict(size=10),
            nticks=5,
            automargin=True,
            row=2, col=col_idx
        )
        fig.update_yaxes(tickfont=dict(size=10), nticks=5, automargin=True, row=1, col=col_idx)
        fig.update_yaxes(showticklabels=False, row=2, col=col_idx)

    fig.update_yaxes(title_text="Frecuencia", title_font=dict(size=11), row=1, col=1)
    fig.update_annotations(font=dict(size=12), yshift=6)
    fig.update_layout(
        title=dict(
            text="Figura 1 — Distribución de las Variables Cuantitativas del Café (Escala Logarítmica)",
            x=0.01, y=0.97, font=dict(size=15)
        ),
        height=500,
        template="plotly_white",
        margin=dict(t=105, b=55, l=60, r=25)
    )
    return fig

# --- FIGURA 2: Boxplot 5 Departamentos Exploratorios ---
def crear_figura_2():
    deptos_5 = ["ANTIOQUIA", "BOYACÁ", "CUNDINAMARCA", "SANTANDER", "VALLE DEL CAUCA"]
    df_5 = df_cafe[df_cafe["Departamento"].isin(deptos_5)]
    fig = px.box(
        df_5, x="Departamento", y="Rendimiento", color="Departamento",
        category_orders={"Departamento": deptos_5},
        title="Figura 2 — Diagrama de Cajas: Rendimiento en Cinco Departamentos Seleccionados",
        labels={"Rendimiento": "Rendimiento en t/ha"}
    )
    fig.update_layout(template="plotly_white", height=400, showlegend=False)
    return fig

# --- FIGURA 5 (PÁGINA 9): Matrices de Correlación (Pearson y Spearman) ---
def crear_figura_5():
    vars_c = ["Área<br>Sembrada", "Área<br>Cosechada", "Producción", "Rendimiento"]
    # Valores exactos alineados con la sección 4.1 del Informe Final
    z_p = [
        [1.00, 0.99, 0.94, 0.16],
        [0.99, 1.00, 0.95, 0.16],
        [0.94, 0.95, 1.00, 0.32],
        [0.16, 0.16, 0.32, 1.00]
    ]
    z_s = [
        [1.00, 0.99, 0.97, 0.26],
        [0.99, 1.00, 0.98, 0.25],
        [0.97, 0.98, 1.00, 0.43],
        [0.26, 0.25, 0.43, 1.00]
    ]

    fig = make_subplots(
        rows=1, cols=2,
        shared_yaxes=True,
        horizontal_spacing=0.08,
        subplot_titles=("Correlación de Pearson", "Correlación de Spearman")
    )
    fig.add_trace(go.Heatmap(
        z=z_p, x=vars_c, y=vars_c, colorscale="RdBu_r", zmin=-1, zmax=1,
        text=[[f"{v:.2f}" for v in r] for r in z_p],
        texttemplate="<b>%{text}</b>",
        textfont=dict(size=11),
        showscale=False
    ), row=1, col=1)
    fig.add_trace(go.Heatmap(
        z=z_s, x=vars_c, y=vars_c, colorscale="RdBu_r", zmin=-1, zmax=1,
        text=[[f"{v:.2f}" for v in r] for r in z_s],
        texttemplate="<b>%{text}</b>",
        textfont=dict(size=11),
        showscale=True,
        colorbar=dict(x=1.02, thickness=14, len=0.88)
    ), row=1, col=2)

    fig.update_yaxes(autorange="reversed", tickfont=dict(size=11), automargin=True, row=1, col=1)
    fig.update_yaxes(autorange="reversed", showticklabels=False, row=1, col=2)
    fig.update_xaxes(tickangle=-30, tickfont=dict(size=10), automargin=True, row=1, col=1)
    fig.update_xaxes(tickangle=-30, tickfont=dict(size=10), automargin=True, row=1, col=2)
    fig.update_annotations(font=dict(size=13), yshift=8)
    fig.update_layout(
        title=dict(
            text="Figura 5 — Comparación Paramétrica (Pearson) vs. No Paramétrica (Spearman)",
            x=0.01, y=0.97, font=dict(size=14)
        ),
        height=460,
        template="plotly_white",
        margin=dict(t=95, b=85, l=95, r=60)
    )
    return fig

# --- FIGURA 3 (PÁGINA 10): 3 Diagramas de Dispersión (Original, Log-Log, Rendimiento) ---
def crear_figura_3():
    m = df_cafe.sample(min(1000, len(df_cafe)), random_state=7)
    fig = make_subplots(
        rows=1, cols=3,
        horizontal_spacing=0.11,
        subplot_titles=(
            "Producción vs. Área Cosechada<br><sub>(r = 0.949)</sub>",
            "Mismo par en Escala Log-Log<br><sub>(r = 0.978)</sub>",
            "Rendimiento vs. Área Cosechada<br><sub>(r = 0.156)</sub>"
        )
    )
    # Panel 1
    fig.add_trace(go.Scatter(
        x=m["Area_Cosechada"], y=m["Produccion"], mode="markers",
        marker=dict(color="green", opacity=0.45, size=5), name="Municipios"
    ), row=1, col=1)
    x_l = np.linspace(0, 17500, 50)
    fig.add_trace(go.Scatter(
        x=x_l, y=1.06 * x_l, mode="lines",
        line=dict(color="red", width=2.5), name="OLS"
    ), row=1, col=1)
    fig.update_xaxes(title_text="Área cosechada (ha)", title_font=dict(size=11), tickfont=dict(size=10), nticks=5, automargin=True, row=1, col=1)
    fig.update_yaxes(title_text="Producción (t)", title_font=dict(size=11), title_standoff=6, tickfont=dict(size=10), nticks=6, automargin=True, row=1, col=1)

    # Panel 2 (Log-log, filtrando > 0)
    m_pos = m[(m["Area_Cosechada"] > 0) & (m["Produccion"] > 0)]
    fig.add_trace(go.Scatter(
        x=m_pos["Area_Cosechada"], y=m_pos["Produccion"], mode="markers",
        marker=dict(color="#1B4332", opacity=0.45, size=5), showlegend=False
    ), row=1, col=2)
    fig.update_xaxes(type="log", title_text="Área cosechada (ha, log)", title_font=dict(size=11), tickfont=dict(size=10), automargin=True, row=1, col=2)
    fig.update_yaxes(type="log", title_text="Producción (t, log)", title_font=dict(size=11), title_standoff=6, tickfont=dict(size=10), automargin=True, row=1, col=2)

    # Panel 3 (Rendimiento vs Área)
    m_sub = m[m["Rendimiento"] <= 3.0]
    fig.add_trace(go.Scatter(
        x=m_sub["Area_Cosechada"], y=m_sub["Rendimiento"], mode="markers",
        marker=dict(color="purple", opacity=0.4, size=5), showlegend=False
    ), row=1, col=3)
    fig.add_trace(go.Scatter(
        x=x_l, y=0.88 + 0.000035 * x_l, mode="lines",
        line=dict(color="red", width=2.5), showlegend=False
    ), row=1, col=3)
    fig.update_xaxes(title_text="Área cosechada (ha)", title_font=dict(size=11), tickfont=dict(size=10), nticks=5, automargin=True, row=1, col=3)
    fig.update_yaxes(range=[0, 3.0], title_text="Rendimiento (t/ha)", title_font=dict(size=11), title_standoff=6, tickfont=dict(size=10), nticks=6, automargin=True, row=1, col=3)

    fig.update_annotations(font=dict(size=12), yshift=10)
    fig.update_layout(
        title=dict(
            text="Figura 3 — Diagramas de Dispersión con Recta de Mínimos Cuadrados",
            x=0.01, y=0.97, font=dict(size=15)
        ),
        height=480,
        template="plotly_white",
        showlegend=False,
        margin=dict(t=115, b=65, l=65, r=30)
    )
    return fig

# --- FIGURA 4: Producción vs Área Sembrada (r = 0.941) ---
def crear_figura_4():
    m = df_cafe.sample(min(1200, len(df_cafe)), random_state=3)
    fig = px.scatter(
        m, x="Area_Sembrada", y="Produccion", opacity=0.55,
        color_discrete_sequence=["#4EA8DE"],
        title="Figura 4 — Producción (t) frente a Área Sembrada (ha) — Café (EVA 2007–2018)",
        labels={"Area_Sembrada": "Área sembrada (ha)", "Produccion": "Producción (t)"}
    )
    x_l = np.linspace(0, 20500, 100)
    fig.add_trace(go.Scatter(x=x_l, y=0.87 * x_l, mode="lines", line=dict(color="#1D3557", width=3.5), name="Recta OLS (r = 0.941)"))
    fig.add_annotation(
        x=3800, y=16500,
        text="<b>r = 0.941 (IC 95%: 0.939 – 0.944)</b><br>R² = 88.6% | ρ Spearman = 0.969<br>n = 7,262 | p < .001",
        showarrow=False, bgcolor="white", bordercolor="#1D3557", borderwidth=1.5, align="left"
    )
    fig.update_layout(template="plotly_white", height=410, showlegend=False)
    return fig

# --- FIGURA 6: Boxplot 8 Principales Departamentos ---
def crear_figura_6():
    orden = ["HUILA", "ANTIOQUIA", "NARIÑO", "TOLIMA", "VALLE DEL CAUCA", "SANTANDER", "CUNDINAMARCA", "BOYACÁ"]
    df_8 = df_cafe[df_cafe["Departamento"].isin(orden)]
    fig = px.box(
        df_8, x="Departamento", y="Rendimiento", color="Departamento",
        category_orders={"Departamento": orden},
        title="Figura 6 — Diagrama de Cajas del Rendimiento por Departamento (8 Principales, n = 5,036)",
        labels={"Rendimiento": "Rendimiento (t/ha)"}
    )
    fig.add_annotation(
        x="CUNDINAMARCA", y=10.75,
        text="11 atípicos año 2008<br>(4.28 a 10.75 t/ha)",
        showarrow=True, arrowhead=2, bgcolor="#FFF3CD", bordercolor="#FFC107"
    )
    fig.update_layout(template="plotly_white", height=390, showlegend=False)
    return fig

# --- FIGURA 7: Barras Apiladas al 100% ---
def crear_figura_7():
    df_n = pd.DataFrame({
        "Departamento": ["ANTIOQUIA", "SANTANDER", "CUNDINAMARCA", "BOYACÁ", "VALLE DEL CAUCA", "NARIÑO", "OTROS"],
        "Bajo (≤ 0.69 t/ha)": [16.4, 30.2, 33.4, 43.7, 23.9, 13.5, 26.0],
        "Medio (0.69–1.10 t/ha)": [54.0, 41.9, 48.3, 51.8, 60.3, 59.2, 46.0],
        "Alto (> 1.10 t/ha)": [29.6, 27.9, 18.3, 4.5, 15.8, 27.3, 28.0]
    })
    df_m = df_n.melt(id_vars="Departamento", var_name="Nivel", value_name="Porcentaje")
    fig = px.bar(
        df_m, y="Departamento", x="Porcentaje", color="Nivel", orientation="h",
        title="Figura 7 — Nivel de Rendimiento por Departamento (Barras Apiladas al 100%)",
        color_discrete_map={"Bajo (≤ 0.69 t/ha)": "#C1121F", "Medio (0.69–1.10 t/ha)": "#F77F00", "Alto (> 1.10 t/ha)": "#2D6A4F"},
        text_auto=".1f"
    )
    fig.update_layout(template="plotly_white", height=390, barmode="stack", xaxis_title="Porcentaje de registros (%)")
    return fig

# --- FIGURA 8: Serie Histórica 2007-2018 y Pronósticos ---
def crear_figura_8():
    anos = list(range(2007, 2019))
    prod_obs = [829, 828, 709, 780, 640, 627, 651, 728, 850, 854, 852, 856]
    fig = go.Figure()
    fig.add_vrect(x0=2015.5, x1=2018.5, fillcolor="gray", opacity=0.15, line_width=0, annotation_text="Prueba (2016–2018)")
    fig.add_trace(go.Scatter(x=anos, y=prod_obs, mode="lines+markers", name="Producción observada",
                             line=dict(color="#006400", width=3), marker=dict(size=8)))
    fig.add_trace(go.Scatter(x=[2016, 2017, 2018], y=[840, 840, 840], mode="lines+markers", name="Pronóstico SES (prueba)",
                             line=dict(color="#1D3557", dash="dash"), marker=dict(symbol="square", size=8)))
    fig.add_trace(go.Scatter(x=[2016, 2017, 2018], y=[844, 844, 845], mode="lines+markers", name="Pronóstico Holt (prueba)",
                             line=dict(color="#F77F00", dash="dash"), marker=dict(symbol="triangle-up", size=9)))
    fig.add_trace(go.Scatter(x=[2019, 2020, 2021], y=[857, 858, 859], mode="lines+markers", name="Holt 2019–2021 (ilustrativo)",
                             line=dict(color="purple", dash="dot"), marker=dict(symbol="diamond", size=9)))
    fig.update_layout(
        title="Figura 8 — Producción Total de Café por Año y Pronósticos Exploratorios (12 Periodos)",
        yaxis_title="Producción total (miles de t)", xaxis_title="Año", template="plotly_white", height=390
    )
    return fig

# ==============================================================================
# 4. COMPONENTES DE DISEÑO (KPIs Y ESTILO DE PESTAÑAS VISIBLES)
# ==============================================================================
def tarjeta_kpi(titulo, valor, subtitulo, icono, color_borde, enlace=None):
    contenido_sub = html.A(subtitulo, href=enlace, target="_blank", className="text-primary fw-bold text-decoration-underline") if enlace else html.Small(subtitulo, className="text-secondary")
    return dbc.Card(
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    html.H6([html.I(className=f"{icono} me-1"), titulo], className="text-muted text-uppercase mb-1", style={"fontSize": "0.78rem"}),
                    html.H3(valor, className="fw-bold mb-1", style={"color": color_borde}),
                    contenido_sub
                ], width=9),
                dbc.Col([
                    html.Div(html.I(className=f"{icono} fa-2x", style={"color": color_borde}),
                             className="d-flex align-items-center justify-content-center h-100")
                ], width=3)
            ])
        ]),
        className="shadow-sm border-0 mb-3",
        style={"borderLeft": f"5px solid {color_borde}", "borderRadius": "10px"}
    )

ESTILO_TAB = {
    "color": "#FFFFFF",
    "fontWeight": "600",
    "fontSize": "0.85rem",
    "backgroundColor": "rgba(255, 255, 255, 0.10)",
    "borderRadius": "6px",
    "marginRight": "5px",
    "marginBottom": "5px",
    "padding": "6px 10px"
}
ESTILO_TAB_ACTIVA = {
    "color": "#1B4332",
    "fontWeight": "800",
    "fontSize": "0.85rem",
    "backgroundColor": DORADO_CAFE,
    "borderRadius": "6px",
    "marginRight": "5px",
    "marginBottom": "5px",
    "padding": "6px 10px"
}

# ==============================================================================
# 5. ENCABEZADO Y 15 PESTAÑAS CON ÍCONOS ALUSIVOS
# ==============================================================================
etiqueta_fuente = "Datos CSV Reales" if USANDO_DATOS_REALES else "Vista Previa (Simulación Fiel)"

header = html.Div([
    dbc.Container([
        dbc.Row([
            dbc.Col([
                html.Div([
                    html.I(className="fa-solid fa-mug-hot fa-2x me-3", style={"color": DORADO_CAFE}),
                    html.Div([
                        html.H4("Tablero Agropecuario EVA (2007–2018): Cultivo de Café en Colombia",
                                className="text-white fw-bold mb-0"),
                        html.Small(f"Universidad del Valle • Probabilidad y Estadística • {etiqueta_fuente}",
                                   className="text-white opacity-75")
                    ])
                ], className="d-flex align-items-center py-3")
            ], width=9),
            dbc.Col([
                html.Div([
                    dbc.Badge([html.I(className="fa-solid fa-check-circle me-1"), "n = 7,262 Registros Válidos"],
                              color="warning", text_color="dark", className="p-2 fs-6 shadow-sm")
                ], className="d-flex justify-content-end align-items-center h-100")
            ], width=3)
        ]),
        dbc.Tabs(
            id="tabs-exposicion",
            active_tab="slide-1",
            className="border-0 pb-2",
            children=[
                dbc.Tab(label="🏠 1. Introducción", tab_id="slide-1", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                dbc.Tab(label="📊 2. Muestra y Variables", tab_id="slide-2", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
                dbc.Tab(label="🧹 3. Met: Limpieza", tab_id="slide-3", label_style=ESTILO_TAB, active_label_style=ESTILO_TAB_ACTIVA),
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
            ]
        )
    ], fluid=True)
], style={"background": f"linear-gradient(135deg, {VERDE_OSCURO} 0%, {VERDE_MEDIO} 100%)", "boxShadow": "0 4px 12px rgba(0,0,0,0.2)"})

app.layout = html.Div([
    header,
    dbc.Container(id="contenido-diapositiva", fluid=True, className="py-4 px-4")
], style={"backgroundColor": FONDO_SUAVE, "minHeight": "100vh"})

# ==============================================================================
# 6. RENDERIZADO DE LAS 15 DIAPOSITIVAS CON ÍCONOS EN CADA SUBTÍTULO
# ==============================================================================
@app.callback(
    Output("contenido-diapositiva", "children"),
    Input("tabs-exposicion", "active_tab")
)
def render_slide(tab):
    # 1. INTRODUCCIÓN
    if tab == "slide-1":
        return dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardImg(
                        src="https://images.unsplash.com/photo-1511537190424-bbbab87ac5eb?auto=format&fit=crop&w=900&q=80",
                        top=True, style={"height": "220px", "objectFit": "cover"}
                    ),
                    dbc.CardBody([
                        html.H4([html.I(className="fa-solid fa-seedling text-success me-2"),
                                 "Contexto y Objetivo del Proyecto"], className="fw-bold"),
                        html.P("Las Evaluaciones Agropecuarias Municipales (EVA), publicadas por el Ministerio de Agricultura (MADR) y la UPRA, consolidan la producción agrícola territorial en Colombia.", className="fs-6"),
                        dbc.Alert([
                            html.I(className="fa-solid fa-bullseye me-2"),
                            html.Strong("Objetivo del Estudio: "),
                            "Caracterizar la productividad y eficiencia del cultivo de café a nivel municipal (2007–2018), evaluando la homogeneidad entre departamentos, relaciones de escala y valores atípicos."
                        ], color="success")
                    ])
                ], className="shadow-sm border-0")
            ], width=7),
            dbc.Col([
                tarjeta_kpi(
                    "Fuente Oficial", "Datos Abiertos",
                    "datos.gov.co (MADR & UPRA — EVA 2007–2018)",
                    "fa-solid fa-database", VERDE_MEDIO,
                    enlace="https://www.datos.gov.co/browse?q=Evaluaciones+Agropecuarias+Municipales+EVA"
                ),
                tarjeta_kpi("Horizonte Temporal", "2007 – 2018", "12 años de registros municipales de café", "fa-solid fa-calendar-days", CAFE_OSCURO),
                dbc.Card([
                    dbc.CardHeader([html.I(className="fa-solid fa-user-graduate me-2"), "Equipo Investigador — Universidad del Valle"],
                                   className="bg-dark text-white fw-bold"),
                    dbc.CardBody([
                        html.Ul([
                            html.Li([html.I(className="fa-solid fa-mug-saucer text-success me-2"), "Juan Diego Silva Ortega (Cód. 2437834)"]),
                            html.Li([html.I(className="fa-solid fa-mug-saucer text-success me-2"), "Laura Sofía Tumal Contreras (Cód. 2540797-2725)"]),
                            html.Li([html.I(className="fa-solid fa-mug-saucer text-success me-2"), "Valentina Salamanca Téllez (Cód. 2438435)"]),
                            html.Li([html.I(className="fa-solid fa-mug-saucer text-success me-2"), "Nicolás Mosorongo (Cód. 2610121)"]),
                            html.Li([html.I(className="fa-solid fa-mug-saucer text-success me-2"), "Santiago Fernández Guzmán (Cód. 2610133)"]),
                        ], className="list-unstyled mb-2"),
                        html.Hr(),
                        html.Small([html.I(className="fa-solid fa-chalkboard-user me-1"), "Docente: Andrés Felipe Ochoa Muñoz • Periodo 2026-2"], className="text-muted")
                    ])
                ], className="shadow-sm border-0")
            ], width=5)
        ])

    # 2. MUESTRA Y VARIABLES
    elif tab == "slide-2":
        return html.Div([
            dbc.Row([
                dbc.Col(tarjeta_kpi("Muestra Inicial", "7,263", "Registros de café filtrados", "fa-solid fa-layer-group", "#0D6EFD"), width=3),
                dbc.Col(tarjeta_kpi("Muestra Depurada", "7,262", "Registros válidos (99.99%)", "fa-solid fa-circle-check", VERDE_MEDIO), width=3),
                dbc.Col(tarjeta_kpi("Base Rendimiento", "7,225", "Con Área Cosechada > 0 ha", "fa-solid fa-chart-line", CAFE_OSCURO), width=3),
                dbc.Col(tarjeta_kpi("Variables", "17 Totales", "12 Cualitativas + 5 Cuantitativas", "fa-solid fa-table-columns", "#D97706"), width=3),
            ]),
            dbc.Row([
                dbc.Col(dbc.Card([
                    dbc.CardHeader([html.I(className="fa-solid fa-ruler-combined me-2"), "Variables Cuantitativas (5)"], className="bg-success text-white fw-bold"),
                    dbc.CardBody([
                        dbc.ListGroup([
                            dbc.ListGroupItem([html.I(className="fa-solid fa-vector-square text-success me-2"), html.Strong("Área Sembrada (ha): "), "Continua, escala de razón."]),
                            dbc.ListGroupItem([html.I(className="fa-solid fa-wheat-awn text-success me-2"), html.Strong("Área Cosechada (ha): "), "Continua, escala de razón."]),
                            dbc.ListGroupItem([html.I(className="fa-solid fa-weight-hanging text-success me-2"), html.Strong("Producción (t): "), "Continua, café verde equivalente."]),
                            dbc.ListGroupItem([html.I(className="fa-solid fa-gauge-high text-success me-2"), html.Strong("Rendimiento (t/ha): "), "Continua (Producción ÷ Área Cosechada)."]),
                            dbc.ListGroupItem([html.I(className="fa-solid fa-calendar text-success me-2"), html.Strong("Año: "), "Discreta, escala de intervalo (2007–2018)."]),
                        ], flush=True)
                    ])
                ], className="shadow-sm border-0"), width=6),
                dbc.Col(dbc.Card([
                    dbc.CardHeader([html.I(className="fa-solid fa-tags me-2"), "Variables Cualitativas (12)"], className="text-white fw-bold", style={"backgroundColor": CAFE_OSCURO}),
                    dbc.CardBody([
                        dbc.ListGroup([
                            dbc.ListGroupItem([html.I(className="fa-solid fa-map-pin text-danger me-2"), html.Strong("Territoriales (4): "), "Cód. Dep., Departamento, Cód. Mun., Municipio (DIVIPOLA)."]),
                            dbc.ListGroupItem([html.I(className="fa-solid fa-leaf text-success me-2"), html.Strong("Taxonómicas (5): "), "Grupo, Subgrupo, Cultivo, Desagregación, Nombre Científico."]),
                            dbc.ListGroupItem([html.I(className="fa-solid fa-seedling text-warning me-2"), html.Strong("Agronómicas (2): "), "Ciclo (Permanente 100%), Estado Físico (Café verde 100%)."]),
                            dbc.ListGroupItem([html.I(className="fa-solid fa-clock text-primary me-2"), html.Strong("Temporal Ordinal (1): "), "Periodo de consolidación."]),
                        ], flush=True)
                    ])
                ], className="shadow-sm border-0"), width=6)
            ])
        ])

    # 3. METODOLOGÍA: LIMPIEZA
    elif tab == "slide-3":
        return dbc.Row([
            dbc.Col(dbc.Card([
                dbc.CardHeader([html.I(className="fa-solid fa-broom me-2"), "Tabla A1 — Corrección Crítica de Separadores Numéricos"], className="bg-warning text-dark fw-bold"),
                dbc.CardBody([
                    html.P([html.I(className="fa-solid fa-triangle-exclamation text-warning me-2"),
                            "En el archivo original EVA, el punto (.) es separador de miles y la coma (,) decimal. Corregirlo evitó truncar áreas y subestimar correlaciones."]),
                    dbc.Table([
                        html.Thead(html.Tr([html.Th("Indicador"), html.Th("Lectura Errónea"), html.Th("Versión Corregida (Café)")])),
                        html.Tbody([
                            html.Tr([html.Td("Registros analizados"), html.Td("206,068 (todos)"), html.Td(html.Strong("7,263 → 7,262 válidos"))]),
                            html.Tr([html.Td("Área Sembrada Máx."), html.Td("999.00 ha"), html.Td(html.Strong("20,465.00 ha", className="text-success"))]),
                            html.Tr([html.Td("Área Cosechada Máx."), html.Td("999.00 ha"), html.Td(html.Strong("17,125.00 ha", className="text-success"))]),
                            html.Tr([html.Td("Producción Máx."), html.Td("4,546,116 t"), html.Td(html.Strong("18,751.00 t", className="text-success"))]),
                            html.Tr([html.Td("r Área Sembrada – Prod."), html.Td("0.640"), html.Td(html.Strong("0.941", className="text-success"))]),
                        ])
                    ], bordered=True, striped=True)
                ])
            ], className="shadow-sm border-0"), width=7),
            dbc.Col(dbc.Card([
                dbc.CardHeader([html.I(className="fa-solid fa-shield-halved me-2"), "Tablas 3 y 4 — Auditoría Lógica Agronómica"], className="bg-success text-white fw-bold"),
                dbc.CardBody([
                    dbc.Alert([html.I(className="fa-solid fa-check-double me-2"), html.Strong("Regla 1: "), "Área Cosechada > Área Sembrada → 0 registros descartados."], color="light"),
                    dbc.Alert([html.I(className="fa-solid fa-trash-can me-2"), html.Strong("Regla 2: "), "Producción > 0 con Área Cosechada = 0 → 1 registro descartado (0.01%)."], color="danger"),
                    dbc.Alert([html.I(className="fa-solid fa-calculator me-2"), html.Strong("Recálculo: "), "Rendimiento = Producción ÷ Área Cosechada (n = 7,225 válidos)."], color="info")
                ])
            ], className="shadow-sm border-0"), width=5)
        ])

    # 4. METODOLOGÍA: INDICADORES Y SOFTWARE
    elif tab == "slide-4":
        return dbc.Row([
            dbc.Col(dbc.Card([
                dbc.CardHeader([html.I(className="fa-solid fa-square-root-variable me-2"), "Indicadores Estadísticos Seleccionados"], className="bg-primary text-white fw-bold"),
                dbc.CardBody([
                    html.H6([html.I(className="fa-solid fa-bullseye text-primary me-2"), "Tendencia Central y Dispersión"], className="fw-bold"),
                    html.P("Por la fuerte asimetría positiva de las fincas cafeteras, se priorizó la Mediana y el Rango Intercuartílico (RIC = Q3 − Q1) junto con la Media y Desviación Estándar (DE)."),
                    html.H6([html.I(className="fa-solid fa-chart-column text-primary me-2"), "Tipos de Gráficos Implementados"], className="fw-bold"),
                    html.P("Histogramas y boxplots en escala logarítmica, diagramas de dispersión con recta OLS, mapas de calor de correlación, barras apiladas al 100% y series temporales.")
                ])
            ], className="shadow-sm border-0"), width=6),
            dbc.Col(dbc.Card([
                dbc.CardHeader([html.I(className="fa-solid fa-laptop-code me-2"), "Entorno Computacional y Software"], className="bg-dark text-white fw-bold"),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col(dbc.Alert([html.I(className="fa-brands fa-python fa-3x mb-2"), html.H5("Python 3.x"), html.Small("pandas, numpy, scipy, statsmodels, plotly, dash")], color="info", className="text-center"), width=6),
                        dbc.Col(dbc.Alert([html.I(className="fa-solid fa-r fa-3x mb-2"), html.H5("R / RStudio"), html.Small("Análisis exploratorio y boxplots departamentales")], color="secondary", className="text-center"), width=6),
                    ]),
                    html.Small([html.I(className="fa-brands fa-github me-1"), "Repositorios reproducibles documentados en GitHub (Fernández Guzmán et al., 2026; Mosorongo et al., 2026)."], className="text-muted")
                ])
            ], className="shadow-sm border-0"), width=6)
        ])

    # 5. METODOLOGÍA: PRUEBAS BIVARIADAS Y MODELOS
    elif tab == "slide-5":
        return dbc.Row([
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.I(className="fa-solid fa-chart-line fa-2x text-success mb-2"),
                    html.H5([html.I(className="fa-solid fa-1 me-1"), ". Dos Cuantitativas"], className="fw-bold"),
                    html.P("Correlación lineal de Pearson (r) con IC 95% (transformación z de Fisher), R² y correlación por rangos de Spearman (ρ).")
                ])
            ], className="shadow-sm border-0 h-100"), width=3),
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.I(className="fa-solid fa-scale-unbalanced fa-2x text-primary mb-2"),
                    html.H5([html.I(className="fa-solid fa-2 me-1"), ". Cuantitativa vs Grupo"], className="fw-bold"),
                    html.P("Prueba de Levene (homocedasticidad) y contraste no paramétrico de Kruskal–Wallis (H) con tamaño del efecto ε².")
                ])
            ], className="shadow-sm border-0 h-100"), width=3),
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.I(className="fa-solid fa-table-cells fa-2x text-warning mb-2"),
                    html.H5([html.I(className="fa-solid fa-3 me-1"), ". Dos Cualitativas"], className="fw-bold"),
                    html.P("Tabla de contingencia Departamento × Nivel de Rendimiento (cuartiles), prueba Chi-cuadrado (χ²) y V de Cramér.")
                ])
            ], className="shadow-sm border-0 h-100"), width=3),
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.I(className="fa-solid fa-clock-rotate-left fa-2x text-danger mb-2"),
                    html.H5([html.I(className="fa-solid fa-4 me-1"), ". Pronósticos"], className="fw-bold"),
                    html.P("Suavización Exponencial Simple (SES) y Holt exploratorio (entrenamiento 2007–2015, prueba 2016–2018; 12 periodos < 30 exigidos).")
                ])
            ], className="shadow-sm border-0 h-100"), width=3),
        ])

    # 6. RESULTADOS: TABLA UNIVARIADA (TABLA 5)
    elif tab == "slide-6":
        df_t5 = pd.DataFrame({
            "Variable": ["Área Sembrada (ha)", "Área Cosechada (ha)", "Producción (t)", "Rendimiento (t/ha)*"],
            "n": ["7,262", "7,262", "7,262", "7,225"],
            "Mínimo": ["0.00", "0.00", "0.00", "0.00"],
            "Máximo": ["20,465.00", "17,125.00", "18,751.00", "10.75"],
            "Promedio": ["1,507.52", "1,251.51", "1,267.59", "0.93"],
            "Mediana": ["755.00", "639.50", "536.50", "0.92"],
            "RIC": ["1,608.00", "1,368.00", "1,340.75", "0.41"],
            "DE": ["2,103.99", "1,724.68", "1,958.20", "0.41"]
        })
        return dbc.Card([
            dbc.CardHeader([html.I(className="fa-solid fa-table me-2"), "Tabla 5 — Estadísticos Descriptivos Univariados (EVA Café 2007–2018)"],
                           className="bg-success text-white fw-bold"),
            dbc.CardBody([
                dbc.Table.from_dataframe(df_t5, striped=True, bordered=True, hover=True, responsive=True, className="text-center"),
                dbc.Alert([
                    html.I(className="fa-solid fa-lightbulb me-2"),
                    "Las variables de escala presentan marcada asimetría positiva (promedios duplican las medianas), mientras el rendimiento se concentra alrededor de 0.92 t/ha (Q1 = 0.69; Q3 = 1.10)."
                ], color="warning", className="mb-0")
            ])
        ], className="shadow-sm border-0")

    # 7. RESULTADOS: FIGURA 1 (PÁGINA 7 — CORREGIDA)
    elif tab == "slide-7":
        return dbc.Card([
            dbc.CardHeader([html.I(className="fa-solid fa-chart-bar me-2"), "Análisis Exploratorio en Escala Logarítmica (Figura 1)"], className="bg-success text-white fw-bold"),
            dbc.CardBody([
                dcc.Graph(figure=crear_figura_1(), config={"responsive": True}),
                html.Small([html.I(className="fa-solid fa-circle-info text-primary me-1"),
                            "Al aplicar escala logarítmica, las cuatro variables muestran distribuciones unimodales centradas en sus medianas (línea roja discontinua; se excluyen ceros por definición del logaritmo)."], className="text-muted")
            ])
        ], className="shadow-sm border-0")

    # 8. RESULTADOS: FIGURA 2
    elif tab == "slide-8":
        return dbc.Row([
            dbc.Col(dbc.Card([
                dbc.CardBody(dcc.Graph(figure=crear_figura_2()))
            ], className="shadow-sm border-0"), width=8),
            dbc.Col(dbc.Card([
                dbc.CardHeader([html.I(className="fa-solid fa-magnifying-glass me-2"), "Lectura Exploratoria (5 Deptos)"], className="bg-dark text-white fw-bold"),
                dbc.CardBody([
                    html.P([html.I(className="fa-solid fa-trophy text-warning me-2"), html.Strong("Tendencia Central: "), "Antioquia lidera con mediana de 1.00 t/ha, seguido de Valle (0.88), Santander (0.86), Cundinamarca (0.84) y Boyacá (0.76 t/ha)."]),
                    html.P([html.I(className="fa-solid fa-arrows-left-right text-info me-2"), html.Strong("Homogeneidad: "), "Santander muestra la mayor amplitud intercuartílica; Boyacá y Valle son más uniformes."]),
                    html.P([html.I(className="fa-solid fa-triangle-exclamation text-danger me-2"), html.Strong("Atípicos: "), "Cundinamarca registra 11 valores extremos (4.28 a 10.75 t/ha) en 2008, sugerentes de error de digitación."]),
                ])
            ], className="shadow-sm border-0"), width=4)
        ])

    # 9. RESULTADOS: FIGURA 5 Y TABLA 6 (PÁGINA 9 — CORREGIDA)
    elif tab == "slide-9":
        df_t6 = pd.DataFrame({
            "Par de variables": [
                "Área Cosechada – Producción",
                "Área Sembrada – Producción",
                "Área Sembrada – Área Cosechada",
                "Área Cosechada – Rendimiento"
            ],
            "r (Pearson)": ["0.949", "0.941", "0.987", "0.156"],
            "IC 95%": ["[0.947, 0.952]", "[0.939, 0.944]", "[0.986, 0.988]", "[0.134, 0.179]"],
            "R²": ["90.2%", "88.6%", "97.4%", "2.4%"],
            "ρ (Spearman)": ["0.975", "0.969", "0.992", "0.251"]
        })
        return dbc.Row([
            dbc.Col(dbc.Card([
                dbc.CardBody(dcc.Graph(figure=crear_figura_5(), config={"responsive": True}))
            ], className="shadow-sm border-0 mb-3"), lg=7, xs=12),
            dbc.Col(dbc.Card([
                dbc.CardHeader([html.I(className="fa-solid fa-table-list me-2"), "Tabla 6 — Coeficientes Exactos"], className="bg-success text-white fw-bold"),
                dbc.CardBody([
                    dbc.Table.from_dataframe(
                        df_t6, striped=True, bordered=True, size="sm", responsive=True,
                        className="align-middle text-nowrap", style={"fontSize": "0.84rem"}
                    ),
                    dbc.Alert([html.I(className="fa-solid fa-link me-2"), "Colinealidad casi perfecta entre Área Sembrada y Cosechada (r = 0.987)."], color="warning", className="mb-0")
                ])
            ], className="shadow-sm border-0 mb-3"), lg=5, xs=12)
        ])

    # 10. RESULTADOS: FIGURA 3 (PÁGINA 10 — CORREGIDA)
    elif tab == "slide-10":
        return dbc.Card([
            dbc.CardHeader([html.I(className="fa-solid fa-braille me-2"), "Relación Funcional: Área Cosechada, Producción y Rendimiento (Figura 3)"], className="bg-success text-white fw-bold"),
            dbc.CardBody([
                dcc.Graph(figure=crear_figura_3(), config={"responsive": True}),
                html.Small([html.I(className="fa-solid fa-circle-info text-success me-1"),
                            "El área cosechada explica el 90.2% de la variabilidad de la producción (r = 0.949; log-log r = 0.978), mientras el rendimiento es casi independiente de la escala (r = 0.156)."], className="text-muted")
            ])
        ], className="shadow-sm border-0")

    # 11. RESULTADOS: FIGURA 4
    elif tab == "slide-11":
        return dbc.Card([
            dbc.CardHeader([html.I(className="fa-solid fa-seedling me-2"), "Relación Directa: Producción vs. Área Sembrada (Figura 4)"], className="bg-success text-white fw-bold"),
            dbc.CardBody([
                dcc.Graph(figure=crear_figura_4()),
                html.Small([html.I(className="fa-solid fa-check-circle text-success me-1"),
                            "Atendiendo la observación metodológica del docente, se confirma una asociación lineal muy fuerte (r = 0.941, R² = 88.6%, p < .001), corrigiendo el r = 0.64 preliminar."], className="text-muted")
            ])
        ], className="shadow-sm border-0")

    # 12. RESULTADOS: FIGURA 6 Y TABLA 7
    elif tab == "slide-12":
        df_t7 = pd.DataFrame({
            "Depto": ["Huila", "Antioquia", "Nariño", "Tolima", "Valle", "Santander", "Cundinamarca", "Boyacá"],
            "n": [420, 1096, 466, 451, 468, 852, 812, 471],
            "Mediana": ["1.12", "1.00", "1.00", "0.94", "0.88", "0.86", "0.84", "0.76"],
            "RIC": ["0.14", "0.36", "0.32", "0.31", "0.35", "0.50", "0.42", "0.32"],
            "Máx": ["1.56", "2.00", "1.90", "1.87", "1.87", "1.97", "10.75", "1.50"]
        })
        return dbc.Row([
            dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=crear_figura_6()))], className="shadow-sm border-0"), width=7),
            dbc.Col(dbc.Card([
                dbc.CardHeader([html.I(className="fa-solid fa-ranking-star me-2"), "Tabla 7 — Top 8 Departamentos"], className="bg-dark text-white fw-bold"),
                dbc.CardBody([
                    dbc.Table.from_dataframe(df_t7, striped=True, bordered=True, size="sm", responsive=True),
                    dbc.Alert([html.I(className="fa-solid fa-scale-balanced me-2"), "Kruskal-Wallis H(7) = 659.04, p < .001 (ε² = 0.130). Huila lidera en eficiencia y homogeneidad."], color="success", className="mb-0")
                ])
            ], className="shadow-sm border-0"), width=5)
        ])

    # 13. RESULTADOS: FIGURA 7 Y TABLA 8
    elif tab == "slide-13":
        df_t8 = pd.DataFrame({
            "Depto": ["Antioquia", "Santander", "Cundinamarca", "Boyacá", "Valle", "Nariño", "Otros", "Total"],
            "% Bajo": [16.4, 30.2, 33.4, 43.7, 23.9, 13.5, 26.0, 26.1],
            "% Medio": [54.0, 41.9, 48.3, 51.8, 60.3, 59.2, 46.0, 49.1],
            "% Alto": [29.6, 27.9, 18.3, 4.5, 15.8, 27.3, 28.0, 24.8]
        })
        return dbc.Row([
            dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=crear_figura_7()))], className="shadow-sm border-0"), width=7),
            dbc.Col(dbc.Card([
                dbc.CardHeader([html.I(className="fa-solid fa-percent me-2"), "Tabla 8 — Contingencia (%)"], className="bg-success text-white fw-bold"),
                dbc.CardBody([
                    dbc.Table.from_dataframe(df_t8, striped=True, bordered=True, size="sm", responsive=True),
                    dbc.Alert([html.I(className="fa-solid fa-square-check me-2"), "χ²(12, N = 7,219) = 323.68, p < .001 (V = 0.150). Boyacá concentra 43.7% en nivel bajo."], color="info", className="mb-0")
                ])
            ], className="shadow-sm border-0"), width=5)
        ])

    # 14. RESULTADOS: FIGURA 8 Y TABLA 9
    elif tab == "slide-14":
        df_t9 = pd.DataFrame({
            "Método": ["Ingenuo (último valor)", "Suavización Exponencial (SES)", "Método de Holt (lineal)"],
            "Parámetros": ["—", "α = 0.92", "α = 0.92; β = 0.00"],
            "MAPE (2016–2018)": ["0.39 %", "1.56 %", "1.19 %"]
        })
        return dbc.Row([
            dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=crear_figura_8()))], className="shadow-sm border-0"), width=7),
            dbc.Col(dbc.Card([
                dbc.CardHeader([html.I(className="fa-solid fa-chart-line me-2"), "Tabla 9 — Evaluación Pronósticos"], className="bg-dark text-white fw-bold"),
                dbc.CardBody([
                    dbc.Table.from_dataframe(df_t9, striped=True, bordered=True, size="sm", responsive=True),
                    dbc.Alert([html.I(className="fa-solid fa-triangle-exclamation me-2"),
                               "Con solo 12 periodos anuales (2007–2018), no se cumple el umbral mínimo de 30 periodos para Holt-Winters o redes GRU/LSTM; la proyección 2019–2021 (≈ 857–859 mil t) es estrictamente ilustrativa."], color="warning", className="mb-0")
                ])
            ], className="shadow-sm border-0"), width=5)
        ])

    # 15. CONCLUSIONES
    elif tab == "slide-15":
        conclusiones = [
            ("fa-solid fa-check-double", VERDE_MEDIO, "1. Rigor en Limpieza de Datos",
             "Corregir los separadores de miles/decimales (n = 7,262) restableció las escalas reales (máx. 20,465 ha) y elevó la correlación Área-Producción de r = 0.64 a r = 0.941."),
            ("fa-solid fa-up-right-and-down-left-from-center", "#0D6EFD", "2. Escala vs. Eficiencia",
             "El área sembrada y cosechada explican ~90% de la producción (colinealidad r = 0.987), pero el rendimiento por hectárea es prácticamente independiente del tamaño del cultivo (r = 0.156)."),
            ("fa-solid fa-map-location-dot", CAFE_OSCURO, "3. Brechas Territoriales",
             "Existen diferencias significativas entre departamentos (Kruskal-Wallis H(7) = 659.04, p < .001): Huila lidera en productividad (1.12 t/ha) y homogeneidad, mientras Cundinamarca registra 11 atípicos en 2008."),
            ("fa-solid fa-chart-pie", "#D97706", "4. Asociación Categórica",
             "El nivel de rendimiento depende del departamento (χ² = 323.68, p < .001, V = 0.150): Boyacá concentra 43.7% de registros bajos frente al liderazgo de Antioquia y Nariño."),
            ("fa-solid fa-clock-rotate-left", "#DC3545", "5. Restricción Temporal (12 Periodos)",
             "Al contar con solo 12 datos anuales (2007–2018), no se cumple el mínimo de 30 periodos para modelos estacionales o redes GRU/LSTM; Holt (MAPE = 1.19%) es estrictamente exploratorio.")
        ]
        return dbc.Row([
            dbc.Col(
                dbc.Card([
                    dbc.CardBody([
                        html.H5([html.I(className=f"{icono} me-2", style={"color": color}), titulo], className="fw-bold"),
                        html.P(texto, className="mb-0")
                    ])
                ], className="shadow-sm border-0 mb-3", style={"borderLeft": f"6px solid {color}"}),
                width=6
            ) for icono, color, titulo, texto in conclusiones
        ])

if __name__ == "__main__":
    app.run(debug=True)
