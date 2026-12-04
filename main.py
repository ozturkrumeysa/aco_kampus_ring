import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from config import (
    DEFAULT_ALPHA,
    DEFAULT_BETA,
    DEFAULT_EVAPORATION,
    DEFAULT_NUM_ANTS,
    DEFAULT_NUM_ITERATIONS,
    DEFAULT_Q,
)
from core.ant_algorithm import run_aco
from core.matrix_utils import build_distance_matrix, fetch_coordinates
from data.coordinates import CAMPUS_STOPS
from visual.plotting import create_route_map, plot_convergence, plot_route_static


st.set_page_config(
    page_title="Kampüs Ring Optimizasyonu (ACO)",
    page_icon="🚌",
    layout="wide",
)

st.title("🚌 Kampüs İçi Ring Otobüsü Rota Optimizasyonu")
st.caption(
    "Senaryo 7 — Karınca Kolonisi Algoritması (ACO) ve Google Maps API ile 10 kampüs durağı için en kısa ring turu"
)


@st.cache_data(show_spinner="Google Maps API üzerinden durak koordinatları ve sürüş mesafeleri alınıyor...")
def load_campus_data():
    stop_coords = fetch_coordinates(CAMPUS_STOPS)
    distance_matrix, duration_matrix = build_distance_matrix(stop_coords)
    return stop_coords, distance_matrix, duration_matrix


# Sol Kenar Çubuğu: ACO Parametreleri
st.sidebar.header("ACO Parametreleri")

optimize_by = st.sidebar.radio(
    "Optimizasyon Kriteri",
    options=["Sürüş Mesafesi (km)", "Tahmini Süre (dk)"],
    index=0,
)

num_ants = st.sidebar.slider("Karınca Sayısı", min_value=5, max_value=100, value=DEFAULT_NUM_ANTS, step=5)
num_iterations = st.sidebar.slider("İterasyon Sayısı", min_value=10, max_value=200, value=DEFAULT_NUM_ITERATIONS, step=10)
alpha = st.sidebar.slider("Alpha (Feromon Önemi)", min_value=0.1, max_value=5.0, value=DEFAULT_ALPHA, step=0.1)
beta = st.sidebar.slider("Beta (Mesafe Önemi)", min_value=0.1, max_value=5.0, value=DEFAULT_BETA, step=0.1)
evaporation_rate = st.sidebar.slider("Buharlaşma Oranı (ρ)", min_value=0.1, max_value=0.9, value=DEFAULT_EVAPORATION, step=0.05)

run_button = st.sidebar.button("Optimizasyonu Başlat", type="primary", use_container_width=True)

# Google Maps verilerini yükle
try:
    stop_coords, distance_matrix, duration_matrix = load_campus_data()
except Exception as e:
    st.error(f"Google Maps API verisi alınamadı: {e}")
    st.info("`.env` dosyanıza geçerli bir `GOOGLE_MAPS_API_KEY` eklediğinizden ve Google Cloud'da Geocoding + Distance Matrix API servislerini etkinleştirdiğinizden emin olun.")
    st.stop()

# Duraklar tablosu
with st.expander("Kampüs Durakları ve Koordinatları (10 Durak)", expanded=False):
    df_stops = pd.DataFrame(stop_coords)
    df_stops.index = range(1, len(df_stops) + 1)
    df_stops.columns = ["Durak Adı", "Google Maps Adresi", "Enlem (Lat)", "Boylam (Lng)"]
    st.dataframe(df_stops, use_container_width=True)

# Algoritmayı çalıştır ve sonucu oturumda sakla
if run_button:
    cost_matrix = distance_matrix if optimize_by == "Sürüş Mesafesi (km)" else duration_matrix
    best_route, _, history = run_aco(
        cost_matrix=cost_matrix,
        num_ants=num_ants,
        num_iterations=num_iterations,
        alpha=alpha,
        beta=beta,
        evaporation_rate=evaporation_rate,
        q=DEFAULT_Q,
        start_node=0,
    )

    total_distance = sum(
        distance_matrix[best_route[k]][best_route[k + 1]] for k in range(len(best_route) - 1)
    )
    total_duration = sum(
        duration_matrix[best_route[k]][best_route[k + 1]] for k in range(len(best_route) - 1)
    )

    plot_route_static(stop_coords, best_route)

    st.session_state["result"] = {
        "best_route": best_route,
        "history": history,
        "total_distance": total_distance,
        "total_duration": total_duration,
        "optimize_by": optimize_by,
    }

# Sonuçları göster
if "result" in st.session_state:
    res = st.session_state["result"]
    best_route = res["best_route"]

    c1, c2, c3 = st.columns(3)
    c1.metric("En Kısa Toplam Mesafe", f"{res['total_distance']:.2f} km")
    c2.metric("Tahmini Ring Süresi", f"{res['total_duration']:.1f} dk")
    c3.metric("Ziyaret Edilen Durak", f"{len(stop_coords)} durak")

    route_names = " → ".join(stop_coords[idx]["name"] for idx in best_route)
    st.success(f"**Önerilen Ring Sırası:** {route_names}")

    col_map, col_chart = st.columns([1.2, 1])

    with col_map:
        st.subheader("Harita Üzerinde En Kısa Rota")
        route_map = create_route_map(stop_coords, best_route)
        st_folium(route_map, use_container_width=True, height=460, returned_objects=[])

    with col_chart:
        st.subheader("İterasyonlara Göre Mesafe Değişimi")
        ylabel = "En Kısa Mesafe (km)" if res["optimize_by"] == "Sürüş Mesafesi (km)" else "En Kısa Süre (dk)"
        fig = plot_convergence(res["history"], ylabel=ylabel)
        st.pyplot(fig)
else:
    st.info("Sol menüden ACO parametrelerini ayarlayıp **Optimizasyonu Başlat** butonuna tıklayın.")