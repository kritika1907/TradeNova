# import streamlit as st
# import pandas as pd
# import datetime
# import json
# from openai import OpenAI

# # --- Ollama client ---
# client = OpenAI(base_url="http://localhost:11434/v1", api_key="sk-localdemo")
# MODEL = "gemma3:1b"

# # --- Load news for a ticker ---
# def get_recent_news(ticker, news_files):
#     today_key = datetime.datetime.now().strftime("%Y%m%d")
#     news_str = ""
#     for file_path in news_files:
#         try:
#             with open(file_path, "r") as f:
#                 data = json.load(f)
#                 if today_key in data:
#                     for item in data[today_key]:
#                         if any(t["ticker"] == ticker for t in item.get("ticker_sentiment", [])):
#                             news_str += f"- {item['title']}\n"
#         except Exception:
#             continue
#     return news_str if news_str else "No news found for today."

# # --- Load price history ---
# def get_price_trend(ticker):
#     try:
#         df = pd.read_csv(f"stocks_data/{ticker}.csv")
#         df['timestamp'] = pd.to_datetime(df['timestamp'])
#         df = df.sort_values("timestamp").tail(10)
#         price_data = "\n".join([f"{row['timestamp']} -> ₹{row['close']}" for _, row in df.iterrows()])
#         return price_data
#     except Exception:
#         return "Price data unavailable."

# # --- Chat wrapper ---
# def generate_response(user_prompt, context):
#     messages = [
#         {"role": "system", "content": "You are a stock market assistant who analyzes stock data and gives advice or predictions based on recent trends and news."},
#         {"role": "user", "content": context + "\n\nUser query:\n" + user_prompt}
#     ]
#     response = client.chat.completions.create(
#         model=MODEL,
#         messages=messages,
#         max_tokens=200,
#         temperature=0.7
#     )
#     return response.choices[0].message.content.strip()

# # --- Streamlit UI ---
# st.title("🤖 Chat with StockBot")

# ticker_options = ["AAPL", "GOOG", "IBM", "MSFT", "TSLA", "UL", "WMT"]
# ticker = st.selectbox("Select Ticker", ticker_options)

# news_files = ["news_data/simulated_July_news_2025.json", "news_data/simulated_August_news_2025.json"]
# price_info = get_price_trend(ticker)
# news_info = get_recent_news(ticker, news_files)

# # Contextual Data
# context = f"""Stock: {ticker}
# Recent Prices:
# {price_info}

# Recent News Headlines:
# {news_info}
# """

# # Chat
# st.markdown("### 💬 Ask about the stock or get a prediction")
# user_input = st.text_input("Your question", placeholder="e.g., What do you think will happen to AAPL today?")

# if user_input:
#     if "chart" in user_input.lower():
#         st.markdown("### 📊 Price Chart")
#         try:
#             df = pd.read_csv(f"stocks_data/{ticker}.csv")
#             df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
#             df = df.dropna(subset=['timestamp'])
#             df = df.sort_values("timestamp").tail(100)  # Show last 100 data points

#             import plotly.express as px
#             fig = px.line(df, x='timestamp', y='close', title=f"{ticker} Stock Price")
#             fig.update_yaxes(title="Price (₹)")
#             st.plotly_chart(fig, use_container_width=True)
#         except Exception as e:
#             st.error(f"Failed to load chart: {e}")
#     else:        
#         with st.spinner("Thinking..."):
#             reply = generate_response(user_input, context)
#         st.markdown("**🧠 Assistant says:**")
#         st.success(reply)

import streamlit as st
import pandas as pd
import datetime
import json
import plotly.express as px
from openai import OpenAI

if 'logged_in' not in st.session_state or not st.session_state.logged_in:
    st.switch_page("./Login.py")
    st.stop()

# --- Ollama client ---
client = OpenAI(base_url="http://localhost:11434/v1", api_key="sk-localdemo")
MODEL = "gemma3:1b"

# --- Load news for a ticker ---
def get_recent_news(ticker, news_files):
    today_key = datetime.datetime.now().strftime("%Y%m%d")
    news_str = ""
    for file_path in news_files:
        try:
            with open(file_path, "r") as f:
                data = json.load(f)
                if today_key in data:
                    for item in data[today_key]:
                        if any(t["ticker"] == ticker for t in item.get("ticker_sentiment", [])):
                            news_str += f"- {item['title']}\n"
        except Exception:
            continue
    return news_str if news_str else "No news found for today."

# --- Load price history ---
def get_price_trend(ticker):
    try:
        df = pd.read_csv(f"stocks_data/{ticker}.csv")
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values("timestamp").tail(10)
        price_data = "\n".join([f"{row['timestamp']} -> ₹{row['close']}" for _, row in df.iterrows()])
        return price_data
    except Exception:
        return "Price data unavailable."

# --- Chat wrapper ---
def generate_response(user_prompt, context):
    messages = [
        {"role": "system", "content": "You are a stock market assistant who analyzes stock data and gives advice or predictions based on recent trends and news."},
        {"role": "user", "content": context + "\n\nUser query:\n" + user_prompt}
    ]
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        max_tokens=600,
        temperature=0.7
    )
    return response.choices[0].message.content.strip()

# --- Load entire dataframe ---
def load_stock_dataframe(ticker):
    df = pd.read_csv(f"stocks_data/{ticker}.csv")
    df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
    df = df.dropna(subset=['timestamp'])
    return df.sort_values("timestamp")

# --- Streamlit UI ---
st.set_page_config(page_title="StockBot Chat", layout="wide")
st.title("🤖 Chat with StockBot")

ticker_options = ["AAPL", "GOOG", "IBM", "MSFT", "TSLA", "UL", "WMT"]
ticker = st.selectbox("Select Ticker", ticker_options)

# --- User Prompt ---
news_files = ["news_data/simulated_July_news_2025.json", "news_data/simulated_August_news_2025.json"]
price_info = get_price_trend(ticker)
news_info = get_recent_news(ticker, news_files)
df_full = load_stock_dataframe(ticker)

# Contextual Data
context = f"""Stock: {ticker}
Recent Prices:
{price_info}

Recent News Headlines:
{news_info}
"""

st.markdown("### 💬 Ask about the stock or get a prediction")
user_input = st.text_input("Your question", placeholder="e.g., Will TSLA go up tomorrow?")

if user_input:
    if "chart" in user_input.lower():
        st.markdown("### 📊 Full Price Chart")
        fig = px.line(df_full, x='timestamp', y='close', title=f"{ticker} Full Price Chart")
        fig.update_yaxes(title="Price (₹)")
        st.plotly_chart(fig, use_container_width=True)
    else:
        with st.spinner("Thinking..."):
            reply = generate_response(user_input, context)
        st.markdown("**🧠 Assistant says:**")
        st.success(reply)



# --- Show default chart ---
st.markdown("### 📊 Recent Price Trend")
fig1 = px.line(df_full.tail(100), x='timestamp', y='close', title=f"{ticker} Price - Last 100 Points")
fig1.update_yaxes(title="Price (₹)")
st.plotly_chart(fig1, use_container_width=True)

# --- Show average and volatility chart ---
st.markdown("### ⚖️ 7-Day Moving Average & Volatility")
df_ma = df_full.copy()
df_ma['MA7'] = df_ma['close'].rolling(window=7).mean()
df_ma['Volatility'] = df_ma['close'].rolling(window=7).std()

fig2 = px.line(df_ma.tail(100), x='timestamp', y=['close', 'MA7', 'Volatility'],
               labels={'value': 'Price/Volatility', 'variable': 'Metric'},
               title=f"{ticker} - Moving Average & Volatility")
fig2.update_yaxes(title="Value")
st.plotly_chart(fig2, use_container_width=True)
