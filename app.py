"""Panel de progreso. Streamlit Community Cloud (gratis)."""
import sqlite3
import pandas as pd
import streamlit as st
from db_turso import init_db, _connect, USE_TURSO, _turso_execute

init_db()

if USE_TURSO:
    cols, rows = _turso_execute("""
        SELECT
            user_id,
            AVG(CASE WHEN event='read_done' THEN ppm_proxy END) AS ppm_promedio,
            AVG(CASE WHEN event='answer' THEN critical_score END) AS critico_promedio,
            SUM(CASE WHEN event='answer' THEN 1 ELSE 0 END) AS sesiones
        FROM interactions
        GROUP BY user_id
    """)
    metrics = pd.DataFrame(rows, columns=cols)

    cols2, rows2 = _turso_execute(
        "SELECT user_id, points, streak, level FROM users"
    )
    users = pd.DataFrame(rows2, columns=cols2)
else:
    conn = _connect()
    metrics = pd.read_sql_query("""
        SELECT
            user_id,
            AVG(CASE WHEN event='read_done' THEN ppm_proxy END) AS ppm_promedio,
            AVG(CASE WHEN event='answer' THEN critical_score END) AS critico_promedio,
            SUM(CASE WHEN event='answer' THEN 1 ELSE 0 END) AS sesiones
        FROM interactions
        GROUP BY user_id
    """, conn)
    users = pd.read_sql_query(
        "SELECT user_id, points, streak, level FROM users", conn
    )
    conn.close()

df = metrics.merge(users, on="user_id", how="left").fillna(0)

if df.empty:
    st.warning(
        "La base de datos está vacía. Esto es normal si el bot aún no ha "
        "recibido mensajes, o si el panel y el bot no comparten la misma BD. "
        "Consulta el README para configurar Turso (BD compartida gratuita)."
    )
    st.info(
        "Mientras tanto puedes probar el bot localmente:\n"
        "`python whatsapp_bot.py` y envía mensajes con `curl`."
    )
else:
    c1, c2, c3 = st.columns(3)
    c1.metric("Usuarios activos", len(df))
    c2.metric("PPM promedio (proxy)", f"{df['ppm_promedio'].mean():.1f}")
    c3.metric("Puntaje crítico promedio", f"{df['critico_promedio'].mean():.2f} / 5")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Fluidez lectora por usuario (PPM proxy)")
        st.bar_chart(df.set_index("user_id")["ppm_promedio"])
    with col2:
        st.subheader("Pensamiento crítico vs. puntos")
        st.scatter_chart(df, x="critico_promedio", y="points", size="sesiones")

    st.subheader("Tabla completa")
    st.dataframe(df, use_container_width=True)

    st.caption(
        "PPM proxy = palabras del cuento ÷ minutos hasta responder LISTO. "
        "Puntaje crítico = rúbrica 0–5 (recontar + inferencia + elaboración)."
    )
