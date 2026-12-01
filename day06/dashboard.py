from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "sales_100k.csv"


@st.cache_data
def load_data():
    if not DATA_PATH.exists():
        return None
    data = pd.read_csv(DATA_PATH)
    data["sale_date"] = pd.to_datetime(data["sale_date"])
    return data


st.set_page_config(page_title="Анализ продаж Day 6", layout="wide")
st.title("Анализ 100 000 строк продаж")

data = load_data()
if data is None:
    st.error("CSV не найден. Сначала запустите: py day06/generate_sales.py")
    st.stop()

st.sidebar.header("Фильтры")
categories = ["Все"] + sorted(data["category"].unique())
regions = ["Все"] + sorted(data["region"].unique())
channels = ["Все"] + sorted(data["channel"].unique())

selected_category = st.sidebar.selectbox("Категория", categories)
selected_region = st.sidebar.selectbox("Регион", regions)
selected_channel = st.sidebar.selectbox("Канал", channels)
date_min, date_max = st.sidebar.date_input(
    "Период",
    value=(data["sale_date"].min(), data["sale_date"].max()),
)

filtered = data.copy()
if selected_category != "Все":
    filtered = filtered[filtered["category"] == selected_category]
if selected_region != "Все":
    filtered = filtered[filtered["region"] == selected_region]
if selected_channel != "Все":
    filtered = filtered[filtered["channel"] == selected_channel]

if isinstance(date_min, pd.Timestamp):
    date_min = date_min.date()
if isinstance(date_max, pd.Timestamp):
    date_max = date_max.date()
if date_min and date_max:
    filtered = filtered[
        (filtered["sale_date"].dt.date >= date_min)
        & (filtered["sale_date"].dt.date <= date_max)
    ]

revenue = float(filtered["revenue"].sum())
row_count = int(len(filtered))
order_count = int(filtered["order_id"].nunique()) if not filtered.empty else 0
units = int(filtered["quantity"].sum()) if not filtered.empty else 0
average_order = (
    float(filtered.groupby("order_id")["revenue"].sum().mean())
    if not filtered.empty else 0.0
)

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Выручка", f"{revenue:,.0f}")
col2.metric("Строк продаж", f"{row_count:,}")
col3.metric("Уникальных заказов", f"{order_count:,}")
col4.metric("Единиц", f"{units:,}")
col5.metric("Средний чек", f"{average_order:,.0f}")

if filtered.empty:
    st.warning("Нет данных для выбранных фильтров.")
else:
    left, right = st.columns(2)
    category_data = (
        filtered.groupby("category", as_index=False)["revenue"].sum()
        .sort_values("revenue", ascending=False)
    )
    left.plotly_chart(
        px.bar(category_data, x="category", y="revenue", title="Выручка по категориям"),
        use_container_width=True,
    )

    product_data = (
        filtered.groupby("product", as_index=False)["revenue"].sum()
        .sort_values("revenue", ascending=False)
        .head(10)
    )
    right.plotly_chart(
        px.bar(product_data, x="revenue", y="product", orientation="h",
               title="Топ-10 товаров"),
        use_container_width=True,
    )

    daily_data = filtered.groupby("sale_date", as_index=False)["revenue"].sum()
    st.plotly_chart(
        px.line(daily_data, x="sale_date", y="revenue",
                title="Динамика выручки по дням", markers=False),
        use_container_width=True,
    )

st.subheader("Данные")
st.dataframe(filtered, use_container_width=True)
st.download_button(
    "Экспорт отфильтрованных строк",
    filtered.to_csv(index=False).encode("utf-8-sig"),
    file_name="filtered_sales_100k.csv",
    mime="text/csv",
)
