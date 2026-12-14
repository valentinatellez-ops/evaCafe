# evaCafe

Dashboard interactivo en Python (Dash + Plotly) sobre la productividad y eficiencia de los cultivos de **Café en Colombia (2007–2018)** a partir de las Evaluaciones Agropecuarias Municipales (EVA), publicado por el MADR y la UPRA. Proyecto de Probabilidad y Estadística de la Universidad del Valle, Facultad de Ingeniería.

## Estructura del proyecto

```text
evaCafe/
├── app.py                              # Dashboard interactivo Dash (alimentado por datos reales depurados)
├── requirements.txt                    # Dependencias de Python
├── README.md                           # Guía de instalación, depuración y ejecución
├── data/
│   ├── raw/
│   │   └── Evaluaciones_Agropecuarias_Municipales_EVA_20260915.csv
│   └── processed/
│       ├── EVA_limpio.csv              # Base nacional EVA depurada (205,267 registros)
│       ├── eva_cafe_limpio.csv         # Subconjunto limpio de café (7,262 registros)
│       ├── eva_cafe_descartados.csv    # Registro de café descartado en auditoría (1 registro)
│       └── eva_auditoria_resumen.json  # Balance cuantitativo de la depuración
├── scripts/
│   └── depurar_eva.py                  # Pipeline de depuración corregido (lectura con dtype=str)
└── docs/
    └── Informe_Taller_correcion_APA7 (1).docx
```

## Cómo levantar el dashboard

### 1. Clonar o ubicarse en el repositorio

```powershell
cd evaCafe
```

### 2. Activar el entorno virtual (o crearlo si no existe)

En Windows (PowerShell):

```powershell
# Si ya existe .venv:
.\.venv\Scripts\Activate.ps1

# Si necesitas crearlo desde cero:
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

En Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. (Opcional) Re-ejecutar la depuración de datos

Los archivos limpios ya se encuentran generados en `data/processed/`. Si deseas regenerarlos desde el CSV crudo (`data/raw/`):

```powershell
python scripts/depurar_eva.py
```

Este script lee el CSV original como texto (`dtype=str`) para interpretar correctamente el punto (`.`) como separador de miles y la coma (`,`) como decimal, aplica las reglas de consistencia agronómica y recalcula el rendimiento (`Producción ÷ Área Cosechada`) sobre los registros con `Área Cosechada > 0` (`n = 7,219`).

### 4. Iniciar el dashboard

```powershell
python app.py
```

Luego abre tu navegador en:

```text
http://127.0.0.1:8050/
```

En el encabezado del tablero verás la confirmación **`Datos CSV Reales Depurados (eva_cafe_limpio.csv)`** y **`n = 7,262 Registros Válidos`**.
