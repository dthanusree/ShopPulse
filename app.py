
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="ShopPulse Dashboard",
    page_icon="📊",
    layout="wide"
)

BASE = Path(__file__).parent
DATA = BASE / "data"

@st.cache_data
def load_data():
    master = pd.read_csv(BASE / "ShopPulse_Master.csv")
    items = pd.read_csv(DATA / "olist_order_items_dataset.csv")
    products = pd.read_csv(DATA / "olist_products_dataset.csv")
    translations = pd.read_csv(DATA / "product_category_name_translation.csv")

    master["order_purchase_timestamp"] = pd.to_datetime(
        master["order_purchase_timestamp"], errors="coerce"
    )

    category = items.merge(
        products[["product_id", "product_category_name"]],
        on="product_id", how="left"
    ).merge(translations, on="product_category_name", how="left")

    return master, category

master, category = load_data()

st.title("ShopPulse")
st.subheader("E-Commerce Sales & Customer Intelligence Dashboard")
st.caption("Brazilian E-Commerce Dataset | Olist | 2016–2018")

# Sidebar filters
st.sidebar.header("Dashboard Filters")

min_date = master["order_purchase_timestamp"].min().date()
max_date = master["order_purchase_timestamp"].max().date()

date_range = st.sidebar.date_input(
    "Select order date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

df = master.copy()

if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = date_range
    df = df[
        (df["order_purchase_timestamp"].dt.date >= start) &
        (df["order_purchase_timestamp"].dt.date <= end)
    ]

# KPIs
total_revenue = df["total_sales"].sum()
total_orders = df["order_id"].nunique()
avg_order = total_revenue / total_orders if total_orders else 0
customers = df["customer_unique_id"].nunique()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Revenue", f"R$ {total_revenue:,.0f}")
c2.metric("Total Orders", f"{total_orders:,}")
c3.metric("Average Order Value", f"R$ {avg_order:,.2f}")
c4.metric("Unique Customers", f"{customers:,}")

st.divider()

# Monthly revenue
st.subheader("Monthly Revenue Trend")

monthly = (
    df.dropna(subset=["order_purchase_timestamp"])
    .set_index("order_purchase_timestamp")
    .resample("ME")["total_sales"]
    .sum()
    .reset_index()
)

fig = px.line(
    monthly,
    x="order_purchase_timestamp",
    y="total_sales",
    markers=True,
    title="Revenue by Month",
    labels={
        "order_purchase_timestamp": "Month",
        "total_sales": "Revenue (R$)"
    }
)
st.plotly_chart(fig, use_container_width=True)

# Product categories
st.subheader("Top 10 Product Categories")

top_categories = (
    category.groupby("product_category_name_english")["price"]
    .sum()
    .nlargest(10)
    .reset_index()
)

fig2 = px.bar(
    top_categories.sort_values("price"),
    x="price",
    y="product_category_name_english",
    orientation="h",
    title="Top Categories by Revenue",
    labels={
        "price": "Revenue (R$)",
        "product_category_name_english": "Category"
    }
)
st.plotly_chart(fig2, use_container_width=True)

# Customer and delivery insights
left, right = st.columns(2)

with left:
    st.subheader("Customer Review Scores")
    reviews = df["review_score"].dropna().value_counts().sort_index()
    fig3 = px.bar(
        x=reviews.index,
        y=reviews.values,
        labels={"x": "Review Score", "y": "Number of Reviews"}
    )
    st.plotly_chart(fig3, use_container_width=True)

with right:
    st.subheader("Order Status")
    status = df["order_status"].value_counts().reset_index()
    status.columns = ["Order Status", "Orders"]
    fig4 = px.pie(
        status,
        names="Order Status",
        values="Orders",
        hole=0.4
    )
    st.plotly_chart(fig4, use_container_width=True)

# Delivery performance
st.subheader("Delivery Performance")

delivered = df[df["delivery_days"].notna()]
avg_delivery = delivered["delivery_days"].mean()
late_orders = (delivered["delivery_delay_days"] > 0).sum()

d1, d2, d3 = st.columns(3)
d1.metric("Average Delivery Time", f"{avg_delivery:.1f} days" if pd.notna(avg_delivery) else "N/A")
d2.metric("Late Deliveries", f"{late_orders:,}")
d3.metric(
    "Late Delivery Rate",
    f"{late_orders / len(delivered) * 100:.1f}%" if len(delivered) else "N/A"
)

st.divider()

st.subheader("Business Insights")

st.write(
    f"- The business generated **R$ {total_revenue:,.2f}** in item sales "
    f"across **{total_orders:,} orders** in the selected period."
)
st.write(
    f"- The average order value was **R$ {avg_order:,.2f}**."
)
st.write(
    f"- The dataset contains **{customers:,} unique customers** "
    "in the selected period."
)

st.caption("ShopPulse | Developed using Python, Pandas, Streamlit and Plotly")
