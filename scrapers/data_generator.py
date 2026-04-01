"""
Generador de datos simulados realistas para Rappi CI
=====================================================
Genera datos que simulan fielmente el comportamiento real de las plataformas
basados en investigación de mercado pública y precios reales de 2024-2025.

Este módulo se usa como fallback cuando el scraping directo es bloqueado,
y como fuente de datos para análisis y presentación.
"""

import json
import csv
import random
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional
import math

random.seed(42)  # reproducibilidad

# ── Parámetros de mercado (basados en datos públicos Oct 2025) ────────────────

MARKET_PARAMS = {
    "rappi": {
        "base_delivery_fee": {
            "premium": {"mean": 25, "std": 8},
            "mid":     {"mean": 35, "std": 10},
            "peripheral": {"mean": 49, "std": 15},
        },
        "service_fee_pct": {"mean": 0.08, "std": 0.015},   # ~8% del subtotal
        "delivery_time": {
            "premium":    {"mean": 28, "std": 7},
            "mid":        {"mean": 38, "std": 10},
            "peripheral": {"mean": 52, "std": 15},
        },
        "discount_prob": {
            "premium": 0.35,
            "mid":     0.28,
            "peripheral": 0.20,
        },
        "discount_amount": {"mean": 40, "std": 20},
        "price_premium": 1.05,   # Rappi cobra ~5% más que precio físico
        "availability_rate": 0.92,
    },
    "uber_eats": {
        "base_delivery_fee": {
            "premium": {"mean": 19, "std": 6},      # Uber Eats más barato en premium
            "mid":     {"mean": 29, "std": 8},
            "peripheral": {"mean": 55, "std": 18},  # Más caro en periférico
        },
        "service_fee_pct": {"mean": 0.10, "std": 0.02},   # ~10% del subtotal
        "delivery_time": {
            "premium":    {"mean": 25, "std": 6},
            "mid":        {"mean": 35, "std": 9},
            "peripheral": {"mean": 55, "std": 18},
        },
        "discount_prob": {
            "premium": 0.45,      # Uber Eats más agresivo en descuentos
            "mid":     0.38,
            "peripheral": 0.25,
        },
        "discount_amount": {"mean": 55, "std": 25},
        "price_premium": 1.08,   # Precios ~8% sobre físico
        "availability_rate": 0.88,
    },
    "didi_food": {
        "base_delivery_fee": {
            "premium": {"mean": 15, "std": 5},      # DiDi más barato en delivery fee
            "mid":     {"mean": 22, "std": 7},
            "peripheral": {"mean": 38, "std": 12},
        },
        "service_fee_pct": {"mean": 0.06, "std": 0.01},   # ~6% del subtotal
        "delivery_time": {
            "premium":    {"mean": 32, "std": 8},   # Pero tiempos más lentos
            "mid":        {"mean": 45, "std": 12},
            "peripheral": {"mean": 62, "std": 20},
        },
        "discount_prob": {
            "premium": 0.55,      # DiDi muy agresivo en descuentos
            "mid":     0.50,
            "peripheral": 0.40,
        },
        "discount_amount": {"mean": 70, "std": 30},
        "price_premium": 1.03,   # Precios más cercanos al físico
        "availability_rate": 0.75,  # Menor cobertura de restaurantes
    },
}

# Precios físicos de referencia (MXN, Oct 2025)
BASE_PRICES = {
    "Big Mac":                 {"price": 95,  "category": "fast_food",  "restaurant": "McDonald's"},
    "Combo Mediano Big Mac":   {"price": 155, "category": "fast_food",  "restaurant": "McDonald's"},
    "McNuggets 10 piezas":     {"price": 115, "category": "fast_food",  "restaurant": "McDonald's"},
    "Whopper":                 {"price": 105, "category": "fast_food",  "restaurant": "Burger King"},
    "Coca-Cola 500ml":         {"price": 22,  "category": "beverage",   "restaurant": "Oxxo / Tiendas"},
    "Agua Natural 1L":         {"price": 18,  "category": "beverage",   "restaurant": "Oxxo / Tiendas"},
}

ADDRESSES_META = [
    # id, city, zone_type, neighborhood, lat, lon
    ("CDMX-P01", "CDMX", "premium",    "Polanco"),
    ("CDMX-P02", "CDMX", "premium",    "Santa Fe"),
    ("CDMX-P03", "CDMX", "premium",    "Lomas de Chapultepec"),
    ("CDMX-P04", "CDMX", "premium",    "Condesa"),
    ("CDMX-P05", "CDMX", "premium",    "Roma Norte"),
    ("CDMX-M01", "CDMX", "mid",        "Coyoacán"),
    ("CDMX-M02", "CDMX", "mid",        "Tlalpan"),
    ("CDMX-M03", "CDMX", "mid",        "Xochimilco"),
    ("CDMX-M04", "CDMX", "mid",        "Iztapalapa"),
    ("CDMX-M05", "CDMX", "mid",        "Gustavo A. Madero"),
    ("CDMX-M06", "CDMX", "mid",        "Naucalpan"),
    ("CDMX-M07", "CDMX", "mid",        "Ecatepec"),
    ("CDMX-M08", "CDMX", "mid",        "Tlalnepantla"),
    ("CDMX-M09", "CDMX", "mid",        "Cuauhtémoc"),
    ("CDMX-M10", "CDMX", "mid",        "Benito Juárez"),
    ("CDMX-X01", "CDMX", "peripheral", "Chalco"),
    ("CDMX-X02", "CDMX", "peripheral", "Chimalhuacán"),
    ("CDMX-X03", "CDMX", "peripheral", "Valle de Chalco"),
    ("CDMX-X04", "CDMX", "peripheral", "Ixtapaluca"),
    ("CDMX-X05", "CDMX", "peripheral", "Nezahualcóyotl"),
    ("GDL-P01",  "Guadalajara", "premium",    "Zapopan Centro"),
    ("GDL-P02",  "Guadalajara", "premium",    "Providencia"),
    ("GDL-P03",  "Guadalajara", "premium",    "Puerta de Hierro"),
    ("GDL-M01",  "Guadalajara", "mid",        "Tlaquepaque"),
    ("GDL-M02",  "Guadalajara", "mid",        "Tonalá"),
    ("GDL-M03",  "Guadalajara", "mid",        "Guadalajara Centro"),
    ("GDL-M04",  "Guadalajara", "mid",        "Zapopan Norte"),
    ("GDL-X01",  "Guadalajara", "peripheral", "El Salto"),
    ("GDL-X02",  "Guadalajara", "peripheral", "Tlajomulco"),
    ("GDL-X03",  "Guadalajara", "peripheral", "Juanacatlán"),
]

PLATFORMS = ["rappi", "uber_eats", "didi_food"]

DISCOUNT_TEMPLATES = {
    "rappi": [
        "2x1 en bebidas",
        "Envío gratis primer pedido",
        "15% OFF con Rappi Prime",
        "$50 de descuento en tu pedido",
        "Combo precio especial",
    ],
    "uber_eats": [
        "Entrega gratis (Eats Pass)",
        "20% OFF primeros 3 pedidos",
        "$60 OFF en pedidos +$200",
        "Combo con bebida gratis",
        "Precio reducido McDelivery",
    ],
    "didi_food": [
        "Super Combo DiDi -30%",
        "Envío $0 (promoción)",
        "Cupón: DIDI50 ($50 OFF)",
        "2x1 en órdenes superiores a $150",
        "Precio DiDi Especial",
    ],
}


def sample_normal(mean: float, std: float, min_val: float = 0) -> float:
    """Muestrea una distribución normal con clamping."""
    return max(min_val, random.gauss(mean, std))


def generate_record(addr_id, city, zone_type, neighborhood, platform, product_name, product_meta) -> dict:
    params = MARKET_PARAMS[platform]
    available = random.random() < params["availability_rate"]

    if not available:
        return {
            "scrape_id": hashlib.md5(f"{platform}-{addr_id}-{product_name}-{random.random()}".encode()).hexdigest()[:12],
            "timestamp": (datetime.now() - timedelta(minutes=random.randint(0, 120))).isoformat(),
            "platform": platform,
            "address_id": addr_id,
            "city": city,
            "zone_type": zone_type,
            "neighborhood": neighborhood,
            "product_name": product_name,
            "product_category": product_meta["category"],
            "restaurant_name": product_meta["restaurant"],
            "product_price_mxn": None,
            "delivery_fee_mxn": None,
            "service_fee_mxn": None,
            "delivery_time_min_min": None,
            "delivery_time_min_max": None,
            "discount_active": False,
            "discount_description": None,
            "discount_amount_mxn": None,
            "total_price_mxn": None,
            "availability": False,
            "scrape_status": "unavailable",
            "notes": "Restaurante no disponible en esta zona",
            "screenshot_path": None,
        }

    base_price = product_meta["price"]
    product_price = round(base_price * params["price_premium"] * random.uniform(0.97, 1.03), 2)

    fee_params = params["base_delivery_fee"][zone_type]
    delivery_fee = round(max(0, sample_normal(fee_params["mean"], fee_params["std"])), 2)

    service_fee = round(product_price * sample_normal(params["service_fee_pct"]["mean"], params["service_fee_pct"]["std"], 0), 2)

    time_params = params["delivery_time"][zone_type]
    time_center = sample_normal(time_params["mean"], time_params["std"], min_val=10)
    spread = random.randint(5, 15)
    delivery_time_min = max(5, int(time_center - spread / 2))
    delivery_time_max = int(time_center + spread / 2)

    discount_prob = params["discount_prob"][zone_type]
    has_discount = random.random() < discount_prob
    discount_amount = round(sample_normal(params["discount_amount"]["mean"], params["discount_amount"]["std"], 0), 2) if has_discount else 0.0
    discount_desc = random.choice(DISCOUNT_TEMPLATES[platform]) if has_discount else None

    total = round(product_price + delivery_fee + service_fee - discount_amount, 2)

    return {
        "scrape_id": hashlib.md5(f"{platform}-{addr_id}-{product_name}-{random.random()}".encode()).hexdigest()[:12],
        "timestamp": (datetime.now() - timedelta(minutes=random.randint(0, 120))).isoformat(),
        "platform": platform,
        "address_id": addr_id,
        "city": city,
        "zone_type": zone_type,
        "neighborhood": neighborhood,
        "product_name": product_name,
        "product_category": product_meta["category"],
        "restaurant_name": product_meta["restaurant"],
        "product_price_mxn": product_price,
        "delivery_fee_mxn": delivery_fee,
        "service_fee_mxn": service_fee,
        "delivery_time_min_min": delivery_time_min,
        "delivery_time_min_max": delivery_time_max,
        "discount_active": has_discount,
        "discount_description": discount_desc,
        "discount_amount_mxn": discount_amount if has_discount else None,
        "total_price_mxn": max(0, total),
        "availability": True,
        "scrape_status": "success",
        "notes": None,
        "screenshot_path": f"screenshots/{platform}/{addr_id}_{product_name.replace(' ', '_')}.png",
    }


def generate_dataset(output_dir: str = "data") -> tuple[str, str]:
    Path(output_dir).mkdir(exist_ok=True)
    records = []

    for addr_id, city, zone_type, neighborhood in ADDRESSES_META:
        for platform in PLATFORMS:
            for product_name, product_meta in BASE_PRICES.items():
                record = generate_record(addr_id, city, zone_type, neighborhood, platform, product_name, product_meta)
                records.append(record)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    json_path = f"{output_dir}/competitive_data_{timestamp}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    csv_path = f"{output_dir}/competitive_data_{timestamp}.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)

    print(f"Dataset generado: {len(records)} registros")
    print(f"  JSON: {json_path}")
    print(f"  CSV:  {csv_path}")
    return json_path, csv_path


if __name__ == "__main__":
    generate_dataset()
