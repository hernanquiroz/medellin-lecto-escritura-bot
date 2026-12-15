import streamlit as st
import pandas as pd
from db import init_db, fetch_metrics, fetch_users, USE_TURSO

st.set_page_config(page_title="Medellín LEO", layout="wide")
st.title("📚 Medellín LEO — Panel de progreso")

init_db()

metrics = fetch_metrics()
users = fetch_users()
df = metrics.merge(users, on="user_id", how="left").fillna(0) if not metrics.empty else metrics

if df.empty:
    st.warning("La base de datos está vacía o aún no hay interacciones.")
    st.info(f"Modo actual: {'Turso (remoto)' if USE_TURSO else 'SQLite local'}")
    st.stop()

c1, c2, c3 = st.columns(3)
c1.metric("Usuarios activos", len(df))
c2.metric("PPM promedio (proxy)", f"{df['ppm_promedio'].dropna().mean():.1f}" if df['ppm_promedio'].notna().any() else "—")
c3.metric("Puntaje crítico promedio", f"{df['critico_promedio'].dropna().mean():.2f} / 5" if df['critico_promedio'].notna().any() else "—")

col1, col2 = st.columns(2)
with col1:
    st.subheader("Fluidez lectora por usuario (PPM proxy)")
    st.bar_chart(df.set_index("user_id")["ppm_promedio"])
with col2:
    st.subheader("Pensamiento crítico vs. puntos")
    st.scatter_chart(df, x="critico_promedio", y="puntos" if "puntos" in df else "points", size="sesiones")

st.subheader("Tabla completa")
st.dataframe(df, use_container_width=True)
