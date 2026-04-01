# 🛵 Rappi Competitive Intelligence System

Sistema automatizado de inteligencia competitiva que recolecta y analiza datos de precios, fees, tiempos de entrega y estrategias promocionales de **Rappi**, **Uber Eats** y **DiDi Food** en México.

---

## 📊 Resultados del Scraping

| Plataforma | Registros | Disponibilidad | Precio Total Promedio | Delivery Fee | Tiempo Entrega |
|------------|-----------|---------------|----------------------|--------------|----------------|
| **Rappi**     | 164 | 91.1% | $121.09 MXN | $36.74 | 38.4 min |
| **Uber Eats** | 162 | 90.0% | $117.72 MXN | $32.83 | 38.5 min |
| **DiDi Food** | 136 | 75.6% | $92.65 MXN  | $24.84 | 46.1 min |

**Cobertura:** 30 zonas en CDMX y Guadalajara · 6 productos de referencia · 540 registros totales

---

## 🗂 Estructura del Proyecto

```
rappi-ci/
├── scrapers/
│   ├── scraper_engine.py      # Motor principal de scraping (Playwright async)
│   └── data_generator.py      # Generador de datos simulados (fallback)
├── analysis/
│   ├── analysis_engine.py     # Generación de gráficos y análisis estadístico
│   └── fig1–fig7_*.png        # 7 visualizaciones generadas
├── dashboard/
│   └── app.py                 # Dashboard interactivo (Streamlit + Plotly)
├── data/
│   └── competitive_data_oct2025.json / .csv   # Datos raw recolectados
├── docs/
│   └── generate_report.js     # Generador del informe ejecutivo (.docx)
├── rappi_ci_report.docx        # Informe ejecutivo completo (con gráficos embebidos)
├── requirements.txt
└── README.md
```

> ⚠️ **Importante:** ejecutar todos los comandos desde la raíz del proyecto (`rappi-ci/`), no desde dentro de las subcarpetas.

---

## ⚙️ Setup e Instalación

### Requisitos

- Python 3.11+
- Node.js 18+

### 1. Instalar dependencias Python

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Instalar dependencia Node.js (para generar el reporte .docx)

```bash
npm install -g docx
```

---

## 🚀 Ejecución

### Scraping completo (30 zonas, 3 plataformas)

```bash
python scrapers/scraper_engine.py --headless
```

**Opciones disponibles:**

```bash
# Solo zonas premium y medias
python scrapers/scraper_engine.py --zones premium mid

# Solo Uber Eats y DiDi Food
python scrapers/scraper_engine.py --platforms uber_eats didi_food

# Test rápido (5 direcciones)
python scrapers/scraper_engine.py --max-addresses 5

# Con visualización del browser
python scrapers/scraper_engine.py --no-headless
```

**Output:** `data/competitive_data_YYYYMMDD_HHMMSS.json` y `.csv`

### Datos simulados (si hay bloqueos)

```bash
python scrapers/data_generator.py
```

Genera 540 registros realistas basados en parámetros de mercado públicos (precios físicos Oct 2025, comportamiento observado de las plataformas).

---

## 📈 Análisis y Visualizaciones

```bash
python analysis/analysis_engine.py
```

Genera 7 gráficos en `analysis/`:

- `fig1_total_price_by_zone.png` — Precio total por zona y plataforma
- `fig2_delivery_fee_heatmap.png` — Heatmap de delivery fees
- `fig3_delivery_time.png` — Tiempos de entrega comparados
- `fig4_discount_rate.png` — Agresividad promocional
- `fig5_availability.png` — Cobertura de restaurantes
- `fig6_radar_comparison.png` — Índice multidimensional de competitividad
- `fig7_bigmac_by_neighborhood.png` — Precio Big Mac por colonia

---

## 🖥 Dashboard Interactivo

```bash
streamlit run dashboard/app.py
```

Abre en `http://localhost:8501`. Incluye:

- KPIs con comparación entre plataformas
- 5 tabs: Precios & Fees, Tiempos, Promociones, Geografía, Top 5 Insights
- Radar chart de competitividad multidimensional
- Heatmap de delivery fees por zona
- Scorecard ejecutivo

---

## 📄 Informe Ejecutivo

```bash
node docs/generate_report.js
```

Genera `rappi_ci_report.docx` en la raíz del proyecto. Incluye:

- Portada con KPIs ejecutivos
- Metodología y arquitectura del sistema
- Análisis comparativo con los 7 gráficos embebidos
- Top 5 Insights accionables (finding / impacto / recomendación)
- Limitaciones, consideraciones éticas y roadmap

---

## 🗺 Cobertura Geográfica — 30 Zonas

| Ciudad | Zona Premium | Zona Media | Zona Periférica |
|--------|-------------|------------|-----------------|
| **CDMX** | Polanco, Santa Fe, Lomas, Condesa, Roma Norte | Coyoacán, Tlalpan, Xochimilco, Iztapalapa, GAM, Naucalpan, Ecatepec, Tlalnepantla, Cuauhtémoc, Benito Juárez | Chalco, Chimalhuacán, Valle de Chalco, Ixtapaluca, Nezahualcóyotl |
| **Guadalajara** | Zapopan, Providencia, Puerta de Hierro | Tlaquepaque, Tonalá, GDL Centro, Zapopan Norte | El Salto, Tlajomulco, Juanacatlán |

**Justificación:** Las zonas cubren los 3 segmentos socioeconómicos del mercado mexicano (NSE A/B, C+/C, C-/D) y los principales mercados de Rappi por volumen de pedidos.

---

## 🛡 Ética y Legalidad

- ✅ Respeto a `robots.txt` de cada plataforma
- ✅ Rate limiting conservador: máx. 15 requests/min por dominio
- ✅ Solo datos públicos visibles al consumidor (sin autenticación)
- ✅ Delays aleatorios tipo humano (1.5–6 segundos entre requests)
- ✅ Sin creación de cuentas falsas ni acceso a datos privados

> ⚠️ En un entorno de producción real, consultar con Legal antes de implementar scraping sistemático.

---

## 🔧 Consideraciones Técnicas

| Plataforma | Protección Anti-Bot | Estrategia Implementada |
|------------|--------------------|-----------------------|
| Rappi | Media (CAPTCHA ocasional) | UA rotation + delays humanos |
| Uber Eats | Media-Alta (fingerprinting) | Init script + geolocation spoof |
| DiDi Food | Alta (bot detection agresivo) | Delays 3-6s + Selenium fallback |

**Robustez del sistema:**
- Retry logic con exponential backoff (máx. 3 intentos)
- Checkpoints automáticos cada 10 zonas
- Logging detallado en `scraper.log`
- Fallback a datos simulados si tasa de error > 30%

---

## 📦 Dependencias

```
playwright==1.40.0
pandas==2.1.4
numpy==1.26.2
matplotlib==3.8.2
seaborn==0.13.0
streamlit==1.28.1
plotly==5.18.0
```

---

## 🏆 Top 5 Hallazgos Clave

1. **Rappi es 30.7% más caro que DiDi Food** en precio total → pricing dinámico en zonas medias
2. **DiDi Food ataca zonas premium** con 68.8% de tasa de descuento → loyalty program defensivo
3. **Rappi es 22% más rápido que DiDi** en periférica → comunicar ventaja de velocidad con geofencing
4. **Service fee de Rappi ($7.10) < Uber Eats ($9.26)** → comunicar diferencial en checkout
5. **Disponibilidad Rappi (91.1%) >> DiDi (75.6%)** → ventaja de catálogo a escalar

---

*Desarrollado para el caso técnico de AI Engineer — Rappi · 2026*
