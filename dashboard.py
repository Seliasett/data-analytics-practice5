import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "shop.db"
SEGMENTS_PATH = BASE_DIR / "day08" / "data" / "segments.csv"
FORECASTS_PATH = BASE_DIR / "day10" / "data" / "test_forecasts.csv"


@st.cache_data
def load_sales_data():
    with sqlite3.connect(DB_PATH) as connection:
        return pd.read_sql_query(
            """
            SELECT s.id, s.sale_date, p.name AS product, p.category,
                   p.price, s.quantity, p.price * s.quantity AS revenue
            FROM sales s
            JOIN products p ON p.id = s.product_id
            """,
            connection,
        )


@st.cache_data
def load_segments():
    if not SEGMENTS_PATH.exists():
        return None
    return pd.read_csv(SEGMENTS_PATH)


@st.cache_data
def load_forecasts():
    if not FORECASTS_PATH.exists():
        return None
    return pd.read_csv(FORECASTS_PATH)


st.set_page_config(page_title="Аналитика магазина", layout="wide")
st.title("Аналитика интернет-магазина")

if not DB_PATH.exists():
    st.error("База данных не найдена. Запустите setup_db.py")
    st.stop()

sales_tab, segment_tab, forecast_tab = st.tabs(
    ["Продажи", "Сегментация", "Прогноз"]
)

with sales_tab:
    st.write("Интерактивная панель для анализа продаж")
    data = load_sales_data()
    data["sale_date"] = pd.to_datetime(data["sale_date"])

    st.sidebar.header("Фильтры продаж")
    categories = sorted(data["category"].unique())
    selected_categories = st.sidebar.multiselect(
        "Категория",
        categories,
        default=categories,
        key="sales_categories",
    )
    category_data = data[data["category"].isin(selected_categories)]

    products = sorted(category_data["product"].unique())
    selected_products = st.sidebar.multiselect(
        "Товар",
        products,
        default=products,
        key="sales_products",
    )
    filtered = category_data[category_data["product"].isin(selected_products)]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Общая выручка", f"{filtered['revenue'].sum():,.0f}")
    col2.metric("Продаж", f"{filtered['id'].nunique():,}")
    col3.metric("Продано единиц", f"{filtered['quantity'].sum():,}")
    col4.metric(
        "Средний чек",
        f"{filtered['revenue'].mean():,.0f}" if not filtered.empty else "0",
    )

    if filtered.empty:
        st.warning("Нет данных для выбранных фильтров.")
    else:
        left, right = st.columns(2)
        product_data = (
            filtered.groupby("product", as_index=False)["revenue"]
            .sum()
            .sort_values("revenue", ascending=False)
        )
        left.plotly_chart(
            px.bar(
                product_data,
                x="revenue",
                y="product",
                orientation="h",
                title="Выручка по товарам",
            ),
            use_container_width=True,
        )

        category_chart_data = (
            filtered.groupby("category", as_index=False)["revenue"].sum()
        )
        right.plotly_chart(
            px.pie(
                category_chart_data,
                names="category",
                values="revenue",
                title="Доля категорий в выручке",
            ),
            use_container_width=True,
        )

        daily_data = filtered.groupby("sale_date", as_index=False)["revenue"].sum()
        st.plotly_chart(
            px.line(
                daily_data,
                x="sale_date",
                y="revenue",
                title="Динамика выручки по дням",
                markers=True,
            ),
            use_container_width=True,
        )

    st.subheader("Данные продаж")
    st.dataframe(filtered, use_container_width=True)
    csv = filtered.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "Экспорт данных в CSV",
        csv,
        file_name="sales_export.csv",
        mime="text/csv",
    )

with segment_tab:
    st.write("RFM-сегментация синтетических клиентов")
    segments = load_segments()
    if segments is None:
        st.warning(
            "Таблица сегментов не найдена. Запустите: py day08/segment.py"
        )
    else:
        segment_names = sorted(segments["segment"].unique())
        selected_segment = st.sidebar.selectbox(
            "Сегмент",
            ["Все"] + segment_names,
            key="segment_filter",
        )
        filtered_segments = (
            segments.copy()
            if selected_segment == "Все"
            else segments[segments["segment"] == selected_segment]
        )

        col1, col2, col3 = st.columns(3)
        col1.metric("Клиентов", f"{len(filtered_segments):,}")
        col2.metric(
            "Средний Monetary",
            f"{filtered_segments['monetary'].mean():,.0f}"
            if not filtered_segments.empty
            else "0",
        )
        col3.metric(
            "Средний Recency",
            f"{filtered_segments['recency_days'].mean():,.0f}"
            if not filtered_segments.empty
            else "0",
        )

        left, right = st.columns(2)
        counts = (
            filtered_segments.groupby("segment", as_index=False)
            .size()
            .rename(columns={"size": "clients"})
            .sort_values("clients", ascending=True)
        )
        left.plotly_chart(
            px.bar(
                counts,
                x="clients",
                y="segment",
                orientation="h",
                title="Количество клиентов по сегментам",
                text="clients",
            ),
            use_container_width=True,
        )

        monetary = (
            filtered_segments.groupby("segment", as_index=False)["monetary"]
            .mean()
            .sort_values("monetary", ascending=True)
        )
        right.plotly_chart(
            px.bar(
                monetary,
                x="segment",
                y="monetary",
                title="Средний Monetary по сегментам",
            ),
            use_container_width=True,
        )

        st.subheader("Таблица сегментов")
        st.dataframe(filtered_segments, use_container_width=True)
        st.download_button(
            "Экспорт сегментов в CSV",
            filtered_segments.to_csv(index=False).encode("utf-8-sig"),
            file_name="segments_export.csv",
            mime="text/csv",
        )

with forecast_tab:
    st.write("Прогноз дневной выручки на последние 7 дней")
    forecasts = load_forecasts()
    if forecasts is None:
        st.warning(
            "Таблица прогнозов не найдена. Запустите: py day10/forecast.py"
        )
    else:
        naive_mae = forecasts["naive_abs_error"].mean()
        moving_mae = forecasts["moving_average_abs_error"].mean()

        col1, col2 = st.columns(2)
        col1.metric("MAE: вчерашний день", f"{naive_mae:,.2f}")
        col2.metric("MAE: среднее 7 дней", f"{moving_mae:,.2f}")

        chart_data = forecasts.rename(
            columns={
                "actual_revenue": "Факт",
                "naive_forecast": "Naive: вчера",
                "moving_average_forecast": "Среднее 7 дней",
            }
        )
        fig = px.line(
            chart_data,
            x="date",
            y=["Факт", "Naive: вчера", "Среднее 7 дней"],
            title="Факт и тестовые прогнозы дневной выручки",
            markers=True,
        )
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Тестовые прогнозы")
        st.dataframe(forecasts, use_container_width=True)
        st.download_button(
            "Экспорт прогнозов в CSV",
            forecasts.to_csv(index=False).encode("utf-8-sig"),
            file_name="test_forecasts.csv",
            mime="text/csv",
        )
        st.caption(
            "Разбиение: первые 23 дня — обучение, последние 7 — тест. "
            "Модели оцениваются только по будущим относительно обучения датам."
        )
