"""Pipeline de limpieza y auditoría de Evaluaciones Agropecuarias Municipales (EVA).

Corrige la lectura de separadores numéricos ('.' miles, ',' decimal) leyendo el CSV
crudo como texto (dtype=str), valida consistencia agronómica, recalcula rendimiento
para áreas cosechadas positivas y exporta las bases depuradas en data/processed/.
"""

import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_CSV = ROOT_DIR / "data" / "raw" / "Evaluaciones_Agropecuarias_Municipales_EVA_20260915.csv"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"


def limpiar_numero_es(val) -> float:
    """Convierte cadenas con formato numérico español ('.' miles, ',' decimal) a float."""
    if pd.isna(val):
        return np.nan
    s = str(val).strip()
    if s == "" or s.upper() in {"NAN", "NONE"}:
        return np.nan
    try:
        return float(s.replace(".", "").replace(",", "."))
    except ValueError:
        return np.nan


def limpiar_codigo_dane(val, width: int) -> str:
    """Formatea códigos DANE (departamento/municipio) eliminando puntos de miles."""
    if pd.isna(val):
        return ""
    s = str(val).strip().replace(".", "")
    if s == "" or s.upper() in {"NAN", "NONE"}:
        return ""
    try:
        return f"{int(float(s.replace(',', '.'))):0{width}d}"
    except ValueError:
        return s.zfill(width)


def estandarizar_columnas(columns) -> list[str]:
    """Normaliza los nombres de columnas del archivo oficial EVA."""
    cols_clean = []
    for col in columns:
        c = " ".join(col.split())
        if "DEP" in c and "C" in c and "MUN" not in c:
            c = "COD_DEP"
        elif "MUN" in c and "C" in c and "DEPARTAMENTO" not in c and "MUNICIPIO" not in c:
            c = "COD_MUN"
        elif "A" in c and "O" in c and len(c) <= 4:
            c = "AÑO"
        elif "Producc" in c:
            c = "Producción (t)"
        elif "DESAGREGAC" in c:
            c = "DESAGREGACION_REGIONAL"
        elif "rea Sembrada" in c:
            c = "Área Sembrada (ha)"
        elif "rea Cosechada" in c:
            c = "Área Cosechada (ha)"
        elif "Rendimiento" in c:
            c = "Rendimiento (t/ha)"
        elif "NOMBRE" in c and "CIENTIFICO" in c:
            c = "NOMBRE CIENTIFICO"
        cols_clean.append(c)
    return cols_clean


def etiquetar_descartados(df_desc: pd.DataFrame) -> pd.DataFrame:
    """Agrega la columna MOTIVO_DESCARTADO según las reglas de auditoría lógica."""
    inc1 = df_desc["Área Cosechada (ha)"] > df_desc["Área Sembrada (ha)"]
    inc2 = (df_desc["Producción (t)"] > 0) & (df_desc["Área Cosechada (ha)"] == 0)
    df_desc = df_desc.copy()
    df_desc["MOTIVO_DESCARTADO"] = np.select(
        [inc1 & inc2, inc1, inc2],
        [
            "Área Cosechada > Área Sembrada Y Producción > 0 con Área Cosechada = 0",
            "Área Cosechada > Área Sembrada",
            "Producción > 0 con Área Cosechada = 0",
        ],
        default="Otra Inconsistencia",
    )
    return df_desc


def depurar_eva() -> dict:
    """Ejecuta la depuración completa de EVA y genera los archivos limpios."""
    if not RAW_CSV.exists():
        raise FileNotFoundError(f"No se encontró el CSV crudo en: {RAW_CSV}")

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # Lectura estricta como texto para evitar truncamiento de miles con punto (ej. '1.264' -> 1.264)
    df = pd.read_csv(RAW_CSV, dtype=str, low_memory=False)
    df.columns = estandarizar_columnas(df.columns)

    # Conversión de tipos numéricos y códigos DANE
    df["AÑO"] = df["AÑO"].apply(lambda x: int(str(x).replace(".", "").strip()))
    for col in ["Área Sembrada (ha)", "Área Cosechada (ha)", "Producción (t)", "Rendimiento (t/ha)"]:
        df[col] = df[col].apply(limpiar_numero_es)

    df["COD_DEP"] = df["COD_DEP"].apply(lambda x: limpiar_codigo_dane(x, 2))
    df["COD_MUN"] = df["COD_MUN"].apply(lambda x: limpiar_codigo_dane(x, 5))

    # Estandarización de texto
    text_cols = [
        "DEPARTAMENTO",
        "MUNICIPIO",
        "GRUPO DE CULTIVO",
        "SUBGRUPO DE CULTIVO",
        "CULTIVO",
        "DESAGREGACION_REGIONAL",
        "PERIODO",
        "ESTADO FISICO PRODUCCION",
        "NOMBRE CIENTIFICO",
        "CICLO DE CULTIVO",
    ]
    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.upper()
            df[col] = df[col].replace({"NAN": np.nan, "NONE": np.nan, "": np.nan})

    # Imputación categórica de NOMBRE CIENTIFICO (aplica a otros cultivos; en café es 0 nulos)
    cultivo_map = (
        df.dropna(subset=["NOMBRE CIENTIFICO"])
        .drop_duplicates(subset=["CULTIVO"])
        .set_index("CULTIVO")["NOMBRE CIENTIFICO"]
        .to_dict()
    )
    df["NOMBRE CIENTIFICO"] = (
        df["NOMBRE CIENTIFICO"].fillna(df["CULTIVO"].map(cultivo_map)).fillna("NO REGISTRADO")
    )

    # Reglas de inconsistencia lógica agronómica
    filas_iniciales = len(df)
    cond_cosecha_valida = df["Área Cosechada (ha)"] <= df["Área Sembrada (ha)"]
    cond_prod_valida = ~((df["Producción (t)"] > 0) & (df["Área Cosechada (ha)"] == 0))

    df_limpio = df[cond_cosecha_valida & cond_prod_valida].copy()
    df_descartados = etiquetar_descartados(df[~cond_cosecha_valida | ~cond_prod_valida])

    # Recálculo exacto de rendimiento cuando Área Cosechada > 0 (NaN si Área Cosechada == 0)
    df_limpio["Rendimiento_Original (t/ha)"] = df_limpio["Rendimiento (t/ha)"]
    mask_pos = df_limpio["Área Cosechada (ha)"] > 0
    df_limpio["Rendimiento (t/ha)"] = np.where(
        mask_pos,
        df_limpio["Producción (t)"] / df_limpio["Área Cosechada (ha)"],
        np.nan,
    )

    # Subconjunto específico de Café (EVA 2007-2018)
    mask_cafe_raw = df["CULTIVO"] == "CAFE"
    df_cafe_raw = df[mask_cafe_raw]
    df_cafe_limpio = df_limpio[df_limpio["CULTIVO"] == "CAFE"].copy()
    df_cafe_descartados = df_descartados[df_descartados["CULTIVO"] == "CAFE"].copy()

    # Guardar archivos procesados
    eva_limpio_path = PROCESSED_DIR / "EVA_limpio.csv"
    cafe_limpio_path = PROCESSED_DIR / "eva_cafe_limpio.csv"
    cafe_desc_path = PROCESSED_DIR / "eva_cafe_descartados.csv"
    auditoria_path = PROCESSED_DIR / "eva_auditoria_resumen.json"

    df_limpio.to_csv(eva_limpio_path, index=False, encoding="utf-8-sig")
    df_cafe_limpio.to_csv(cafe_limpio_path, index=False, encoding="utf-8-sig")
    df_cafe_descartados.to_csv(cafe_desc_path, index=False, encoding="utf-8-sig")

    resumen = {
        "nacional": {
            "registros_iniciales": int(filas_iniciales),
            "registros_limpios": int(len(df_limpio)),
            "registros_descartados": int(len(df_descartados)),
            "descartados_por_motivo": {
                k: int(v) for k, v in df_descartados["MOTIVO_DESCARTADO"].value_counts().items()
            },
        },
        "cafe": {
            "registros_iniciales": int(len(df_cafe_raw)),
            "registros_limpios": int(len(df_cafe_limpio)),
            "registros_descartados": int(len(df_cafe_descartados)),
            "registros_area_cosechada_pos": int((df_cafe_limpio["Área Cosechada (ha)"] > 0).sum()),
            "registros_rendimiento_orig_no_nulo": int(
                df_cafe_limpio["Rendimiento_Original (t/ha)"].notna().sum()
            ),
            "descartados_por_motivo": {
                k: int(v) for k, v in df_cafe_descartados["MOTIVO_DESCARTADO"].value_counts().items()
            },
            "descartados_detalle": df_cafe_descartados[
                [
                    "DEPARTAMENTO",
                    "MUNICIPIO",
                    "AÑO",
                    "Área Sembrada (ha)",
                    "Área Cosechada (ha)",
                    "Producción (t)",
                    "MOTIVO_DESCARTADO",
                ]
            ].to_dict(orient="records"),
        },
    }

    with open(auditoria_path, "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)

    print("=" * 80)
    print("        INFORME DE DEPURACIÓN CORREGIDA — EVA NACIONAL Y CAFÉ")
    print("=" * 80)
    print(f"Nacional: {resumen['nacional']['registros_iniciales']:,} iniciales -> "
          f"{resumen['nacional']['registros_limpios']:,} limpios "
          f"({resumen['nacional']['registros_descartados']:,} descartados)")
    print(f"Café:     {resumen['cafe']['registros_iniciales']:,} iniciales -> "
          f"{resumen['cafe']['registros_limpios']:,} limpios "
          f"({resumen['cafe']['registros_descartados']:,} descartado)")
    print(f"Café con Área Cosechada > 0: {resumen['cafe']['registros_area_cosechada_pos']:,}")
    print(f"Archivos guardados en: {PROCESSED_DIR}")
    print("=" * 80)
    return resumen


if __name__ == "__main__":
    depurar_eva()
