import streamlit as st
import pandas as pd
import random
import os
import datetime
import plotly.graph_objects as go
import json

def load_today_news(files):
    today_key = datetime.datetime.now().strftime("%Y%m%d")
    news_list = []

    for file_path in files:
        if os.path.exists(file_path):
            try:
                with open(file_path, "r") as f:
                    data = json.load(f)
                    if today_key in data:
                        news_list.extend(data[today_key])
            except Exception as e:
                st.error(f"Error loading {file_path}: {e}")
    return news_list

def display_news(news_list, filter_ticker=None):
    if filter_ticker:
        news_list = [n for n in news_list if any(t['ticker'] == filter_ticker for t in n.get('ticker_sentiment', []))]

    top_news = news_list[:10]  # Top 10 news only

    if top_news:
        st.markdown("### 📰 Today's News")
        for i, article in enumerate(top_news):
            st.markdown(f"""
            <div style="padding: 10px; margin-bottom: 10px; border-radius: 10px; background-color: #f5f5f5; box-shadow: 2px 2px 6px rgba(0,0,0,0.1);">
                <b>{i+1}. {article['title']}</b><br>
                <span style="color: gray; font-size: 13px;">Published: {article['time_published'][9:11]}:{article['time_published'][11:13]}</span>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No news found for today.")

def show_price_chart(ticker, matched_time):
    """
    Displays a line chart centered around the matched time
    (±10 minutes) for the selected ticker.
    """
    try:
        df = pd.read_csv(f"stocks_data/{ticker}.csv")
        df['timestamp'] = pd.to_datetime(df['timestamp'], format="%Y-%m-%d %H:%M:%S", errors='coerce')
        df = df.dropna(subset=['timestamp'])
        # Convert matched_time ("HH:MM") to full datetime using today's date
        now = datetime.datetime.now()
        matched_dt = datetime.datetime.strptime(matched_time, "%H:%M").replace(
            year=now.year, month=now.month, day=now.day
        )

        # Create time window ±10 minutes
        start_time = matched_dt - datetime.timedelta(minutes=10)
        end_time = matched_dt + datetime.timedelta(minutes=10)

        # Filter data within this window
        df_filtered = df[(df['timestamp'] >= start_time) & (df['timestamp'] <= end_time)]

        if df_filtered.empty:
            st.warning("No data available around the matched time.")
            return

        # Plot with Plotly
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df_filtered['timestamp'],
            y=df_filtered['close'],
            mode='lines+markers',
            name=f"{ticker} Price"
        ))

        fig.update_layout(
            title=f"{ticker} Price Around {matched_time}",
            xaxis_title="Date & Time",
            yaxis_title="Price (₹)",
            yaxis=dict(range=[150, 250], tick0=150, dtick=10),
            template="plotly_white"
        )

        st.plotly_chart(fig, use_container_width=True)

    except Exception as e:
        st.warning(f"Could not load price chart for {ticker}. Error: {e}")

def get_current_market_price(ticker):
    try:
        # Load CSV corresponding to ticker
        df = pd.read_csv(f"stocks_data/{ticker}.csv")

        # Convert to datetime
        df['timestamp'] = pd.to_datetime(df['timestamp'], format="%Y-%m-%d %H:%M:%S")

        # Get system time minus 1 hour
        now = datetime.datetime.now() - datetime.timedelta(hours=1)
        current_time_str = now.strftime("%H:%M")

        # Extract only time portion from timestamp
        df['time_only'] = df['timestamp'].dt.strftime("%H:%M")

        # Match closest time
        if current_time_str in df['time_only'].values:
            matched_row = df[df['time_only'] == current_time_str].iloc[0]
        else:
            df['diff'] = pd.to_datetime(df['time_only'], format="%H:%M") - pd.to_datetime(current_time_str, format="%H:%M")
            df = df[df['diff'] <= datetime.timedelta(0)]

            if df.empty:
                return "N/A", current_time_str

            matched_row = df.iloc[df['diff'].abs().argmin()]
        
        return round(matched_row['close'], 2), matched_row['time_only']
    
    except Exception as e:
        return "N/A", "Error"


# Constants
STARTING_FUNDS = 100000  # ₹1,00,000
ORDER_FILE = "orders.csv"

# Initialize session state
if 'funds' not in st.session_state:
    st.session_state.funds = STARTING_FUNDS

if 'orders' not in st.session_state:
    if os.path.exists(ORDER_FILE):
        st.session_state.orders = pd.read_csv(ORDER_FILE)
    else:
        st.session_state.orders = pd.DataFrame(columns=["Ticker", "Action", "Quantity", "Price", "Total", "Status"])

st.title("📈 Order Placement")
ticker_options = ["AAPL", "GOOG", "IBM", "MSFT", "TSLA", "UL", "WMT"]
ticker = st.selectbox("Select Ticker Symbol", ticker_options)

# --- Show chart & price immediately ---
market_price, matched_time = get_current_market_price(ticker)
show_price_chart(ticker, matched_time)
st.markdown(f"🕒 Simulated Market Time: `{matched_time}`")
st.markdown(f"💸 Market Price for `{ticker}`: ₹ `{market_price}`")

# --- Form for Order ---
with st.form("order_form"):
    st.subheader("Place a Mock Order")
    action = st.selectbox("Buy or Sell", ["Buy", "Sell"])
    quantity = st.number_input("Quantity", min_value=1, step=1)
    input_price = st.text_input("Price (leave blank for market price)")
    submitted = st.form_submit_button("Place Order")

    if submitted:
        # Validate inputs
        if not ticker:
            st.warning("Please enter a ticker symbol.")
        else:
            try:
                price = float(input_price) if input_price else market_price
                total = price * quantity

                if action == "Buy" and total > st.session_state.funds:
                    st.error(f"Not enough funds. Available: ₹{st.session_state.funds:.2f}")
                else:
                    # Process order
                    status = "Filled"
                    if action == "Buy":
                        st.session_state.funds -= total
                    else:
                        st.session_state.funds += total

                    # Add to ledger
                    new_order = pd.DataFrame([{
                        "Ticker": ticker,
                        "Action": action,
                        "Quantity": quantity,
                        "Price": price,
                        "Total": total,
                        "Status": status
                    }])
                    st.session_state.orders = pd.concat([st.session_state.orders, new_order], ignore_index=True)
                    st.success(f"Order {status} at ₹{price:.2f} per share.")
                    st.balloons()

                    # Save to CSV
                    st.session_state.orders.to_csv(ORDER_FILE, index=False)

            except ValueError:
                st.warning("Please enter a valid price or leave it blank.")

# Show remaining funds
initial_funds = STARTING_FUNDS
orders_df = st.session_state.orders

buy_total = orders_df[orders_df['Action'] == 'Buy']['Total'].sum()
sell_total = orders_df[orders_df['Action'] == 'Sell']['Total'].sum()
available_funds = initial_funds - buy_total + sell_total
st.info(f"💰 Available Funds: ₹{available_funds:.2f}")

# Show ledger
st.subheader("📜 Trade Ledger")
st.dataframe(st.session_state.orders, use_container_width=True)

news_files = ["news_data/simulated_July_news_2025.json", "news_data/simulated_August_news_2025.json"]
all_news = load_today_news(news_files)

# Add option to filter by selected stock
st.markdown("### 🗂️ News Filter")
filter_option = st.radio("View news for:", ("All", "Selected Stock"))

selected_filter = ticker if filter_option == "Selected Stock" else None
display_news(all_news, filter_ticker=selected_filter)
