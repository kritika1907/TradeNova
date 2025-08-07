import streamlit as st
import pandas as pd
import random
import os
import datetime
import plotly.graph_objects as go
import json

# from streamlit_extras.stylable_container import stylable_container

if 'logged_in' not in st.session_state or not st.session_state.logged_in:
    st.switch_page("./Login.py")
    st.stop()
    
st.set_page_config(layout="wide")

username = st.session_state.get("username", None)
if not username:
    st.warning("Please log in to continue.")
    st.stop()

def update_user_balance(username: str, new_balance: float, user_file="users.csv"):
    if not os.path.exists(user_file):
        return False

    df = pd.read_csv(user_file)
    if username not in df['username'].values:
        return False

    df.loc[df['username'] == username, 'balance'] = new_balance
    df.to_csv(user_file, index=False)
    return True

def get_user_balance(username: str, user_file="users.csv"):
    if not os.path.exists(user_file):
        return None

    df = pd.read_csv(user_file)
    user_row = df[df['username'] == username]
    if user_row.empty:
        return None

    return float(user_row.iloc[0]['balance'])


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
            <style>
            .news-card {{
                padding: 10px;
                margin-bottom: 10px;
                border-radius: 10px;
                background-color: var(--background-color);
                box-shadow: 2px 2px 6px rgba(0,0,0,0.2);
                color: var(--text-color);
            }}

            @media (prefers-color-scheme: dark) {{
                .news-card {{
                    background-color: #1e1e1e;
                    color: #e0e0e0;
                }}
            }}

            @media (prefers-color-scheme: light) {{
                .news-card {{
                    background-color: #f5f5f5;
                    color: #333333;
                }}
            }}
            </style>

            <div class="news-card">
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
# ... [All your existing imports and login checks remain the same]

# Constants
user_balance = get_user_balance(username)
if user_balance is None:
    st.error("User not found in database.")
    st.stop()
st.session_state.funds = user_balance

ORDER_FILE = "orders.csv"
USER_FILE = "users.csv"

# Initialize orders DataFrame
if 'orders' not in st.session_state:
    if os.path.exists(ORDER_FILE):
        df = pd.read_csv(ORDER_FILE)
        if "Username" not in df.columns:
            df["Username"] = ""  # Ensure the column exists
            df.to_csv(ORDER_FILE, index=False)
        st.session_state.orders = df
    else:
        st.session_state.orders = pd.DataFrame(columns=["Username", "Ticker", "Action", "Quantity", "Price", "Total", "Status"])
        st.session_state.orders.to_csv(ORDER_FILE, index=False)

st.title("📈 Order Placement")
ticker_options = ["AAPL", "GOOG", "IBM", "MSFT", "TSLA", "UL", "WMT"]
ticker = st.selectbox("Select Ticker Symbol", ticker_options)

# --- Show chart & price immediately ---
market_price, matched_time = get_current_market_price(ticker)
show_price_chart(ticker, matched_time)
st.markdown(f"🕒 Simulated Market Time: `{matched_time}`")
st.markdown(f"💸 Market Price for `{ticker}`: ₹ `{market_price}`")

# --- Order Placement Form ---
with st.form("order_form"):
    st.subheader("Place a Mock Order")
    action = st.selectbox("Buy or Sell", ["Buy", "Sell"])
    quantity = st.number_input("Quantity", min_value=1, step=1)
    input_price = st.text_input("Price (leave blank for market price)")
    submitted = st.form_submit_button("Place Order")

    if submitted:
        try:
            price = float(input_price) if input_price else market_price
            total = price * quantity

            if action == "Buy" and total > st.session_state.funds:
                st.error(f"Not enough funds. Available: ₹{st.session_state.funds:.2f}")
            else:
                status = "Filled"
                if action == "Buy":
                    st.session_state.funds -= total
                else:
                    st.session_state.funds += total

                update_user_balance(username, st.session_state.funds)

                new_order = pd.DataFrame([{
                    "Ticker": ticker,
                    "Action": action,
                    "Quantity": quantity,
                    "Price": price,
                    "Total": total,
                    "Status": status,
                    "Username": username,
                }])
                st.session_state.orders = pd.concat([st.session_state.orders, new_order], ignore_index=True)
                st.success(f"Order {status} at ₹{price:.2f} per share.")
                st.balloons()

                # Save updated orders
                st.session_state.orders.to_csv(ORDER_FILE, index=False)

        except ValueError:
            st.warning("Please enter a valid price or leave it blank.")

# --- Filter Orders and Calculate Funds ---
if os.path.exists(ORDER_FILE):
    orders_df = pd.read_csv(ORDER_FILE)
else:
    orders_df = pd.DataFrame(columns=["Username", "Ticker", "Action", "Quantity", "Price", "Total", "Status"])

user_orders = orders_df[orders_df["Username"] == username]

# Always reload the current balance from users.csv
user_balance = get_user_balance(username)
if user_balance is None:
    st.error("Unable to fetch updated balance from users.csv")
    st.stop()
    
user_orders = user_orders.drop(columns = ['Username'])
buy_total = user_orders[user_orders['Action'] == 'Buy']['Total'].sum()
sell_total = user_orders[user_orders['Action'] == 'Sell']['Total'].sum()
st.info(f"💰 Available Funds: ₹{user_balance:.2f}")

# --- Show Trade Ledger ---
st.subheader("📜 Trade Ledger")
st.dataframe(user_orders, use_container_width=True)

# --- Show News ---
news_files = ["news_data/simulated_July_news_2025.json", "news_data/simulated_August_news_2025.json"]
all_news = load_today_news(news_files)

st.markdown("### 🗂️ News Filter")
filter_option = st.radio("View news for:", ("All", "Selected Stock"))
selected_filter = ticker if filter_option == "Selected Stock" else None
display_news(all_news, filter_ticker=selected_filter)

