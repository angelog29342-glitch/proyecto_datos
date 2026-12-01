# ============================================================
# Solemne 3 - Taller de Programación II
# Dashboard interactivo de peleas de UFC (1993 - 2026)
# Fuente de los datos: archivo master.csv descargado desde Kaggle
# (los datos originales vienen de ufcstats.com)
#
# Gráficos: st.bar_chart y st.line_chart (nativos de Streamlit)
#           y matplotlib (st.pyplot) para el pastel y el histograma
# ============================================================

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

# Configuración de la página (siempre antes de los demás st.)
st.set_page_config(page_title="Dashboard UFC", page_icon="🥊", layout="wide")


# ------------------------------------------------------------
# 1. FUNCIONES PARA CARGAR Y PREPARAR LOS DATOS
# ------------------------------------------------------------

@st.cache_data
def cargar_datos():
    """Lee el CSV con las peleas. Cada fila es una pelea de la UFC."""
    # Ruta relativa: master.csv debe estar en la misma carpeta que app.py
    datos = pd.read_csv("master.csv", low_memory=False)
    return datos


def agrupar_metodo(metodo):
    """Junta los métodos parecidos en 4 grupos para leer mejor los gráficos."""
    if metodo in ["KO/TKO", "TKO - Doctor's Stoppage"]:
        return "KO/TKO"
    if metodo == "Submission":
        return "Sumisión"
    if str(metodo).startswith("Decision"):
        return "Decisión"
    return "Otro"


def preparar_datos(datos):
    """Limpia el DataFrame y crea las columnas nuevas que usa la app."""
    df = datos.copy()

    # Quitamos peleas duplicadas (mismo fight_id)
    df = df.drop_duplicates(subset="fight_id")

    # La fecha viene como texto: la convertimos a fecha y sacamos el año
    df["event_date"] = pd.to_datetime(df["event_date"], errors="coerce")
    df = df.dropna(subset=["event_date"])
    df["anio"] = df["event_date"].dt.year

    # Agrupamos los métodos de victoria
    df["metodo_grupo"] = df["method"].apply(agrupar_metodo)

    # Hay categorías de peso muy raras (torneos antiguos con 1 sola pelea).
    # Las que tienen menos de 100 peleas las juntamos en "Otras".
    conteo = df["weight_class"].value_counts()
    categorias_comunes = conteo[conteo >= 100].index
    df["categoria"] = df["weight_class"].where(
        df["weight_class"].isin(categorias_comunes), "Otras"
    )

    # Qué esquina ganó: comparamos el id del ganador con el id de cada esquina
    def esquina_ganadora(fila):
        if fila["winner_id"] == fila["r_fighter_id"]:
            return "Esquina roja"
        if fila["winner_id"] == fila["b_fighter_id"]:
            return "Esquina azul"
        return "Sin ganador"  # empates, no contest, etc.

    df["esquina_ganadora"] = df.apply(esquina_ganadora, axis=1)

    # finish_round tiene vacíos (peleas sin round registrado); lo dejamos numérico
    df["finish_round"] = pd.to_numeric(df["finish_round"], errors="coerce")

    return df


def filtrar_datos(df, categorias, rango_anios, metodo, solo_titulo):
    """Aplica los filtros que eligió el usuario en la barra lateral."""
    filtrado = df[df["categoria"].isin(categorias)]
    filtrado = filtrado[
        (filtrado["anio"] >= rango_anios[0]) & (filtrado["anio"] <= rango_anios[1])
    ]
    if metodo != "Todos":
        filtrado = filtrado[filtrado["metodo_grupo"] == metodo]
    if solo_titulo:
        filtrado = filtrado[filtrado["title_fight"] == 1]
    return filtrado


def calcular_indicadores(df):
    """Calcula los indicadores que se muestran arriba del dashboard."""
    total = len(df)
    finalizadas = df[df["metodo_grupo"].isin(["KO/TKO", "Sumisión"])]
    porcentaje_finalizadas = len(finalizadas) / total * 100
    round_promedio = df["finish_round"].mean()
    pct_roja = (df["esquina_ganadora"] == "Esquina roja").sum() / total * 100
    return total, porcentaje_finalizadas, round_promedio, pct_roja


# ------------------------------------------------------------
# 2. FUNCIONES PARA LOS GRÁFICOS DE MATPLOTLIB
# ------------------------------------------------------------

def grafico_pastel(conteo_metodos):
    """Pastel: porcentaje de cada método de victoria."""
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.pie(
        conteo_metodos.values,
        labels=conteo_metodos.index,
        autopct="%1.1f%%",
        startangle=90,
    )
    ax.set_title("Distribución de los métodos de victoria")
    return fig


def grafico_histograma(rounds):
    """Histograma: cuántas peleas terminan en cada round."""
    fig, ax = plt.subplots(figsize=(9, 4.5))
    # Bordes en .5 para que cada barra quede centrada en su round
    bordes = [0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5]
    ax.hist(rounds, bins=bordes, color="#2980b9", edgecolor="white")
    ax.set_title("Distribución del round de término")
    ax.set_xlabel("Round en que terminó la pelea")
    ax.set_ylabel("Número de peleas")
    ax.set_xticks(range(1, 7))
    return fig


# ------------------------------------------------------------
# 3. CARGA DE DATOS
# ------------------------------------------------------------

with st.spinner("Cargando datos..."):
    datos_originales = cargar_datos()
    df = preparar_datos(datos_originales)


# ------------------------------------------------------------
# 4. ENCABEZADO: propósito, fuente e instrucciones
# ------------------------------------------------------------

st.title("🥊 Dashboard de peleas de UFC")
st.write(
    "Esta aplicación permite explorar más de 11.000 peleas de la UFC entre 1993 y 2026 "
    "para responder preguntas como: ¿cómo han cambiado las formas de ganar con los años?, "
    "¿qué categorías de peso terminan más peleas antes de la decisión? y "
    "¿gana más la esquina roja o la azul?"
)
st.success(f"{len(df):,} peleas cargadas correctamente.".replace(",", "."))

with st.expander("ℹ️ Fuente de los datos e instrucciones de uso"):
    st.markdown(
        """
        **Fuente:** conjunto de datos de UFC descargado desde Kaggle, cuyos datos
        originales provienen de ufcstats.com. Cada fila del archivo `master.csv`
        es una pelea.

        **Cómo usar la app:**
        1. Usa la barra lateral izquierda para elegir los filtros.
        2. Los indicadores, la tabla y los gráficos se actualizan solos.
        3. Cambia de pestaña para ver distintos gráficos.
        """
    )
    st.link_button("Ver la fuente original (ufcstats.com)", "http://ufcstats.com")


# ------------------------------------------------------------
# 5. BARRA LATERAL: filtros
# ------------------------------------------------------------

st.sidebar.header("Filtros")

todas_las_categorias = sorted(df["categoria"].unique())
categorias_elegidas = st.sidebar.multiselect(
    "Categorías de peso",
    options=todas_las_categorias,
    default=todas_las_categorias,
)

anio_min = int(df["anio"].min())
anio_max = int(df["anio"].max())
rango_anios = st.sidebar.slider(
    "Rango de años",
    min_value=anio_min,
    max_value=anio_max,
    value=(anio_min, anio_max),
)

metodo_elegido = st.sidebar.selectbox(
    "Método de victoria",
    options=["Todos", "KO/TKO", "Sumisión", "Decisión", "Otro"],
)

solo_titulo = st.sidebar.toggle("Mostrar solo peleas por el título")

# Aplicamos los filtros
df_filtrado = filtrar_datos(
    df, categorias_elegidas, rango_anios, metodo_elegido, solo_titulo
)

# Si los filtros no dejan ninguna pelea, avisamos y detenemos la app
if df_filtrado.empty:
    st.warning("No hay peleas con los filtros elegidos. Prueba cambiando alguno de ellos.")
    st.stop()


# ------------------------------------------------------------
# 6. INDICADORES
# ------------------------------------------------------------

total, pct_finalizadas, round_promedio, pct_roja = calcular_indicadores(df_filtrado)

st.subheader("Indicadores")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Peleas encontradas", f"{total:,}".replace(",", "."))
col2.metric("% terminadas por KO o sumisión", f"{pct_finalizadas:.1f} %")
col3.metric("Round promedio de término", f"{round_promedio:.2f}")
col4.metric("% de victorias esquina roja", f"{pct_roja:.1f} %")
st.caption(
    "El porcentaje de la esquina roja se calcula sobre todas las peleas filtradas, "
    "incluyendo empates y peleas sin ganador."
)

# Aviso cuando hay pocas peleas, porque los porcentajes pierden confiabilidad
if total < 30:
    st.info("Hay menos de 30 peleas con estos filtros: interpreta los porcentajes con cuidado.")


# ------------------------------------------------------------
# 7. PESTAÑAS: tabla y gráficos
# ------------------------------------------------------------

tab_tabla, tab_barras, tab_lineas, tab_pastel, tab_hist = st.tabs(
    ["📋 Tabla", "📊 Por categoría", "📈 Por año", "🥧 Métodos", "📉 Rounds"]
)

# ---- Pestaña 1: tabla ----
with tab_tabla:
    st.subheader("Peleas filtradas")
    columnas_tabla = {
        "event_date": "Fecha",
        "event_name": "Evento",
        "r_fighter_name": "Peleador esquina roja",
        "b_fighter_name": "Peleador esquina azul",
        "categoria": "Categoría",
        "esquina_ganadora": "Ganó",
        "method": "Método",
        "finish_round": "Round de término",
    }
    tabla = df_filtrado[list(columnas_tabla.keys())].rename(columns=columnas_tabla)
    tabla["Fecha"] = tabla["Fecha"].dt.date
    tabla = tabla.sort_values("Fecha", ascending=False)
    st.dataframe(tabla, hide_index=True)

    # Botón para bajar lo que se está viendo en la tabla
    st.download_button(
        "Descargar tabla en CSV",
        data=tabla.to_csv(index=False).encode("utf-8"),
        file_name="peleas_ufc_filtradas.csv",
        mime="text/csv",
    )

# ---- Pestaña 2: gráfico de barras (st.bar_chart) ----
with tab_barras:
    st.subheader("Comparación entre categorías de peso")

    col_a, col_b, col_c = st.columns(3)
    medida = col_a.radio(
        "¿Qué quieres comparar?",
        ["Cantidad de peleas", "% de peleas finalizadas"],
    )
    minimo_peleas = col_b.number_input(
        "Mínimo de peleas por categoría",
        min_value=0,
        max_value=2000,
        value=0,
        step=50,
    )
    color_barras = col_c.color_picker("Color de las barras", "#C0392B")

    # Para cada categoría calculamos la cantidad de peleas y el % de finalizadas
    copia = df_filtrado.copy()
    copia["finalizada"] = copia["metodo_grupo"].isin(["KO/TKO", "Sumisión"])
    por_categoria = copia.groupby("categoria").agg(
        peleas=("fight_id", "count"),
        pct_finalizadas=("finalizada", "mean"),
    )
    por_categoria["pct_finalizadas"] = por_categoria["pct_finalizadas"] * 100

    # Dejamos solo las categorías que tienen al menos el mínimo de peleas elegido
    por_categoria = por_categoria[por_categoria["peleas"] >= minimo_peleas]

    if por_categoria.empty:
        st.info("Ninguna categoría llega al mínimo de peleas elegido. Baja el mínimo.")
    else:
        if medida == "Cantidad de peleas":
            columna = "peleas"
            etiqueta_y = "Número de peleas"
        else:
            columna = "pct_finalizadas"
            etiqueta_y = "% de peleas finalizadas"

        st.write(f"**{medida} por categoría de peso**")
        st.bar_chart(
            por_categoria.reset_index(),
            x="categoria",
            y=columna,
            x_label="Categoría de peso",
            y_label=etiqueta_y,
            color=color_barras,
            sort=f"-{columna}",)
        st.caption(
            "Interpretación: las barras más altas son las categorías con más peleas "
            "(o con más finales antes de la decisión).")

        # Casilla para ver los valores exactos
        if st.checkbox("Mostrar tabla con los valores"):
            st.dataframe(por_categoria.round(1))

# ---- Pestaña 3: gráfico de líneas (st.line_chart) ----
with tab_lineas:
    st.subheader("Evolución de las peleas en el tiempo")
    # Filas = años, columnas = métodos, valores = cantidad de peleas
    por_anio = df_filtrado.groupby(["anio", "metodo_grupo"]).size().unstack(fill_value=0)
    por_anio.index = por_anio.index.astype(str)  # años como texto para que no salgan con coma
    por_anio = por_anio.reset_index()

    st.write("**Peleas por año según el método de victoria**")
    st.line_chart(
        por_anio,
        x="anio",
        y=[columna for columna in por_anio.columns if columna != "anio"],
        x_label="Año",
        y_label="Número de peleas",
    )
    st.caption(
        "Interpretación: permite ver si los KO, sumisiones o decisiones se hicieron "
        "más o menos frecuentes con los años."
    )

# ---- Pestaña 4: gráfico de pastel (matplotlib) ----
with tab_pastel:
    st.subheader("¿Cómo terminan las peleas?")
    conteo_metodos = df_filtrado["metodo_grupo"].value_counts()
    fig_pastel = grafico_pastel(conteo_metodos)
       fig_pastel = grafico_pastel(conteo_metodos)
    # Usamos columnas para que el gráfico no ocupe todo el ancho de la página
        col_grafico, col_vacia = st.columns([1, 1])
        col_grafico.pyplot(fig_pastel)
        plt.close(fig_pastel)  # liberamos memoria  # liberamos memoria

    st.write("**Victorias según la esquina:**")
    por_esquina = df_filtrado["esquina_ganadora"].value_counts().reset_index()
    por_esquina.columns = ["Esquina", "Peleas"]
    st.table(por_esquina)  # tabla estática, porque son pocas filas

# ---- Pestaña 5: histograma (matplotlib) ----
with tab_hist:
    st.subheader("¿En qué round terminan las peleas?")
    # Solo usamos las peleas que tienen el round registrado
    con_round = df_filtrado.dropna(subset=["finish_round"])
    if con_round.empty:
        st.info("Con los filtros elegidos no hay peleas con el round registrado.")
    else:
        fig_hist = grafico_histograma(con_round["finish_round"])
        st.pyplot(fig_hist)
        plt.close(fig_hist)
        st.caption(
            "Interpretación: la mayoría de las peleas termina en los primeros rounds "
            "o llega al último (las decisiones)."
        )


# ------------------------------------------------------------
# 8. LIMITACIONES
# ------------------------------------------------------------

st.divider()
st.caption(
    "Limitaciones: los datos llegan hasta agosto de 2026; algunas peleas antiguas no "
    "tienen estadísticas completas y las categorías de peso con menos de 100 peleas "
    "se agruparon como 'Otras'."
)
