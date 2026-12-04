import os
import folium
import matplotlib.pyplot as plt
import numpy as np


def create_route_map(stop_coords, best_route):
    """En kısa kampüs ring rotasını numaralı duraklarla Folium haritası üzerinde çizer."""
    center_lat = np.mean([s["lat"] for s in stop_coords])
    center_lng = np.mean([s["lng"] for s in stop_coords])

    m = folium.Map(
        location=[center_lat, center_lng],
        zoom_start=15,
        tiles="OpenStreetMap",
    )

    # Ring rota çizgisi
    route_points = [
        [stop_coords[idx]["lat"], stop_coords[idx]["lng"]] for idx in best_route
    ]
    folium.PolyLine(
        locations=route_points,
        color="#D81B60",
        weight=4,
        opacity=0.85,
        tooltip="En Kısa Ring Rotası",
    ).add_to(m)

    # Durakları ziyaret sırasına göre numaralı işaretçi olarak ekle
    for order, stop_idx in enumerate(best_route[:-1], start=1):
        stop = stop_coords[stop_idx]
        bg_color = "#880E4F" if order == 1 else "#EC407A"

        icon_html = f"""
        <div style="
            background-color: {bg_color};
            color: white;
            font-weight: bold;
            font-size: 12px;
            width: 26px;
            height: 26px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            border: 2px solid white;
            box-shadow: 0 1px 4px rgba(0,0,0,0.35);
        ">{order}</div>
        """

        folium.Marker(
            location=[stop["lat"], stop["lng"]],
            popup=f"<b>{order}. {stop['name']}</b><br>{stop['address']}",
            tooltip=f"{order}. {stop['name']}",
            icon=folium.DivIcon(html=icon_html),
        ).add_to(m)

    return m


def plot_convergence(history, ylabel="En Kısa Mesafe (km)", save_path="figure/convergence.png"):
    """İterasyonlara göre en kısa mesafe/süre değişimini çizer ve kaydeder."""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    iterations = range(1, len(history) + 1)

    ax.plot(iterations, history, color="#D81B60", linewidth=2.2, marker="o", markersize=3)
    ax.fill_between(iterations, history, color="#F8BBD0", alpha=0.25)
    ax.set_title("ACO Yakınsama Grafiği", fontsize=12, fontweight="bold")
    ax.set_xlabel("İterasyon")
    ax.set_ylabel(ylabel)
    ax.grid(True, linestyle="--", alpha=0.4)
    fig.tight_layout()

    fig.savefig(save_path, dpi=150)
    return fig


def plot_route_static(stop_coords, best_route, save_path="figure/rota.png"):
    """Bulunan en kısa rotayı statik grafik olarak figure/rota.png dosyasına kaydeder."""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)

    fig, ax = plt.subplots(figsize=(7, 5))
    lats = [stop_coords[i]["lat"] for i in best_route]
    lngs = [stop_coords[i]["lng"] for i in best_route]

    ax.plot(lngs, lats, color="#D81B60", linewidth=2, linestyle="-", zorder=1)
    ax.scatter(lngs[:-1], lats[:-1], color="#880E4F", s=70, zorder=2)

    for order, stop_idx in enumerate(best_route[:-1], start=1):
        s = stop_coords[stop_idx]
        ax.annotate(
            f"{order}. {s['name']}",
            (s["lng"], s["lat"]),
            textcoords="offset points",
            xytext=(6, 6),
            fontsize=8,
        )

    ax.set_title("Optimize Edilmiş Kampüs Ring Rotası", fontsize=12, fontweight="bold")
    ax.set_xlabel("Boylam (Longitude)")
    ax.set_ylabel("Enlem (Latitude)")
    ax.grid(True, linestyle="--", alpha=0.4)
    fig.tight_layout()

    fig.savefig(save_path, dpi=150)
    plt.close(fig)