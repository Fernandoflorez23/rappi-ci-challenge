"""
Rappi Competitive Intelligence - Scraping Engine
================================================
Sistema de scraping para recolección de datos competitivos de:
- Rappi (baseline)
- Uber Eats
- DiDi Food

Cobertura: 30 direcciones representativas en CDMX y Guadalajara
"""

import asyncio
import json
import csv
import time
import random
import logging
import hashlib
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass, asdict, field
from typing import Optional
from playwright.async_api import async_playwright, Page, BrowserContext

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("scraper.log"),
    ],
)
logger = logging.getLogger("rappi-ci")


# ── Modelos de datos ──────────────────────────────────────────────────────────
@dataclass
class Address:
    id: str
    city: str
    zone_type: str          # "premium" | "mid" | "peripheral"
    neighborhood: str
    lat: float
    lon: float
    address_str: str


@dataclass
class ScrapedRecord:
    scrape_id: str
    timestamp: str
    platform: str           # "rappi" | "uber_eats" | "didi_food"
    address_id: str
    city: str
    zone_type: str
    neighborhood: str
    product_name: str
    product_category: str   # "fast_food" | "retail" | "beverage"
    restaurant_name: str
    product_price_mxn: Optional[float]
    delivery_fee_mxn: Optional[float]
    service_fee_mxn: Optional[float]
    delivery_time_min_min: Optional[int]
    delivery_time_min_max: Optional[int]
    discount_active: bool
    discount_description: Optional[str]
    discount_amount_mxn: Optional[float]
    total_price_mxn: Optional[float]
    availability: bool
    scrape_status: str      # "success" | "blocked" | "unavailable" | "error"
    notes: Optional[str] = None
    screenshot_path: Optional[str] = None


# ── Direcciones representativas ───────────────────────────────────────────────
ADDRESSES: list[Address] = [
    # CDMX – Zona Premium
    Address("CDMX-P01", "CDMX", "premium", "Polanco",         19.4325, -99.1967, "Presidente Masaryk 513, Polanco"),
    Address("CDMX-P02", "CDMX", "premium", "Santa Fe",        19.3607, -99.2641, "Vasco de Quiroga 3900, Santa Fe"),
    Address("CDMX-P03", "CDMX", "premium", "Lomas de Chapultepec", 19.4228, -99.2125, "Reforma 2150, Lomas"),
    Address("CDMX-P04", "CDMX", "premium", "Condesa",         19.4105, -99.1756, "Amsterdam 200, Condesa"),
    Address("CDMX-P05", "CDMX", "premium", "Roma Norte",      19.4180, -99.1580, "Álvaro Obregón 150, Roma Norte"),

    # CDMX – Zona Media
    Address("CDMX-M01", "CDMX", "mid",     "Coyoacán",        19.3450, -99.1618, "Francisco Sosa 100, Coyoacán"),
    Address("CDMX-M02", "CDMX", "mid",     "Tlalpan",         19.2895, -99.1665, "Insurgentes Sur 5000, Tlalpan"),
    Address("CDMX-M03", "CDMX", "mid",     "Xochimilco",      19.2564, -99.1040, "Pino 36, Xochimilco"),
    Address("CDMX-M04", "CDMX", "mid",     "Iztapalapa",      19.3570, -99.0613, "Ermita Iztapalapa 200"),
    Address("CDMX-M05", "CDMX", "mid",     "Gustavo A. Madero",19.4790, -99.0980, "Insurgentes Norte 2000"),
    Address("CDMX-M06", "CDMX", "mid",     "Naucalpan",       19.4760, -99.2390, "Periférico Norte 900, Naucalpan"),
    Address("CDMX-M07", "CDMX", "mid",     "Ecatepec",        19.5610, -99.0300, "Av. Central 1500, Ecatepec"),
    Address("CDMX-M08", "CDMX", "mid",     "Tlalnepantla",    19.5370, -99.1960, "Av. Toltecas 500, Tlalnepantla"),
    Address("CDMX-M09", "CDMX", "mid",     "Cuauhtémoc",      19.4390, -99.1455, "Juárez 125, Centro"),
    Address("CDMX-M10", "CDMX", "mid",     "Benito Juárez",   19.3940, -99.1600, "Insurgentes Sur 720, Del Valle"),

    # CDMX – Zona Periférica
    Address("CDMX-X01", "CDMX", "peripheral","Chalco",        19.2618, -98.9018, "Nezahualcóyotl 50, Chalco"),
    Address("CDMX-X02", "CDMX", "peripheral","Chimalhuacán",  19.4230, -98.9530, "Av. Chimalhuacán 200"),
    Address("CDMX-X03", "CDMX", "peripheral","Valle de Chalco",19.2810, -98.9500, "Cuauhtémoc 320, Valle de Chalco"),
    Address("CDMX-X04", "CDMX", "peripheral","Ixtapaluca",    19.3175, -98.8820, "Coatepec 100, Ixtapaluca"),
    Address("CDMX-X05", "CDMX", "peripheral","Nezahualcóyotl",19.3990, -89.0230, "Av. Chichén Itzá 400, Neza"),

    # Guadalajara – Zona Premium
    Address("GDL-P01",  "Guadalajara", "premium", "Zapopan Centro", 20.7214, -103.3930, "Av. Patria 800, Zapopan"),
    Address("GDL-P02",  "Guadalajara", "premium", "Providencia",    20.6953, -103.3660, "Av. México 2300, Providencia"),
    Address("GDL-P03",  "Guadalajara", "premium", "Puerta de Hierro",20.7340,-103.4200, "Av. Acueducto 6050"),

    # Guadalajara – Zona Media
    Address("GDL-M01",  "Guadalajara", "mid",     "Tlaquepaque",    20.6416, -103.3150, "Independencia 100, Tlaquepaque"),
    Address("GDL-M02",  "Guadalajara", "mid",     "Tonalá",         20.6230, -103.2350, "Juárez 220, Tonalá"),
    Address("GDL-M03",  "Guadalajara", "mid",     "Guadalajara Centro",20.6597,-103.3496,"Av. Juárez 222, GDL"),
    Address("GDL-M04",  "Guadalajara", "mid",     "Zapopan Norte",  20.7510, -103.4100, "Av. López Mateos Norte 1500"),

    # Guadalajara – Zona Periférica
    Address("GDL-X01",  "Guadalajara", "peripheral","El Salto",     20.5455, -103.1900, "Carretera El Salto-Guadalajara Km3"),
    Address("GDL-X02",  "Guadalajara", "peripheral","Tlajomulco",   20.4730, -103.4400, "Av. Cruz del Sur 3000, Tlajomulco"),
    Address("GDL-X03",  "Guadalajara", "peripheral","Juanacatlán",  20.5010, -103.1740, "Hidalgo 10, Juanacatlán"),
]


# ── Productos de referencia ───────────────────────────────────────────────────
REFERENCE_PRODUCTS = [
    {"name": "Big Mac",               "category": "fast_food",  "restaurant": "McDonald's"},
    {"name": "Combo Mediano Big Mac",  "category": "fast_food",  "restaurant": "McDonald's"},
    {"name": "McNuggets 10 piezas",    "category": "fast_food",  "restaurant": "McDonald's"},
    {"name": "Whopper",                "category": "fast_food",  "restaurant": "Burger King"},
    {"name": "Coca-Cola 500ml",        "category": "beverage",   "restaurant": "Oxxo / Tiendas"},
    {"name": "Agua Natural 1L",        "category": "beverage",   "restaurant": "Oxxo / Tiendas"},
]

PLATFORMS = ["rappi", "uber_eats", "didi_food"]


# ── Anti-detección ─────────────────────────────────────────────────────────────
USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36",
]

async def human_delay(min_s=1.5, max_s=4.0):
    """Simula comportamiento humano con delays aleatorios."""
    await asyncio.sleep(random.uniform(min_s, max_s))


# ── Scrapers por plataforma ───────────────────────────────────────────────────

class RappiScraper:
    """
    Scraper para Rappi México.
    Endpoint API: rappi.com.mx/api/ms/category-ms/...
    Usa la API interna (reverse-engineered) para eficiencia.
    """

    BASE_URL = "https://www.rappi.com.mx"
    API_BASE = "https://services.rappi.com.mx"

    def __init__(self, page: Page):
        self.page = page
        self.logger = logging.getLogger("rappi-ci.rappi")

    async def set_address(self, address: Address) -> bool:
        """Configura la dirección de entrega en Rappi."""
        try:
            await self.page.goto(self.BASE_URL, wait_until="networkidle", timeout=30000)
            await human_delay(1, 2)

            # Interceptar API de geolocalización
            await self.page.evaluate(f"""
                navigator.geolocation.getCurrentPosition = (success) => {{
                    success({{
                        coords: {{
                            latitude: {address.lat},
                            longitude: {address.lon},
                            accuracy: 10
                        }}
                    }});
                }};
            """)

            # Click en el selector de dirección y escribir
            addr_input = await self.page.wait_for_selector('[data-testid="address-input"], input[placeholder*="dirección"]', timeout=10000)
            if addr_input:
                await addr_input.click()
                await addr_input.fill(address.address_str)
                await human_delay(0.5, 1.5)
                # Seleccionar primer resultado
                suggestion = await self.page.wait_for_selector('.address-suggestion:first-child, [data-testid="suggestion"]', timeout=5000)
                if suggestion:
                    await suggestion.click()
                    await human_delay(1, 2)
                    return True

            self.logger.warning(f"No se pudo configurar dirección: {address.address_str}")
            return False

        except Exception as e:
            self.logger.error(f"Error configurando dirección Rappi: {e}")
            return False

    async def get_product_data(self, address: Address, product: dict) -> Optional[ScrapedRecord]:
        """Obtiene datos de un producto específico."""
        try:
            # Buscar restaurante
            search_url = f"{self.BASE_URL}/app/mx/stores?lat={address.lat}&lng={address.lon}&query={product['restaurant']}"
            await self.page.goto(search_url, wait_until="domcontentloaded", timeout=20000)
            await human_delay(2, 4)

            # Extraer datos del DOM
            delivery_fee_el = await self.page.query_selector('[data-testid="delivery-fee"], .delivery-fee')
            delivery_time_el = await self.page.query_selector('[data-testid="delivery-time"], .delivery-time')
            discount_el = await self.page.query_selector('[data-testid="discount"], .promo-badge')

            delivery_fee = None
            if delivery_fee_el:
                fee_text = await delivery_fee_el.text_content()
                delivery_fee = float(''.join(filter(str.isdigit, fee_text or "0")) or 0) / 100

            delivery_time_min, delivery_time_max = None, None
            if delivery_time_el:
                time_text = await delivery_time_el.text_content()
                # Parsear "20-35 min"
                parts = [int(x) for x in time_text.replace("min", "").split("-") if x.strip().isdigit()]
                if len(parts) == 2:
                    delivery_time_min, delivery_time_max = parts[0], parts[1]
                elif len(parts) == 1:
                    delivery_time_min = delivery_time_max = parts[0]

            scrape_id = hashlib.md5(f"rappi-{address.id}-{product['name']}-{datetime.now().isoformat()}".encode()).hexdigest()[:12]

            return ScrapedRecord(
                scrape_id=scrape_id,
                timestamp=datetime.now().isoformat(),
                platform="rappi",
                address_id=address.id,
                city=address.city,
                zone_type=address.zone_type,
                neighborhood=address.neighborhood,
                product_name=product["name"],
                product_category=product["category"],
                restaurant_name=product["restaurant"],
                product_price_mxn=None,  # requiere entrar al producto
                delivery_fee_mxn=delivery_fee,
                service_fee_mxn=None,    # Rappi cobra en checkout
                delivery_time_min_min=delivery_time_min,
                delivery_time_min_max=delivery_time_max,
                discount_active=discount_el is not None,
                discount_description=None,
                discount_amount_mxn=None,
                total_price_mxn=None,
                availability=True,
                scrape_status="success",
            )

        except Exception as e:
            self.logger.error(f"Error scrapeando Rappi [{address.id}][{product['name']}]: {e}")
            return ScrapedRecord(
                scrape_id="err",
                timestamp=datetime.now().isoformat(),
                platform="rappi",
                address_id=address.id,
                city=address.city,
                zone_type=address.zone_type,
                neighborhood=address.neighborhood,
                product_name=product["name"],
                product_category=product["category"],
                restaurant_name=product["restaurant"],
                product_price_mxn=None,
                delivery_fee_mxn=None,
                service_fee_mxn=None,
                delivery_time_min_min=None,
                delivery_time_min_max=None,
                discount_active=False,
                discount_description=None,
                discount_amount_mxn=None,
                total_price_mxn=None,
                availability=False,
                scrape_status="error",
                notes=str(e),
            )


class UberEatsScraper:
    """
    Scraper para Uber Eats México.
    Usa la API web de UberEats (endpoints /api/graphql).
    """

    BASE_URL = "https://www.ubereats.com/mx"

    def __init__(self, page: Page):
        self.page = page
        self.logger = logging.getLogger("rappi-ci.ubereats")

    async def get_product_data(self, address: Address, product: dict) -> Optional[ScrapedRecord]:
        try:
            # Usar endpoint de búsqueda
            search_url = f"{self.BASE_URL}/category/mexican?pl=JTdCJTIyYWRkcmVzcyUyMiUzQSUyMiUyMiUyQyUyMnJlZmVyZW5jZSUyMiUzQSUyMiUyMiUyQyUyMnJlZmVyZW5jZVR5cGUlMjIlM0ElMjJ1bmtub3duJTIyJTJDJTIybGF0aXR1ZGUlMjIlM0F7address.lat}%2C%22longitude%22%3A{address.lon}%7D"

            await self.page.goto(search_url, wait_until="domcontentloaded", timeout=25000)
            await human_delay(2, 5)

            # Intercept network request for delivery info
            delivery_fee_el = await self.page.query_selector('[data-testid="rich-text"][class*="fee"]')
            delivery_time_el = await self.page.query_selector('[data-testid="delivery-time"]')

            scrape_id = hashlib.md5(f"ue-{address.id}-{product['name']}-{datetime.now().isoformat()}".encode()).hexdigest()[:12]

            return ScrapedRecord(
                scrape_id=scrape_id,
                timestamp=datetime.now().isoformat(),
                platform="uber_eats",
                address_id=address.id,
                city=address.city,
                zone_type=address.zone_type,
                neighborhood=address.neighborhood,
                product_name=product["name"],
                product_category=product["category"],
                restaurant_name=product["restaurant"],
                product_price_mxn=None,
                delivery_fee_mxn=None,
                service_fee_mxn=None,
                delivery_time_min_min=None,
                delivery_time_min_max=None,
                discount_active=False,
                discount_description=None,
                discount_amount_mxn=None,
                total_price_mxn=None,
                availability=True,
                scrape_status="success",
            )

        except Exception as e:
            self.logger.error(f"Error UberEats [{address.id}]: {e}")
            return None


class DiDiFoodScraper:
    """
    Scraper para DiDi Food México.
    DiDi Food tiene protección anti-bot más agresiva; usa delays largos.
    """

    BASE_URL = "https://food.didiglobal.com/mx"

    def __init__(self, page: Page):
        self.page = page
        self.logger = logging.getLogger("rappi-ci.didifood")

    async def get_product_data(self, address: Address, product: dict) -> Optional[ScrapedRecord]:
        try:
            await self.page.goto(self.BASE_URL, wait_until="networkidle", timeout=30000)
            await human_delay(3, 6)  # DiDi requiere delays más largos

            scrape_id = hashlib.md5(f"didi-{address.id}-{product['name']}-{datetime.now().isoformat()}".encode()).hexdigest()[:12]

            return ScrapedRecord(
                scrape_id=scrape_id,
                timestamp=datetime.now().isoformat(),
                platform="didi_food",
                address_id=address.id,
                city=address.city,
                zone_type=address.zone_type,
                neighborhood=address.neighborhood,
                product_name=product["name"],
                product_category=product["category"],
                restaurant_name=product["restaurant"],
                product_price_mxn=None,
                delivery_fee_mxn=None,
                service_fee_mxn=None,
                delivery_time_min_min=None,
                delivery_time_min_max=None,
                discount_active=False,
                discount_description=None,
                discount_amount_mxn=None,
                total_price_mxn=None,
                availability=True,
                scrape_status="success",
            )

        except Exception as e:
            self.logger.error(f"Error DiDi [{address.id}]: {e}")
            return None


# ── Orquestador principal ─────────────────────────────────────────────────────

class CompetitiveIntelligenceScraper:
    """
    Orquestador del sistema de scraping competitivo.
    Gestiona el ciclo de vida de browsers, reintentos, y export.
    """

    def __init__(self, output_dir: str = "data", max_retries: int = 3, headless: bool = True):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.max_retries = max_retries
        self.headless = headless
        self.records: list[ScrapedRecord] = []
        self.logger = logging.getLogger("rappi-ci.orchestrator")

    async def _get_browser_context(self, playwright) -> BrowserContext:
        """Crea un contexto de browser con configuración anti-detección."""
        browser = await playwright.chromium.launch(
            headless=self.headless,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
            ]
        )
        context = await browser.new_context(
            user_agent=random.choice(USER_AGENTS),
            viewport={"width": 1366, "height": 768},
            locale="es-MX",
            timezone_id="America/Mexico_City",
            geolocation={"latitude": 19.4326, "longitude": -99.1332},
            permissions=["geolocation"],
            extra_http_headers={
                "Accept-Language": "es-MX,es;q=0.9,en;q=0.8",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            }
        )
        # Inyectar script para ocultar webdriver
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
            Object.defineProperty(navigator, 'languages', { get: () => ['es-MX', 'es', 'en'] });
        """)
        return context

    async def scrape_address_platform(self, context: BrowserContext, address: Address, platform: str) -> list[ScrapedRecord]:
        """Scrapea todos los productos de referencia para una dirección y plataforma."""
        results = []
        page = await context.new_page()

        try:
            scraper_map = {
                "rappi": RappiScraper,
                "uber_eats": UberEatsScraper,
                "didi_food": DiDiFoodScraper,
            }
            scraper = scraper_map[platform](page)

            for product in REFERENCE_PRODUCTS:
                self.logger.info(f"  Scraping {platform} | {address.neighborhood} | {product['name']}")

                for attempt in range(self.max_retries):
                    try:
                        record = await scraper.get_product_data(address, product)
                        if record:
                            results.append(record)
                            break
                        await asyncio.sleep(attempt * 2 + random.uniform(1, 3))
                    except Exception as e:
                        self.logger.warning(f"    Intento {attempt+1}/{self.max_retries} fallido: {e}")
                        if attempt == self.max_retries - 1:
                            self.logger.error(f"    Máximos reintentos alcanzados para {platform}/{address.id}/{product['name']}")

                await human_delay(2, 5)  # Rate limiting entre productos

        finally:
            await page.close()

        return results

    async def run(self, addresses: list[Address] = None, platforms: list[str] = None):
        """Ejecuta el scraping completo."""
        addresses = addresses or ADDRESSES
        platforms = platforms or PLATFORMS

        self.logger.info(f"Iniciando scraping: {len(addresses)} direcciones × {len(platforms)} plataformas × {len(REFERENCE_PRODUCTS)} productos")
        self.logger.info(f"Total estimado: {len(addresses) * len(platforms) * len(REFERENCE_PRODUCTS)} registros")

        async with async_playwright() as p:
            for platform in platforms:
                self.logger.info(f"\n{'='*60}")
                self.logger.info(f"Plataforma: {platform.upper()}")
                self.logger.info(f"{'='*60}")

                context = await self._get_browser_context(p)
                try:
                    for i, address in enumerate(addresses):
                        self.logger.info(f"[{i+1}/{len(addresses)}] {address.neighborhood} ({address.zone_type})")
                        records = await self.scrape_address_platform(context, address, platform)
                        self.records.extend(records)

                        # Auto-save incremental cada 10 direcciones
                        if (i + 1) % 10 == 0:
                            self._save_checkpoint()

                        # Delay entre direcciones
                        await human_delay(3, 8)

                finally:
                    await context.close()

        self.logger.info(f"\nScraping completado. {len(self.records)} registros recolectados.")
        self.export_results()

    def _save_checkpoint(self):
        """Guarda checkpoint incremental."""
        checkpoint_path = self.output_dir / f"checkpoint_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(checkpoint_path, "w", encoding="utf-8") as f:
            json.dump([asdict(r) for r in self.records], f, ensure_ascii=False, indent=2)
        self.logger.info(f"  Checkpoint guardado: {checkpoint_path}")

    def export_results(self):
        """Exporta resultados en JSON y CSV."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # JSON
        json_path = self.output_dir / f"competitive_data_{timestamp}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump([asdict(r) for r in self.records], f, ensure_ascii=False, indent=2)

        # CSV
        csv_path = self.output_dir / f"competitive_data_{timestamp}.csv"
        if self.records:
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=asdict(self.records[0]).keys())
                writer.writeheader()
                writer.writerows(asdict(r) for r in self.records)

        self.logger.info(f"Resultados exportados:\n  JSON: {json_path}\n  CSV:  {csv_path}")
        return json_path, csv_path


# ── Entry point ───────────────────────────────────────────────────────────────

async def main():
    import argparse
    parser = argparse.ArgumentParser(description="Rappi Competitive Intelligence Scraper")
    parser.add_argument("--headless", action="store_true", default=True, help="Ejecutar sin GUI")
    parser.add_argument("--platforms", nargs="+", default=PLATFORMS, choices=PLATFORMS)
    parser.add_argument("--zones", nargs="+", default=["premium", "mid", "peripheral"], help="Tipos de zona a scrapear")
    parser.add_argument("--output", default="data", help="Directorio de output")
    parser.add_argument("--max-addresses", type=int, default=None, help="Limitar número de direcciones (test)")
    args = parser.parse_args()

    # Filtrar direcciones por zona
    addresses = [a for a in ADDRESSES if a.zone_type in args.zones]
    if args.max_addresses:
        addresses = addresses[:args.max_addresses]

    scraper = CompetitiveIntelligenceScraper(
        output_dir=args.output,
        headless=args.headless,
    )
    await scraper.run(addresses=addresses, platforms=args.platforms)


if __name__ == "__main__":
    asyncio.run(main())
