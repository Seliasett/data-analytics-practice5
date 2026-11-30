import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "shop.db"


@st.cache_data
def load_data():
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


st.set_page_config(page_title="Аналитика магазина", layout="wide")
st.title("Аналитика интернет-магазина")
st.write("Интерактивная панель для анализа продаж")

if not DB_PATH.exists():
    st.error("База данных не найдена. Запустите setup_db.py")
    st.stop()

data = load_data()
data["sale_date"] = pd.to_datetime(data["sale_date"])

st.sidebar.header("Фильтры")
categories = sorted(data["category"].unique())
selected_categories = st.sidebar.multiselect(
    "Категория",
    categories,
    default=categories,
)
category_data = data[data["category"].isin(selected_categories)]

products = sorted(category_data["product"].unique())
selected_products = st.sidebar.multiselect(
    "Товар",
    products,
    default=products,
)
filtered = category_data[category_data["product"].isin(selected_products)]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Общая выручка", f"{filtered['revenue'].sum():,.0f}")
col2.metric("Продаж", f"{filtered['id'].nunique():,}")
col3.metric("Продано единиц", f"{filtered['quantity'].sum():,}")
col4.metric("Средний чек", f"{filtered['revenue'].mean():,.0f}" if not filtered.empty else "0")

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
        px.bar(product_data, x="revenue", y="product", orientation="h",
               title="Выручка по товарам"),
        use_container_width=True,
    )

    category_data_chart = (
        filtered.groupby("category", as_index=False)["revenue"].sum()
    )
    right.plotly_chart(
        px.pie(category_data_chart, names="category", values="revenue",
               title="Доля категорий в выручке"),
        use_container_width=True,
    )

    daily_data = (
        filtered.groupby("sale_date", as_index=False)["revenue"].sum()
    )
    st.plotly_chart(
        px.line(daily_data, x="sale_date", y="revenue",
                title="Динамика выручки по дням", markers=True),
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
