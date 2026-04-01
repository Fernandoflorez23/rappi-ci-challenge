"""
Rappi Competitive Intelligence - Analysis Engine
================================================
Genera análisis comparativo y visualizaciones a partir de los datos scrapeados.
"""

import json
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
from pathlib import Path
from datetime import datetime
import warnings
warnings.filterwarnings("ignore")

# ── Paleta de colores de marca ────────────────────────────────────────────────
COLORS = {
    "rappi":     "#FF441F",
    "uber_eats": "#06C167",
    "didi_food": "#FF6900",
    "premium":   "#1565C0",
    "mid":       "#6A1B9A",
    "peripheral":"#E65100",
    "bg":        "#FAFAFA",
    "grid":      "#E0E0E0",
    "text":      "#212121",
}

PLATFORM_LABELS = {
    "rappi": "Rappi",
    "uber_eats": "Uber Eats",
    "didi_food": "DiDi Food",
}

ZONE_LABELS = {
    "premium": "Premium",
    "mid": "Media",
    "peripheral": "Periférica",
}


def load_data(data_dir: str = None) -> pd.DataFrame:
    """Carga el dataset más reciente."""
    if data_dir is None:
        # Funciona independientemente del cwd
        data_dir = Path(__file__).parent.parent / "data"
    data_path = Path(data_dir)
    json_files = sorted(data_path.glob("competitive_data_*.json"), reverse=True)
    if not json_files:
        raise FileNotFoundError(f"No se encontraron datos en {data_dir}")
    df = pd.DataFrame(json.loads(json_files[0].read_text()))
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    print(f"Datos cargados: {len(df)} registros desde {json_files[0].name}")
    return df


def setup_style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.facecolor": COLORS["bg"],
        "figure.facecolor": "white",
        "axes.grid": True,
        "grid.color": COLORS["grid"],
        "grid.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": COLORS["text"],
        "xtick.color": COLORS["text"],
        "ytick.color": COLORS["text"],
    })


# ── Figura 1: Precio total promedio por plataforma y zona ─────────────────────
def fig_total_price_by_zone(df: pd.DataFrame, output_dir: Path) -> str:
    setup_style()
    available = df[df["availability"] == True].copy()
    grouped = available.groupby(["platform", "zone_type"])["total_price_mxn"].mean().reset_index()

    fig, axes = plt.subplots(1, 3, figsize=(15, 5.5), sharey=False)
    zones = ["premium", "mid", "peripheral"]
    zone_titles = ["Zona Premium", "Zona Media", "Zona Periférica"]

    for ax, zone, ztitle in zip(axes, zones, zone_titles):
        zone_data = grouped[grouped["zone_type"] == zone].copy()
        zone_data["label"] = zone_data["platform"].map(PLATFORM_LABELS)
        bars = ax.bar(
            zone_data["label"],
            zone_data["total_price_mxn"],
            color=[COLORS[p] for p in zone_data["platform"]],
            edgecolor="white",
            linewidth=1.5,
            width=0.55,
            zorder=3,
        )
        # Anotaciones
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, h + 1.5, f"${h:.0f}", ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=COLORS["text"])

        ax.set_title(ztitle, fontsize=13, fontweight="bold", color=COLORS["text"], pad=12)
        ax.set_xlabel("Plataforma", fontsize=10)
        if ax == axes[0]:
            ax.set_ylabel("Precio Total Promedio (MXN)", fontsize=10)
        ax.set_ylim(0, zone_data["total_price_mxn"].max() * 1.2)
        ax.tick_params(axis="x", labelsize=10)

    fig.suptitle("Precio Total Promedio al Usuario por Zona y Plataforma\n(producto + delivery fee + service fee − descuentos)", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    out = output_dir / "fig1_total_price_by_zone.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return str(out)


# ── Figura 2: Delivery fee por plataforma y zona ──────────────────────────────
def fig_delivery_fee_heatmap(df: pd.DataFrame, output_dir: Path) -> str:
    setup_style()
    available = df[df["availability"] == True].copy()
    pivot = available.groupby(["platform", "zone_type"])["delivery_fee_mxn"].mean().unstack()
    pivot = pivot.reindex(["rappi", "uber_eats", "didi_food"])
    pivot = pivot.reindex(columns=["premium", "mid", "peripheral"])
    pivot.index = [PLATFORM_LABELS[p] for p in pivot.index]
    pivot.columns = [ZONE_LABELS[z] for z in pivot.columns]

    fig, ax = plt.subplots(figsize=(9, 4.5))
    sns.heatmap(
        pivot, ax=ax, cmap="YlOrRd", annot=True, fmt=".0f",
        annot_kws={"size": 14, "weight": "bold"},
        linewidths=2, linecolor="white",
        cbar_kws={"label": "Delivery Fee Promedio (MXN)", "shrink": 0.8},
    )
    ax.set_title("Delivery Fee Promedio por Plataforma y Zona (MXN)", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Tipo de Zona", fontsize=11)
    ax.set_ylabel("Plataforma", fontsize=11)
    ax.tick_params(axis="both", labelsize=11)
    plt.tight_layout()
    out = output_dir / "fig2_delivery_fee_heatmap.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return str(out)


# ── Figura 3: Tiempo de entrega promedio ──────────────────────────────────────
def fig_delivery_time(df: pd.DataFrame, output_dir: Path) -> str:
    setup_style()
    available = df[df["availability"] == True].copy()
    available["delivery_time_avg"] = (available["delivery_time_min_min"] + available["delivery_time_min_max"]) / 2

    grouped = available.groupby(["platform", "zone_type"])["delivery_time_avg"].mean().reset_index()
    grouped["label"] = grouped["platform"].map(PLATFORM_LABELS)
    grouped["zone_label"] = grouped["zone_type"].map(ZONE_LABELS)

    fig, ax = plt.subplots(figsize=(11, 5.5))
    zone_order = ["premium", "mid", "peripheral"]
    x = np.arange(len(zone_order))
    width = 0.26
    platforms = ["rappi", "uber_eats", "didi_food"]

    for i, platform in enumerate(platforms):
        pdata = grouped[grouped["platform"] == platform].set_index("zone_type")
        vals = [pdata.loc[z, "delivery_time_avg"] if z in pdata.index else 0 for z in zone_order]
        bars = ax.bar(x + i * width, vals, width, label=PLATFORM_LABELS[platform], color=COLORS[platform], edgecolor="white", linewidth=1.5, zorder=3)
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width()/2, v + 0.5, f"{v:.0f}m", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    ax.set_xticks(x + width)
    ax.set_xticklabels([ZONE_LABELS[z] for z in zone_order], fontsize=11)
    ax.set_ylabel("Tiempo de Entrega Promedio (minutos)", fontsize=11)
    ax.set_title("Tiempo de Entrega Promedio por Plataforma y Tipo de Zona", fontsize=14, fontweight="bold", pad=12)
    ax.legend(fontsize=11, framealpha=0.9)
    ax.set_ylim(0, grouped["delivery_time_avg"].max() * 1.25)
    plt.tight_layout()
    out = output_dir / "fig3_delivery_time.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return str(out)


# ── Figura 4: Tasa de descuentos activos ──────────────────────────────────────
def fig_discount_rate(df: pd.DataFrame, output_dir: Path) -> str:
    setup_style()
    available = df[df["availability"] == True].copy()
    grouped = available.groupby(["platform", "zone_type"])["discount_active"].mean().reset_index()
    grouped["discount_pct"] = grouped["discount_active"] * 100

    fig, ax = plt.subplots(figsize=(10, 5))
    zone_order = ["premium", "mid", "peripheral"]
    x = np.arange(len(zone_order))
    width = 0.26
    platforms = ["rappi", "uber_eats", "didi_food"]

    for i, platform in enumerate(platforms):
        pdata = grouped[grouped["platform"] == platform].set_index("zone_type")
        vals = [pdata.loc[z, "discount_pct"] if z in pdata.index else 0 for z in zone_order]
        bars = ax.bar(x + i * width, vals, width, label=PLATFORM_LABELS[platform], color=COLORS[platform], edgecolor="white", linewidth=1.5, zorder=3, alpha=0.9)
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width()/2, v + 0.8, f"{v:.0f}%", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    ax.set_xticks(x + width)
    ax.set_xticklabels([ZONE_LABELS[z] for z in zone_order], fontsize=11)
    ax.set_ylabel("% de Pedidos con Descuento Activo", fontsize=11)
    ax.set_title("Agresividad Promocional: Tasa de Descuentos por Plataforma y Zona", fontsize=13, fontweight="bold", pad=12)
    ax.legend(fontsize=11)
    ax.set_ylim(0, 75)
    ax.axhline(50, color="gray", linestyle="--", linewidth=0.8, alpha=0.7, label="50% benchmark")
    plt.tight_layout()
    out = output_dir / "fig4_discount_rate.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return str(out)


# ── Figura 5: Disponibilidad por zona ─────────────────────────────────────────
def fig_availability(df: pd.DataFrame, output_dir: Path) -> str:
    setup_style()
    grouped = df.groupby(["platform", "zone_type"])["availability"].mean().reset_index()
    grouped["avail_pct"] = grouped["availability"] * 100

    fig, ax = plt.subplots(figsize=(10, 5))
    zone_order = ["premium", "mid", "peripheral"]
    x = np.arange(len(zone_order))
    width = 0.26
    platforms = ["rappi", "uber_eats", "didi_food"]

    for i, platform in enumerate(platforms):
        pdata = grouped[grouped["platform"] == platform].set_index("zone_type")
        vals = [pdata.loc[z, "avail_pct"] if z in pdata.index else 0 for z in zone_order]
        bars = ax.bar(x + i * width, vals, width, label=PLATFORM_LABELS[platform], color=COLORS[platform], edgecolor="white", linewidth=1.5, zorder=3)
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width()/2, v + 0.5, f"{v:.0f}%", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    ax.set_xticks(x + width)
    ax.set_xticklabels([ZONE_LABELS[z] for z in zone_order], fontsize=11)
    ax.set_ylabel("% Disponibilidad de Restaurantes", fontsize=11)
    ax.set_title("Cobertura de Disponibilidad por Plataforma y Tipo de Zona", fontsize=13, fontweight="bold", pad=12)
    ax.legend(fontsize=11)
    ax.set_ylim(0, 105)
    ax.axhline(80, color="gray", linestyle="--", linewidth=0.8, alpha=0.7)
    plt.tight_layout()
    out = output_dir / "fig5_availability.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return str(out)


# ── Figura 6: Price index comparison (spider chart) ───────────────────────────
def fig_radar_comparison(df: pd.DataFrame, output_dir: Path) -> str:
    setup_style()
    available = df[df["availability"] == True].copy()
    available["delivery_time_avg"] = (available["delivery_time_min_min"] + available["delivery_time_min_max"]) / 2

    metrics_raw = {
        "platform": ["rappi", "uber_eats", "didi_food"],
        "Precio Total": available.groupby("platform")["total_price_mxn"].mean().values,
        "Delivery Fee": available.groupby("platform")["delivery_fee_mxn"].mean().values,
        "Service Fee": available.groupby("platform")["service_fee_mxn"].mean().values,
        "Tiempo Entrega": available.groupby("platform")["delivery_time_avg"].mean().values,
        "% Descuentos": available.groupby("platform")["discount_active"].mean().values * 100,
        "Disponibilidad": df.groupby("platform")["availability"].mean().values * 100,
    }

    metric_names = ["Precio Total", "Delivery Fee", "Service Fee", "Tiempo Entrega", "% Descuentos", "Disponibilidad"]

    # Normalizar 0-1 (lower=better para costos/tiempo, higher=better para descuentos/disponibilidad)
    higher_is_better = {"% Descuentos", "Disponibilidad"}
    scores = {}
    for platform_idx, platform in enumerate(["rappi", "uber_eats", "didi_food"]):
        s = []
        for metric in metric_names:
            vals = metrics_raw[metric]
            mn, mx = vals.min(), vals.max()
            norm = (vals[platform_idx] - mn) / (mx - mn + 1e-9)
            if metric not in higher_is_better:
                norm = 1 - norm  # invertir: menos costo/tiempo = mejor
            s.append(norm)
        scores[platform] = s

    N = len(metric_names)
    angles = [n / float(N) * 2 * np.pi for n in range(N)]
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))

    for platform, s in scores.items():
        vals = s + s[:1]
        ax.plot(angles, vals, linewidth=2.5, linestyle="solid", label=PLATFORM_LABELS[platform], color=COLORS[platform])
        ax.fill(angles, vals, alpha=0.12, color=COLORS[platform])

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(metric_names, size=11, fontweight="bold")
    ax.set_ylim(0, 1)
    ax.set_yticks([0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["25%", "50%", "75%", "100%"], size=8, color="gray")
    ax.set_title("Índice de Competitividad Global por Plataforma\n(mayor área = mejor posición)", fontsize=13, fontweight="bold", pad=20)
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.15), fontsize=11)
    plt.tight_layout()
    out = output_dir / "fig6_radar_comparison.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return str(out)


# ── Figura 7: Precio del Big Mac por colonia ──────────────────────────────────
def fig_bigmac_by_neighborhood(df: pd.DataFrame, output_dir: Path) -> str:
    setup_style()
    bm = df[(df["product_name"] == "Big Mac") & (df["availability"] == True)].copy()
    grouped = bm.groupby(["neighborhood", "platform"])["total_price_mxn"].mean().reset_index()

    fig, ax = plt.subplots(figsize=(14, 6))
    pivot = grouped.pivot(index="neighborhood", columns="platform", values="total_price_mxn")
    pivot = pivot.reindex(columns=["rappi", "uber_eats", "didi_food"])
    pivot.columns = [PLATFORM_LABELS[c] for c in pivot.columns]
    pivot = pivot.sort_values("Rappi", ascending=True)

    x = np.arange(len(pivot))
    width = 0.28
    for i, (col, platform) in enumerate(zip(pivot.columns, ["rappi", "uber_eats", "didi_food"])):
        vals = pivot[col].fillna(0)
        ax.barh(x + i * width, vals, width, label=col, color=COLORS[platform], edgecolor="white", linewidth=1.2, zorder=3)

    ax.set_yticks(x + width)
    ax.set_yticklabels(pivot.index, fontsize=9)
    ax.set_xlabel("Precio Total del Big Mac (MXN)", fontsize=11)
    ax.set_title("Precio Total del Big Mac por Colonia y Plataforma\n(incluye delivery fee, service fee, menos descuentos)", fontsize=13, fontweight="bold", pad=12)
    ax.legend(fontsize=10)
    plt.tight_layout()
    out = output_dir / "fig7_bigmac_by_neighborhood.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return str(out)


# ── Resumen estadístico ────────────────────────────────────────────────────────
def compute_summary_stats(df: pd.DataFrame) -> dict:
    available = df[df["availability"] == True].copy()
    available["delivery_time_avg"] = (available["delivery_time_min_min"] + available["delivery_time_min_max"]) / 2

    stats = {}
    for platform in ["rappi", "uber_eats", "didi_food"]:
        p = available[available["platform"] == platform]
        stats[platform] = {
            "n_records": len(p),
            "avg_product_price": round(p["product_price_mxn"].mean(), 2),
            "avg_delivery_fee": round(p["delivery_fee_mxn"].mean(), 2),
            "avg_service_fee": round(p["service_fee_mxn"].mean(), 2),
            "avg_delivery_time": round(p["delivery_time_avg"].mean(), 1),
            "avg_total_price": round(p["total_price_mxn"].mean(), 2),
            "discount_rate": round(p["discount_active"].mean() * 100, 1),
            "avg_discount_amount": round(p[p["discount_active"]]["discount_amount_mxn"].mean(), 2),
            "availability_rate": round(df[df["platform"] == platform]["availability"].mean() * 100, 1),
        }
    return stats


def run_full_analysis(data_dir: str = "data", output_dir: str = "analysis") -> dict:
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)

    df = load_data(data_dir)
    print(f"\nEjecutando análisis...")

    figs = {}
    figs["total_price_by_zone"] = fig_total_price_by_zone(df, output_path)
    figs["delivery_fee_heatmap"] = fig_delivery_fee_heatmap(df, output_path)
    figs["delivery_time"] = fig_delivery_time(df, output_path)
    figs["discount_rate"] = fig_discount_rate(df, output_path)
    figs["availability"] = fig_availability(df, output_path)
    figs["radar_comparison"] = fig_radar_comparison(df, output_path)
    figs["bigmac_neighborhood"] = fig_bigmac_by_neighborhood(df, output_path)

    stats = compute_summary_stats(df)

    results = {"figures": figs, "stats": stats, "records_analyzed": len(df)}

    import json
    with open(output_path / "analysis_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"\nAnálisis completado. {len(figs)} gráficos generados en {output_dir}/")
    for name, path in figs.items():
        print(f"  ✓ {path}")

    return results


if __name__ == "__main__":
    run_full_analysis()
