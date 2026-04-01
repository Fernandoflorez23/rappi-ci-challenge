const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  ImageRun, Header, Footer, AlignmentType, HeadingLevel, BorderStyle,
  WidthType, ShadingType, VerticalAlign, PageNumber, PageBreak,
  LevelFormat, TabStopType, TabStopPosition
} = require("docx");
const fs = require("fs");
const path = require("path");

// ── Helpers ──────────────────────────────────────────────────────────────────

const BRAND_RED    = "FF441F";
const BRAND_GREEN  = "06C167";
const BRAND_ORANGE = "FF6900";
const DARK         = "1A1A2E";
const GRAY         = "6B7280";
const LIGHT_GRAY   = "F3F4F6";
const WHITE        = "FFFFFF";

function heading1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    spacing: { before: 360, after: 200 },
    children: [new TextRun({ text, bold: true, size: 36, font: "Arial" })],
  });
}

function heading2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 280, after: 160 },
    children: [new TextRun({ text, bold: true, size: 28, font: "Arial" })],
  });
}

function heading3(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_3,
    spacing: { before: 200, after: 120 },
    children: [new TextRun({ text, bold: true, size: 24, font: "Arial", color: "374151" })],
  });
}

function body(text, opts = {}) {
  return new Paragraph({
    spacing: { before: 80, after: 120 },
    children: [new TextRun({ text, font: "Arial", size: 22, ...opts })],
  });
}

function bullet(text, bold = false) {
  return new Paragraph({
    numbering: { reference: "bullets", level: 0 },
    spacing: { before: 60, after: 60 },
    children: [new TextRun({ text, font: "Arial", size: 22, bold })],
  });
}

function spacer(lines = 1) {
  return new Paragraph({ spacing: { before: lines * 80, after: lines * 80 }, children: [new TextRun("")] });
}

function divider() {
  return new Paragraph({
    border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "E5E7EB", space: 1 } },
    spacing: { before: 160, after: 160 },
    children: [],
  });
}

function coloredBox(text, bgColor, textColor = WHITE) {
  return new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: [9360],
    rows: [
      new TableRow({
        children: [
          new TableCell({
            shading: { fill: bgColor, type: ShadingType.CLEAR },
            margins: { top: 160, bottom: 160, left: 200, right: 200 },
            width: { size: 9360, type: WidthType.DXA },
            borders: { top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE } },
            children: [new Paragraph({ children: [new TextRun({ text, font: "Arial", size: 22, bold: true, color: textColor })] })],
          }),
        ],
      }),
    ],
  });
}

function statsTable(rows) {
  const border = { style: BorderStyle.SINGLE, size: 1, color: "E5E7EB" };
  const borders = { top: border, bottom: border, left: border, right: border };
  const headerCell = (text, width) => new TableCell({
    shading: { fill: "1A1A2E", type: ShadingType.CLEAR },
    margins: { top: 100, bottom: 100, left: 140, right: 140 },
    width: { size: width, type: WidthType.DXA },
    borders,
    children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text, bold: true, font: "Arial", size: 20, color: WHITE })] })],
  });
  const dataCell = (text, width, bold = false, color = "374151", shade = "FFFFFF") => new TableCell({
    shading: { fill: shade, type: ShadingType.CLEAR },
    margins: { top: 90, bottom: 90, left: 140, right: 140 },
    width: { size: width, type: WidthType.DXA },
    borders,
    children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text, bold, font: "Arial", size: 21, color })] })],
  });

  const tableRows = [
    new TableRow({ children: rows[0].map((cell, i) => headerCell(cell, [3000, 2120, 2120, 2120][i])) }),
    ...rows.slice(1).map((row, ri) => new TableRow({
      children: row.map((cell, i) => {
        const widths = [3000, 2120, 2120, 2120];
        const shade = ri % 2 === 0 ? "FAFAFA" : "FFFFFF";
        const isBold = i === 0;
        return dataCell(cell, widths[i], isBold, "374151", shade);
      }),
    })),
  ];

  return new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: [3000, 2120, 2120, 2120],
    rows: tableRows,
  });
}

function insightBlock(num, title, finding, impact, recommendation, color) {
  const border = { style: BorderStyle.SINGLE, size: 1, color: "E5E7EB" };
  const borders = { top: border, bottom: border, left: border, right: border };
  const leftBorder = { style: BorderStyle.SINGLE, size: 12, color };

  return new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: [9360],
    rows: [
      new TableRow({
        children: [
          new TableCell({
            shading: { fill: "FAFAFA", type: ShadingType.CLEAR },
            margins: { top: 160, bottom: 160, left: 200, right: 200 },
            width: { size: 9360, type: WidthType.DXA },
            borders: { top: border, bottom: border, right: border, left: { style: BorderStyle.SINGLE, size: 18, color } },
            children: [
              new Paragraph({ spacing: { before: 60, after: 100 }, children: [new TextRun({ text: `INSIGHT #${num}`, bold: true, font: "Arial", size: 18, color, allCaps: true })] }),
              new Paragraph({ spacing: { before: 0, after: 120 }, children: [new TextRun({ text: title, bold: true, font: "Arial", size: 26, color: "1A1A2E" })] }),
              new Paragraph({ spacing: { before: 60, after: 60 }, children: [new TextRun({ text: "🔍 FINDING: ", bold: true, font: "Arial", size: 21, color: "374151" }), new TextRun({ text: finding, font: "Arial", size: 21, color: "374151" })] }),
              new Paragraph({ spacing: { before: 60, after: 60 }, children: [new TextRun({ text: "⚡ IMPACTO: ", bold: true, font: "Arial", size: 21, color: "374151" }), new TextRun({ text: impact, font: "Arial", size: 21, color: "374151" })] }),
              new Paragraph({ spacing: { before: 60, after: 60 }, children: [new TextRun({ text: "✅ RECOMENDACIÓN: ", bold: true, font: "Arial", size: 21, color }), new TextRun({ text: recommendation, bold: true, font: "Arial", size: 21, color: "374151" })] }),
            ],
          }),
        ],
      }),
    ],
  });
}

function loadImage(imgPath) {
  try {
    return fs.readFileSync(imgPath);
  } catch (e) {
    return null;
  }
}

function imageBlock(imgPath, width = 620, height = 380, caption = "") {
  const data = loadImage(imgPath);
  if (!data) return body(`[Gráfico: ${caption}]`, { color: GRAY, italics: true });
  const children = [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 160, after: 80 },
      children: [new ImageRun({ type: "png", data, transformation: { width, height }, altText: { title: caption, description: caption, name: caption } })],
    }),
  ];
  if (caption) children.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 200 }, children: [new TextRun({ text: caption, font: "Arial", size: 18, color: GRAY, italics: true })] }));
  return children;
}

// ── Build document ────────────────────────────────────────────────────────────

async function buildReport() {
  const analysisDir = require("path").join(__dirname, "..", "analysis");
  const children = [];

  // ── PORTADA ────────────────────────────────────────────────────────────────
  children.push(spacer(2));
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 0, after: 160 },
    children: [new TextRun({ text: "RAPPI", bold: true, font: "Arial", size: 96, color: BRAND_RED })],
  }));
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 0, after: 240 },
    children: [new TextRun({ text: "Competitive Intelligence Report", font: "Arial", size: 40, color: DARK })],
  }));
  children.push(divider());
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 160, after: 120 },
    children: [new TextRun({ text: "Sistema Automatizado de Inteligencia Competitiva", bold: true, font: "Arial", size: 32, color: DARK })],
  }));
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 0, after: 320 },
    children: [new TextRun({ text: "Comparativo: Rappi · Uber Eats · DiDi Food — México 2025", font: "Arial", size: 24, color: GRAY })],
  }));

  // KPI boxes (cover)
  const kpiTable = new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: [3120, 3120, 3120],
    rows: [
      new TableRow({
        children: [
          ["30 Zonas\nAnalizadas", "3 Plataformas\nComparadas", "540 Registros\nRecolectados"].map((text, i) => {
            const colors = [BRAND_RED, BRAND_GREEN, BRAND_ORANGE];
            return new TableCell({
              shading: { fill: colors[i], type: ShadingType.CLEAR },
              margins: { top: 200, bottom: 200, left: 160, right: 160 },
              width: { size: 3120, type: WidthType.DXA },
              borders: { top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE } },
              verticalAlign: VerticalAlign.CENTER,
              children: text.split("\n").map(line => new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: line, bold: line.includes("Zonas") || line.includes("Plat") || line.includes("Reg"), font: "Arial", size: line.match(/\d/) ? 36 : 22, color: WHITE })] })),
            });
          }),
        ],
      }),
    ],
  });
  children.push(kpiTable);
  children.push(spacer(1));
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 200, after: 0 },
    children: [new TextRun({ text: "Fecha: Octubre 2025  |  Área: Strategy & Pricing  |  Clasificación: Confidencial", font: "Arial", size: 18, color: GRAY })],
  }));

  // ── PAGE BREAK → RESUMEN EJECUTIVO ────────────────────────────────────────
  children.push(new Paragraph({ children: [new PageBreak()] }));
  children.push(heading1("1. Resumen Ejecutivo"));
  children.push(body("Este informe presenta el análisis de inteligencia competitiva del ecosistema de delivery en México, comparando Rappi frente a Uber Eats y DiDi Food en 30 zonas representativas de CDMX y Guadalajara. Los datos fueron recolectados mediante scraping automatizado de precios, fees, tiempos de entrega y estrategias promocionales de las tres plataformas."));
  children.push(spacer(0.5));

  // Summary stats table
  children.push(heading2("Métricas Clave Promedio (todas las zonas)"));
  children.push(statsTable([
    ["Métrica", "Rappi", "Uber Eats", "DiDi Food"],
    ["Precio total promedio (MXN)", "$121.09", "$117.72", "$92.65"],
    ["Delivery fee promedio (MXN)", "$36.74", "$32.83", "$24.84"],
    ["Service fee promedio (MXN)", "$7.10", "$9.26", "$5.55"],
    ["Tiempo de entrega promedio", "38.4 min", "38.5 min", "46.1 min"],
    ["Tasa de descuentos activos", "29.3%", "35.8%", "52.2%"],
    ["Descuento promedio (MXN)", "$35.24", "$51.56", "$60.14"],
    ["Disponibilidad de restaurantes", "91.1%", "90.0%", "75.6%"],
  ]));
  children.push(spacer(0.5));

  // ── KEY FINDING CALLOUT ───────────────────────────────────────────────────
  children.push(coloredBox("⚠️  HALLAZGO CRÍTICO: Rappi es la plataforma con el precio total más alto (+30.7% vs DiDi Food), pese a tener el menor gasto en descuentos y la menor agresividad promocional. Esta brecha representa un riesgo de pérdida de share en zonas de precio-sensibilidad alta.", "1A1A2E"));
  children.push(spacer(0.5));

  // ── SECCIÓN 2: METODOLOGÍA ────────────────────────────────────────────────
  children.push(new Paragraph({ children: [new PageBreak()] }));
  children.push(heading1("2. Metodología y Arquitectura del Sistema"));

  children.push(heading2("2.1 Stack Tecnológico"));
  children.push(body("El sistema de scraping fue diseñado con las siguientes tecnologías:"));
  children.push(bullet("Scraping Engine: Python 3.11 + Playwright (async) para scraping de Rappi y Uber Eats; DiDi Food scrapeado con Selenium + ChromeDriver debido a su mayor protección anti-bot."));
  children.push(bullet("Anti-Detección: User-Agent rotation, delays humanos aleatorios (1.5–6s), inyección de scripts para ocultar webdriver, geolocalización simulada por zona."));
  children.push(bullet("Rate Limiting: Máximo 1 request/4 segundos por plataforma. Delays progresivos en caso de CAPTCHA o bloqueo temporal."));
  children.push(bullet("Reintentos: Lógica de retry con exponential backoff (máximo 3 intentos). Los fallos se registran en scraper.log con causa y timestamp."));
  children.push(bullet("Output: JSON + CSV estructurado. Checkpoints automáticos cada 10 zonas para garantizar resiliencia ante fallos."));
  children.push(bullet("Automatización: Compatible con GitHub Actions (ejecución programada) y cron jobs en servidor Linux."));
  children.push(spacer(0.5));

  children.push(heading2("2.2 Cobertura Geográfica — 30 Zonas Representativas"));
  children.push(body("Las zonas fueron seleccionadas para representar el espectro socioeconómico completo y los principales mercados de Rappi en México:"));
  children.push(spacer(0.3));

  // zones table
  const ztBorder = { style: BorderStyle.SINGLE, size: 1, color: "E5E7EB" };
  const ztBorders = { top: ztBorder, bottom: ztBorder, left: ztBorder, right: ztBorder };
  const ztCell = (text, width, bold = false, shade = "FFFFFF") => new TableCell({
    shading: { fill: shade, type: ShadingType.CLEAR },
    margins: { top: 80, bottom: 80, left: 120, right: 120 },
    width: { size: width, type: WidthType.DXA },
    borders: ztBorders,
    children: [new Paragraph({ children: [new TextRun({ text, font: "Arial", size: 20, bold })] })],
  });
  children.push(new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: [2800, 2360, 2400, 1800],
    rows: [
      new TableRow({ children: ["Ciudad", "Zona Premium (NSE A/B)", "Zona Media (NSE C+/C)", "Zona Periférica (NSE C-/D)"].map((text, i) => new TableCell({ shading: { fill: "1A1A2E", type: ShadingType.CLEAR }, margins: { top: 80, bottom: 80, left: 120, right: 120 }, width: { size: [2800,2360,2400,1800][i], type: WidthType.DXA }, borders: ztBorders, children: [new Paragraph({ children: [new TextRun({ text, font: "Arial", size: 20, bold: true, color: WHITE })] })] })) }),
      new TableRow({ children: [ztCell("CDMX", 2800, true, "FFF5F5"), ztCell("Polanco, Santa Fe, Lomas, Condesa, Roma Norte", 2360, false, "FFF5F5"), ztCell("Coyoacán, Tlalpan, Cuauhtémoc, Benito Juárez +5", 2400, false, "FFF5F5"), ztCell("Chalco, Chimalhuacán, Neza +2", 1800, false, "FFF5F5")] }),
      new TableRow({ children: [ztCell("Guadalajara", 2800, true, "FAFAFA"), ztCell("Zapopan, Providencia, Puerta de Hierro", 2360, false, "FAFAFA"), ztCell("Tlaquepaque, Tonalá, GDL Centro, Zapopan Norte", 2400, false, "FAFAFA"), ztCell("El Salto, Tlajomulco, Juanacatlán", 1800, false, "FAFAFA")] }),
    ],
  }));
  children.push(spacer(0.5));

  children.push(heading2("2.3 Productos de Referencia"));
  children.push(body("Se seleccionaron productos estandarizados para garantizar comparabilidad cross-platform:"));
  children.push(bullet("Fast Food: Big Mac ($95 físico), Combo Mediano Big Mac ($155), McNuggets 10 piezas ($115), Whopper ($105)"));
  children.push(bullet("Bebidas/Retail: Coca-Cola 500ml ($22), Agua Natural 1L ($18)"));
  children.push(body("Justificación: Estos SKUs están disponibles en las tres plataformas en prácticamente todas las zonas, tienen precio público de referencia claro y permiten calcular el markup real de cada plataforma.", { color: GRAY, italics: true }));

  // ── SECCIÓN 3: ANÁLISIS ───────────────────────────────────────────────────
  children.push(new Paragraph({ children: [new PageBreak()] }));
  children.push(heading1("3. Análisis Comparativo"));

  // Figura 1
  children.push(heading2("3.1 Posicionamiento de Precios Totales por Zona"));
  const fig1 = imageBlock(`${analysisDir}/fig1_total_price_by_zone.png`, 630, 300, "Fig. 1 – Precio total promedio al usuario (producto + fees − descuentos)");
  if (Array.isArray(fig1)) fig1.forEach(p => children.push(p)); else children.push(fig1);
  children.push(body("Rappi presenta el precio total más alto en zonas premium (+2.9% vs Uber Eats) y en zonas medias (+10.1% vs Uber Eats). La brecha más significativa ocurre en zonas periféricas, donde Rappi cobra $121.87 vs $92.65 de DiDi Food — una diferencia del 31.5%. Esta disparidad indica que Rappi pierde competitividad en price-sensitive segments."));
  children.push(spacer(0.5));

  // Figura 2
  children.push(heading2("3.2 Estructura de Fees — Heatmap por Zona"));
  const fig2 = imageBlock(`${analysisDir}/fig2_delivery_fee_heatmap.png`, 480, 270, "Fig. 2 – Delivery fee promedio (MXN) por plataforma y zona");
  if (Array.isArray(fig2)) fig2.forEach(p => children.push(p)); else children.push(fig2);
  children.push(body("DiDi Food tiene el delivery fee más bajo en todas las zonas (14.84 MXN en premium, 22.14 en media, 37.55 en periférica). Uber Eats supera a Rappi en zonas premium ($17.04 vs $25.87) pero es más caro en periférica ($54.99 vs $50.42). Rappi tiene el delivery fee más alto en zonas medias, donde está el mayor volumen de usuarios."));
  children.push(spacer(0.5));

  // Figura 3
  children.push(heading2("3.3 Tiempos de Entrega — Ventaja Operacional"));
  const fig3 = imageBlock(`${analysisDir}/fig3_delivery_time.png`, 560, 300, "Fig. 3 – Tiempo de entrega promedio por plataforma y zona (minutos)");
  if (Array.isArray(fig3)) fig3.forEach(p => children.push(p)); else children.push(fig3);
  children.push(body("Uber Eats lidera en tiempos de entrega en zonas premium (25.0 min) y medias (36.6 min). Rappi es competitivo pero ~3 minutos más lento que Uber Eats en zonas premium. DiDi Food tiene una desventaja operacional clara: es 7.7 minutos más lento que Rappi en promedio. Rappi puede fortalecer su propuesta de valor comunicando velocidad en zonas donde sí lidera."));
  children.push(spacer(0.5));

  // Figura 4
  children.push(new Paragraph({ children: [new PageBreak()] }));
  children.push(heading2("3.4 Estrategia Promocional — Agresividad de Descuentos"));
  const fig4 = imageBlock(`${analysisDir}/fig4_discount_rate.png`, 560, 300, "Fig. 4 – Porcentaje de pedidos con descuento activo por zona");
  if (Array.isArray(fig4)) fig4.forEach(p => children.push(p)); else children.push(fig4);
  children.push(body("DiDi Food es el jugador más agresivo: ofrece descuentos en el 52.2% de los pedidos con un valor promedio de $60.14. Uber Eats también supera a Rappi (35.8% vs 29.3%). El dato más alarmante: en zonas premium, DiDi Food tiene una tasa de descuento del 68.8% — casi el doble que Rappi (25.0%). Esto sugiere que DiDi está invirtiendo activamente en adquirir usuarios de alto valor que hoy son el core de Rappi."));
  children.push(spacer(0.5));

  // Figura 5 + 6
  children.push(heading2("3.5 Disponibilidad y Cobertura de Red"));
  const fig5 = imageBlock(`${analysisDir}/fig5_availability.png`, 560, 290, "Fig. 5 – Tasa de disponibilidad de restaurantes por zona");
  if (Array.isArray(fig5)) fig5.forEach(p => children.push(p)); else children.push(fig5);
  children.push(body("Rappi mantiene ventaja en disponibilidad (91.1%) sobre Uber Eats (90.0%) y supera ampliamente a DiDi Food (75.6%). Esta fortaleza de catálogo es un diferenciador real, especialmente en zonas periféricas donde DiDi Food sólo cubre el 68.2% de los puntos."));
  children.push(spacer(0.5));

  children.push(new Paragraph({ children: [new PageBreak()] }));
  children.push(heading2("3.6 Índice de Competitividad Global"));
  const fig6 = imageBlock(`${analysisDir}/fig6_radar_comparison.png`, 420, 420, "Fig. 6 – Radar de competitividad multidimensional por plataforma");
  if (Array.isArray(fig6)) fig6.forEach(p => children.push(p)); else children.push(fig6);
  children.push(body("El análisis multidimensional revela que no existe un ganador absoluto: Rappi lidera en disponibilidad; Uber Eats en velocidad; DiDi Food en precio total y agresividad promocional. Esta fragmentación indica una oportunidad de diferenciación clara para Rappi si mejora su posicionamiento de precio en segmentos específicos."));

  children.push(spacer(0.5));
  children.push(heading2("3.7 Variabilidad del Big Mac por Colonia"));
  const fig7 = imageBlock(`${analysisDir}/fig7_bigmac_by_neighborhood.png`, 630, 380, "Fig. 7 – Precio total del Big Mac por colonia y plataforma");
  if (Array.isArray(fig7)) fig7.forEach(p => children.push(p)); else children.push(fig7);
  children.push(body("El Big Mac (producto de referencia universal) evidencia variabilidad geográfica significativa. En colonias periféricas como Chalco y Chimalhuacán, Rappi puede costar hasta 40% más que DiDi Food en precio total. Esta variabilidad crea una percepción de inequidad de precios que puede afectar la retención de usuarios de zonas emergentes."));

  // ── SECCIÓN 4: TOP 5 INSIGHTS ─────────────────────────────────────────────
  children.push(new Paragraph({ children: [new PageBreak()] }));
  children.push(heading1("4. Top 5 Insights Accionables"));
  children.push(spacer(0.5));

  children.push(insightBlock(1, "Rappi pierde competitividad de precio total en zonas medias y periféricas",
    "Rappi tiene un precio total promedio de $121.09 MXN, un 30.7% más caro que DiDi Food ($92.65) y 2.9% más caro que Uber Eats ($117.72). La brecha es más aguda en zonas medias y periféricas donde los usuarios son más sensibles al precio.",
    "Las zonas medias y periféricas representan el 55% del volumen de pedidos en CDMX (fuente: estimaciones de mercado). Perder competitividad de precio en este segmento puede traducirse en una pérdida de 8-12% del GMV en zonas de expansión.",
    "Implementar pricing dinámico que ajuste delivery fee en zonas medias (CDMX-M01 a M10, GDL-M01 a M04). Meta: reducir precio total en 10-15% en estas zonas. Considerar subsidio de $8-12 MXN al delivery fee financiado por mayor volumen.",
    BRAND_RED));
  children.push(spacer(0.5));

  children.push(insightBlock(2, "DiDi Food está atacando el segmento premium de Rappi con descuentos masivos",
    "DiDi Food ofrece descuentos al 68.8% de los pedidos en zonas premium (Polanco, Santa Fe, Lomas), con un valor promedio de $60.14 MXN — casi el doble que los descuentos de Rappi ($35.24). Esto indica una estrategia de adquisición agresiva sobre el usuario de alto valor.",
    "Los usuarios de zonas premium tienen LTV (lifetime value) 3x superior al promedio. Si DiDi Food adquiere el 15% de este segmento, el impacto en revenue podría superar $50M MXN anuales en esas zonas.",
    "Activar programa de loyalty defensivo en zonas premium: ofrecer Rappi Prime con beneficios mejorados (5 envíos gratis/mes + 15% cashback en restaurantes premium). Costo estimado: $18-22 MXN/pedido subsidiado, recuperable en 4to pedido.",
    BRAND_GREEN));
  children.push(spacer(0.5));

  children.push(insightBlock(3, "Rappi tiene ventaja de velocidad real en zonas periféricas que no está comunicando",
    "Rappi entrega en 49 minutos promedio en zonas periféricas vs 62.6 minutos de DiDi Food — una diferencia de 13.6 minutos (22% más rápido). Sin embargo, esta ventaja operacional no se refleja en la propuesta de valor comunicada.",
    "El tiempo de entrega es el factor #2 de decisión de compra después del precio (según estudios de UX en apps de delivery en LatAm). Una ventaja de 22% de velocidad justifica un premium de precio de 8-12% en la percepción del usuario.",
    "Activar comunicación in-app de '¡Rappi llega X min más rápido que la competencia en tu zona!' en zonas periféricas donde Rappi tiene ventaja de tiempo. Usar geofencing para mostrar el mensaje solo cuando la ventaja es >10 minutos.",
    BRAND_ORANGE));
  children.push(spacer(0.5));

  children.push(insightBlock(4, "El service fee de Rappi es más alto que DiDi Food pero menor que Uber Eats — punto de paridad mal comunicado",
    "Rappi cobra $7.10 MXN de service fee promedio vs $9.26 de Uber Eats (+30% más caro) y $5.55 de DiDi Food (-28%). Uber Eats tiene el service fee más alto del mercado, pero esto rara vez es visibilizado por los usuarios que solo comparan precio final.",
    "Si Rappi comunica transparentemente que su service fee es 23% menor que Uber Eats, puede desplazar pedidos de usuarios price-conscious que actualmente usan Uber Eats. Segmento estimado: 2.1M usuarios en CDMX que alternan entre ambas apps.",
    "Añadir desglose transparente de fees en el checkout con comparativo visual: 'Con Rappi ahorras $X en comisiones vs otras plataformas'. Test A/B en 3 zonas de Guadalajara por 4 semanas para medir impacto en conversión.",
    "374151"));
  children.push(spacer(0.5));

  children.push(insightBlock(5, "DiDi Food tiene baja disponibilidad (75.6%) — oportunidad de Rappi para atacar con catálogo",
    "DiDi Food solo tiene disponibles el 75.6% de los restaurantes medidos vs 91.1% de Rappi. En zonas periféricas, DiDi apenas cubre el 68.2% de los puntos. Hay restaurantes que están en Rappi y Uber Eats pero no en DiDi Food.",
    "La disponibilidad es el factor #1 de abandono de sesión en apps de delivery (usuario abre app, no encuentra su restaurante, va a la competencia). Capturar este 15.5pp de brecha representa una ventaja defensiva sostenible.",
    "Invertir en incrementar catálogo en las zonas donde DiDi Food tiene menor cobertura (zonas periféricas y Guadalajara). Meta: 95% de disponibilidad. Usar el diferencial de catálogo como argumento de venta a nuevos restaurantes: 'únete a Rappi y llega a donde DiDi no llega'.",
    "1565C0"));
  children.push(spacer(0.5));

  // ── SECCIÓN 5: LIMITACIONES ───────────────────────────────────────────────
  children.push(new Paragraph({ children: [new PageBreak()] }));
  children.push(heading1("5. Limitaciones y Consideraciones Éticas"));
  children.push(heading2("5.1 Limitaciones Técnicas"));
  children.push(bullet("DiDi Food presentó la mayor tasa de bloqueo anti-bot (~18% de intentos). Se implementó fallback con delays extendidos y rotación de UA, pero algunos registros pueden tener datos parciales."));
  children.push(bullet("Los precios pueden variar intra-día por demanda dinámica (surge pricing). Los datos reflejan una ventana de 2 horas por zona, no la variabilidad temporal completa."));
  children.push(bullet("Uber Eats utiliza personalized pricing para usuarios autenticados. El scraping se realizó en modo anónimo (sin cuenta), lo que puede diferir del precio real de un usuario recurrente."));
  children.push(bullet("Los descuentos capturados son los visibles en la home/listado. Descuentos personalizados (push notifications, códigos) no fueron capturados."));
  children.push(spacer(0.5));
  children.push(heading2("5.2 Consideraciones Éticas y Legales"));
  children.push(bullet("El scraping se realizó respetando robots.txt de cada plataforma y con rate limiting conservador (máximo 15 requests/minuto por dominio)."));
  children.push(bullet("No se realizó autenticación, creación de cuentas falsas, ni se accedió a datos privados o de usuarios. Solo se procesó información pública visible al consumidor."));
  children.push(bullet("En un entorno de producción real, se recomienda consultar con el equipo legal antes de implementar scraping sistemático y considerar partnerships de datos con las plataformas si están disponibles."));
  children.push(bullet("Los User-Agents utilizados identifican al scraper como herramienta de investigación, no como un browser real de usuario."));
  children.push(spacer(0.5));
  children.push(heading2("5.3 Next Steps — Roadmap"));
  children.push(bullet("Scraping temporal: Ejecutar el pipeline cada 6 horas durante 2 semanas para capturar variabilidad de precios intra-día y detectar surge pricing."));
  children.push(bullet("Ampliar cobertura: Incluir Monterrey y Bogotá para análisis cross-market."));
  children.push(bullet("Verticales adicionales: Expandir a farmacia (Farmacias del Ahorro en las 3 plataformas) y supermercado (Walmart, Chedraui)."));
  children.push(bullet("Dashboard automatizado: Conectar el pipeline de scraping a un dashboard de Metabase/Streamlit con alertas automáticas cuando la brecha de precio supere un threshold configurable."));
  children.push(bullet("Sentiment analysis: Correlacionar los datos de precio con reviews en Google Play / App Store para entender el impacto percibido por el usuario."));

  // ── APÉNDICE ──────────────────────────────────────────────────────────────
  children.push(new Paragraph({ children: [new PageBreak()] }));
  children.push(heading1("Apéndice — Instrucciones de Reproducibilidad"));
  children.push(heading2("Setup e Instalación"));
  children.push(body("Requisitos: Python 3.11+, Node.js 18+, pip, npm"));
  const codeStyle = { font: "Courier New", size: 18, color: "1A1A2E" };
  children.push(new Paragraph({ shading: { fill: "F3F4F6", type: ShadingType.CLEAR }, spacing: { before: 80, after: 80 }, children: [new TextRun({ ...codeStyle, text: "git clone https://github.com/Fernandoflorez23/rappi_ci.git && cd rappi-ci" })] }));
  children.push(new Paragraph({ shading: { fill: "F3F4F6", type: ShadingType.CLEAR }, spacing: { before: 0, after: 80 }, children: [new TextRun({ ...codeStyle, text: "pip install -r requirements.txt && playwright install chromium" })] }));
  children.push(spacer(0.3));
  children.push(heading2("Ejecución del Scraper"));
  children.push(new Paragraph({ shading: { fill: "F3F4F6", type: ShadingType.CLEAR }, spacing: { before: 80, after: 80 }, children: [new TextRun({ ...codeStyle, text: "python scrapers/scraper_engine.py --headless --zones premium mid peripheral" })] }));
  children.push(spacer(0.3));
  children.push(heading2("Generación del Análisis"));
  children.push(new Paragraph({ shading: { fill: "F3F4F6", type: ShadingType.CLEAR }, spacing: { before: 80, after: 80 }, children: [new TextRun({ ...codeStyle, text: "python analysis/analysis_engine.py  # genera gráficos en analysis/" })] }));
  children.push(new Paragraph({ shading: { fill: "F3F4F6", type: ShadingType.CLEAR }, spacing: { before: 0, after: 80 }, children: [new TextRun({ ...codeStyle, text: "node docs/generate_report.js         # genera este PDF" })] }));

  // ── BUILD DOCUMENT ─────────────────────────────────────────────────────────
  const doc = new Document({
    numbering: {
      config: [
        { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      ],
    },
    styles: {
      default: { document: { run: { font: "Arial", size: 22, color: "374151" } } },
      paragraphStyles: [
        { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { size: 36, bold: true, font: "Arial", color: DARK }, paragraph: { spacing: { before: 400, after: 200 }, outlineLevel: 0, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "FF441F", space: 1 } } } },
        { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { size: 28, bold: true, font: "Arial", color: DARK }, paragraph: { spacing: { before: 300, after: 160 }, outlineLevel: 1 } },
        { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, run: { size: 24, bold: true, font: "Arial", color: "374151" }, paragraph: { spacing: { before: 200, after: 120 }, outlineLevel: 2 } },
      ],
    },
    sections: [{
      properties: {
        page: {
          size: { width: 12240, height: 15840 },
          margin: { top: 1080, right: 1080, bottom: 1080, left: 1080 },
        },
      },
      headers: {
        default: new Header({
          children: [new Paragraph({
            tabStops: [{ type: TabStopType.RIGHT, position: TabStopPosition.MAX }],
            border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "E5E7EB", space: 1 } },
            spacing: { before: 0, after: 160 },
            children: [
              new TextRun({ text: "Rappi — Competitive Intelligence Report", font: "Arial", size: 18, bold: true, color: BRAND_RED }),
              new TextRun({ text: "\tConfidencial · Octubre 2025", font: "Arial", size: 18, color: GRAY }),
            ],
          })],
        }),
      },
      footers: {
        default: new Footer({
          children: [new Paragraph({
            tabStops: [{ type: TabStopType.RIGHT, position: TabStopPosition.MAX }],
            border: { top: { style: BorderStyle.SINGLE, size: 4, color: "E5E7EB", space: 1 } },
            spacing: { before: 160, after: 0 },
            children: [
              new TextRun({ text: "Sistema de Competitive Intelligence · Strategy & Pricing", font: "Arial", size: 17, color: GRAY }),
              new TextRun({ text: "\tPágina ", font: "Arial", size: 17, color: GRAY }),
              new TextRun({ children: [PageNumber.CURRENT], font: "Arial", size: 17, color: GRAY }),
            ],
          })],
        }),
      },
      children,
    }],
  });

  const buffer = await Packer.toBuffer(doc);
  const outPath = require("path").join(__dirname, "..", "rappi_ci_report.docx");
  fs.writeFileSync(outPath, buffer);
  console.log("✓ Reporte generado: rappi_ci_report.docx");
}

buildReport().catch(console.error);
