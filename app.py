
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="ShopPulse | E-Commerce Intelligence",
    page_icon="🛍️",
    layout="wide"
)

BASE = Path(__file__).parent

st.title("ShopPulse")
st.caption("E-Commerce Sales & Customer Intelligence Dashboard")

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

@st.cache_data
def load_data():
    master_path = BASE / "ShopPulse_Master.csv"
    category_path = BASE / "category_summary.csv"

    if not master_path.exists():
        raise FileNotFoundError("ShopPulse_Master.csv is missing.")
    if not category_path.exists():
        raise FileNotFoundError("category_summary.csv is missing.")

    master = pd.read_csv(master_path)
    category = pd.read_csv(category_path)

    master.columns = master.columns.str.strip()
    category.columns = category.columns.str.strip()

    if "order_purchase_timestamp" in master.columns:
        master["order_purchase_timestamp"] = pd.to_datetime(
            master["order_purchase_timestamp"], errors="coerce"
        )

    if "price" in master.columns:
        master["price"] = pd.to_numeric(master["price"], errors="coerce")

    if "review_score" in master.columns:
        master["review_score"] = pd.to_numeric(
            master["review_score"], errors="coerce"
        )

    return master, category


try:
    df, category = load_data()
except Exception as error:
    st.error(f"Unable to load dashboard data: {error}")
    st.stop()

# --------------------------------------------------
# DATE FILTER
# --------------------------------------------------

if "order_purchase_timestamp" in df.columns:
    valid_dates = df["order_purchase_timestamp"].dropna()

    if not valid_dates.empty:
        min_date = valid_dates.min().date()
        max_date = valid_dates.max().date()

        selected_dates = st.sidebar.date_input(
            "Select Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )

        if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
            start_date, end_date = selected_dates
            filtered = df[
                df["order_purchase_timestamp"].dt.date.between(
                    start_date, end_date
                )
            ].copy()
        else:
            filtered = df.copy()
    else:
        filtered = df.copy()
else:
    filtered = df.copy()

st.sidebar.success("ShopPulse Dashboard")

# --------------------------------------------------
# KEY PERFORMANCE INDICATORS
# --------------------------------------------------

revenue = (
    filtered["price"].sum()
    if "price" in filtered.columns else 0
)

orders = (
    filtered["order_id"].nunique()
    if "order_id" in filtered.columns else len(filtered)
)

customers = (
    filtered["customer_unique_id"].nunique()
    if "customer_unique_id" in filtered.columns else 0
)

aov = revenue / orders if orders else 0

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Revenue", f"R$ {revenue:,.2f}")
col2.metric("Total Orders", f"{orders:,}")
col3.metric("Average Order Value", f"R$ {aov:,.2f}")
col4.metric("Unique Customers", f"{customers:,}")

st.divider()

# --------------------------------------------------
# MONTHLY REVENUE TREND
# --------------------------------------------------

st.subheader("Monthly Revenue Trend")

if (
    "order_purchase_timestamp" in filtered.columns
    and "price" in filtered.columns
):
    monthly = filtered.dropna(
        subset=["order_purchase_timestamp"]
    ).copy()

    monthly["Month"] = (
        monthly["order_purchase_timestamp"].dt.to_period("M").astype(str)
    )

    monthly_sales = (
        monthly.groupby("Month", as_index=False)["price"]
        .sum()
        .rename(columns={"price": "Revenue"})
    )

    if not monthly_sales.empty:
        fig = px.line(
            monthly_sales,
            x="Month",
            y="Revenue",
            markers=True,
            title="Revenue Over Time"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No monthly sales data available.")
else:
    st.info("Date or price column is unavailable.")

# --------------------------------------------------
# PRODUCT CATEGORY ANALYSIS
# --------------------------------------------------

st.subheader("Top Product Categories")

category_name = "product_category_name_english"

if category_name in category.columns and "price" in category.columns:
    top_categories = (
        category.groupby(category_name, as_index=False)["price"]
        .sum()
        .sort_values("price", ascending=False)
        .head(10)
    )

    fig = px.bar(
        top_categories.sort_values("price"),
        x="price",
        y=category_name,
        orientation="h",
        title="Top 10 Product Categories by Revenue",
        labels={
            "price": "Revenue",
            category_name: "Product Category"
        }
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Category summary columns are unavailable.")

st.divider()

# --------------------------------------------------
# CUSTOMER REVIEWS AND ORDER STATUS
# --------------------------------------------------

left, right = st.columns(2)

with left:
    st.subheader("Customer Review Scores")

    if "review_score" in filtered.columns:
        reviews = (
            filtered["review_score"]
            .dropna()
            .value_counts()
            .sort_index()
            .reset_index()
        )
        reviews.columns = ["Review Score", "Count"]

        if not reviews.empty:
            fig = px.bar(
                reviews,
                x="Review Score",
                y="Count",
                title="Distribution of Review Scores"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No review data available.")
    else:
        st.info("Review score column is unavailable.")

with right:
    st.subheader("Order Status")

    if "order_status" in filtered.columns:
        status = (
            filtered["order_status"]
            .value_counts()
            .reset_index()
        )
        status.columns = ["Order Status", "Count"]

        fig = px.pie(
            status,
            names="Order Status",
            values="Count",
            title="Order Status Distribution",
            hole=0.4
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Order status column is unavailable.")

# --------------------------------------------------
# DELIVERY PERFORMANCE
# --------------------------------------------------

st.subheader("Delivery Performance")

delivery_column = next(
    (
        column for column in [
            "delivery_days",
            "delivery_time",
            "delivery_duration"
        ]
        if column in filtered.columns
    ),
    None
)

if delivery_column:
    delivery_values = pd.to_numeric(
        filtered[delivery_column], errors="coerce"
    ).dropna()

    if not delivery_values.empty:
        avg_delivery = delivery_values.mean()
        st.metric("Average Delivery Time", f"{avg_delivery:.1f} days")

        fig = px.histogram(
            delivery_values,
            title="Delivery Time Distribution",
            labels={"value": "Delivery Time (Days)"}
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No valid delivery values available.")
else:
    st.info("Delivery time data is not available in the master dataset.")

# --------------------------------------------------
# BUSINESS INSIGHTS
# --------------------------------------------------

st.divider()
st.subheader("Business Insights")

insights = []

if revenue > 0:
    insights.append(f"Total revenue for the selected period is R$ {revenue:,.2f}.")

if orders > 0:
    insights.append(f"The dashboard includes {orders:,} orders.")

if customers > 0:
    insights.append(f"There are {customers:,} unique customers.")

if "review_score" in filtered.columns:
    average_review = filtered["review_score"].mean()
    if pd.notna(average_review):
        insights.append(f"Average customer review score is {average_review:.2f} out of 5.")

if insights:
    for insight in insights:
        st.write(f"- {insight}")
else:
    st.info("No insights available for the selected filters.")

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()
st.caption("ShopPulse | E-Commerce Sales & Customer Intelligence")
