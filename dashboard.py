import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st
from babel.numbers import format_currency

# Set style seaborn
sns.set(style='dark')

# --- HELPER FUNCTIONS ---
def create_daily_orders_df(df):
    daily_orders_df = df.resample(rule='D', on='order_purchase_timestamp').agg({
        "order_id": "nunique",
        "payment_value": "sum"
    }).reset_index()
    daily_orders_df.rename(columns={
        "order_id": "order_count",
        "payment_value": "revenue"
    }, inplace=True)
    return daily_orders_df

def create_sum_order_items_df(df):
    sum_order_items_df = df.groupby("product_id").order_item_id.count().sort_values(ascending=False).reset_index()
    return sum_order_items_df

def create_bystate_df(df):
    bystate_df = df.groupby(by="customer_state").customer_id.nunique().reset_index()
    bystate_df.rename(columns={"customer_id": "customer_count"}, inplace=True)
    return bystate_df

def create_rfm_df(df):
    recent_date = df['order_purchase_timestamp'].max()
    rfm_df = df.groupby('customer_unique_id').agg({
        'order_purchase_timestamp': lambda x: (recent_date - x.max()).days,
        'order_id': 'nunique',
        'payment_value': 'sum'
    }).reset_index()
    rfm_df.columns = ['customer_id', 'recency', 'frequency', 'monetary']
    return rfm_df

# --- LOAD CLEANED DATA ---
# PERBAIKAN DI SINI: Hapus "dashboard/" karena terminal sudah berada di dalam folder tersebut
all_df = pd.read_csv("main_data.csv")

datetime_columns = ["order_purchase_timestamp", "order_delivered_customer_date"]
all_df.sort_values(by="order_purchase_timestamp", inplace=True)
all_df.reset_index(inplace=True)

for column in datetime_columns:
    all_df[column] = pd.to_datetime(all_df[column], errors='coerce')

# BUANG DATA YANG TANGGALNYA RUSAK
all_df = all_df.dropna(subset=["order_purchase_timestamp"])

# --- SIDEBAR ---
min_date = all_df["order_purchase_timestamp"].min()
max_date = all_df["order_purchase_timestamp"].max()
with st.sidebar:
    st.title("Public E-Commerce")
    # Gunakan placeholder image jika github link tidak lengkap
    st.image("https://githubusercontent.com", width=100)

    date_input = st.date_input(
        label="Rentang Waktu",
        min_value=min_date,
        max_value=max_date,
        value=[min_date, max_date]
    )

    payment_filter = st.selectbox(
        "Metode Pembayaran",
        options=all_df["payment_type"].dropna().unique()
    )

# HANDLE 1 / 2 TANGGAL
if isinstance(date_input, list) or isinstance(date_input, tuple):
    if len(date_input) == 2:
        start_date, end_date = date_input
    else:
        start_date = end_date = date_input[0]
else:
    start_date = end_date = date_input

# UBAH KE DATETIME
start_date = pd.to_datetime(start_date)
end_date = pd.to_datetime(end_date)

# FILTER DATA
main_df = all_df[
    (all_df["order_purchase_timestamp"] >= start_date) &
    (all_df["order_purchase_timestamp"] <= end_date)
]
main_df = main_df[main_df["payment_type"] == payment_filter]

# VALIDASI DATA KOSONG
if main_df.empty:
    st.warning("Data tidak tersedia pada rentang waktu yang dipilih.")
    st.stop()

# --- PREPARE DATAFRAMES ---
daily_orders_df = create_daily_orders_df(main_df)
sum_order_items_df = create_sum_order_items_df(main_df)
bystate_df = create_bystate_df(main_df)
rfm_df = create_rfm_df(main_df)

# --- DASHBOARD UI ---
st.header('E-Commerce Performance Dashboard 📊')

st.subheader("📊 Key Insights")
st.markdown("""
- Pendapatan mencapai puncak tertinggi pada bulan November akibat momentum Black Friday
- Metode pembayaran Credit Card mendominasi di sebagian besar transaksi
""")

# Metrics
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Total Orders", value=daily_orders_df.order_count.sum())
with col2:
    total_rev = format_currency(daily_orders_df.revenue.sum(), 'BRL', locale='pt_BR')
    st.metric("Total Revenue", value=total_rev)
with col3:
    st.metric("Total Customers", value=main_df.customer_unique_id.nunique())

# 1. Tren Revenue
st.subheader('Daily Orders & Revenue Growth')
fig, ax = plt.subplots(figsize=(16, 8))
ax.plot(daily_orders_df["order_purchase_timestamp"], daily_orders_df["revenue"], marker='o', linewidth=2, color="#72BCD4")
ax.set_title("Total Revenue per Day", fontsize=20)
st.pyplot(fig)

# 2. Metode Pembayaran
st.subheader("Most Used Payment Methods")
pay_df = main_df.groupby("payment_type").order_id.nunique().reset_index().sort_values("order_id", ascending=False)
fig, ax = plt.subplots(figsize=(10, 5))
sns.barplot(x="order_id", y="payment_type", data=pay_df, palette="Blues_d")
st.pyplot(fig)

# 3. Best & Worst Products
st.subheader("Best & Worst Performing Product")
fig, ax = plt.subplots(nrows=1, ncols=2, figsize=(24, 6))
sns.barplot(x="order_item_id", y="product_id", data=sum_order_items_df.head(5), palette="Blues_d", ax=ax[0])
ax[0].set_title("Best Performing Product", loc="center", fontsize=15)
sns.barplot(x="order_item_id", y="product_id", data=sum_order_items_df.sort_values(by="order_item_id", ascending=True).head(5), palette="Reds_d", ax=ax[1])
ax[1].set_title("Worst Performing Product", loc="center", fontsize=15)
ax[1].invert_xaxis()
ax[1].yaxis.set_label_position("right")
ax[1].yaxis.tick_right()
st.pyplot(fig)

# 4. RFM Best Customer
st.subheader("Best Customer Based on RFM Parameters")
col1, col2, col3 = st.columns(3)
with col1:
    fig, ax = plt.subplots(figsize=(8, 10))
    sns.barplot(y="recency", x="customer_id", data=rfm_df.sort_values(by="recency", ascending=True).head(5), color="#72BCD4")
    ax.set_title("By Recency (days)", fontsize=18)
    ax.set_xticklabels(ax.get_xticklabels(), rotation=45)
    st.pyplot(fig)
with col2:
    fig, ax = plt.subplots(figsize=(8, 10))
    sns.barplot(y="frequency", x="customer_id", data=rfm_df.sort_values(by="frequency", ascending=False).head(5), color="#72BCD4")
    ax.set_title("By Frequency", fontsize=18)
    ax.set_xticklabels(ax.get_xticklabels(), rotation=45)
    st.pyplot(fig)
with col3:
    fig, ax = plt.subplots(figsize=(8, 10))
    sns.barplot(y="monetary", x="customer_id", data=rfm_df.sort_values(by="monetary", ascending=False).head(5), color="#72BCD4")
    ax.set_title("By Monetary", fontsize=18)
    ax.set_xticklabels(ax.get_xticklabels(), rotation=45)
    st.pyplot(fig)

st.caption('Copyright © 2026 - Maulida Choirunnisa')
