import streamlit as st
import pandas as pd
import os
import plotly.graph_objects as go

# Page configuration
st.set_page_config(
    page_title="Stock Insights Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📊 Technical Insights Dashboard")
st.markdown("""
This dashboard provides visual insights into **historical stock trends** and calculates a simple **P&L or ROI** over time.

""")

# Path to mock data folder
DATA_DIR = "./simulation_historical_data"

# Load available stock files
@st.cache_data
def load_mock_stock_files():
    files = {}
    for file in os.listdir(DATA_DIR):
        if file.endswith("_historical.csv"):
            symbol = file.replace("_historical.csv", "").upper()  # e.g., AAPL
            files[symbol] = os.path.join(DATA_DIR, file)
    return files

stock_files = load_mock_stock_files()

# Handle no data found
if not stock_files:
    st.error("⚠️ No stock data files found in 'simulation_historical_data' directory.")
else:
    # Sidebar selection - only one stock at a time
    st.sidebar.header("Stock Controls")
    selected_stock = st.sidebar.selectbox(
        "Select a Stock:",
        options=sorted(stock_files.keys())
    )

    df = pd.read_csv(stock_files[selected_stock])

    # Ensure required columns exist
    required_cols = {"timestamp", "open", "high", "low", "close", "adjusted_close"}
    if not required_cols.issubset(df.columns):
        st.warning(f"⚠️ The file for {selected_stock} must contain: {', '.join(required_cols)}")
    else:
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.sort_values("timestamp", inplace=True)

        # Compute ROI
        shares = 10
        initial_value = df["adjusted_close"].iloc[0] * shares
        df["investment_value"] = df["adjusted_close"] * shares
        df["ROI (%)"] = ((df["investment_value"] - initial_value) / initial_value) * 100

        # Layout: candlestick and ROI chart
        col1, col2 = st.columns(2)

        with col1:
            st.subheader(f"{selected_stock} - Stock Trends")
            fig = go.Figure(data=[
                go.Candlestick(
                    x=df["timestamp"],
                    open=df["open"],
                    high=df["high"],
                    low=df["low"],
                    close=df["close"],
                    increasing_line_color="green",
                    decreasing_line_color="red"
                )
            ])
            fig.update_layout(xaxis_rangeslider_visible=False)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.subheader(f"{selected_stock} ROI Over Time")
            st.line_chart(df.set_index("timestamp")["ROI (%)"])

        st.divider()

    st.sidebar.markdown("""
    ---
    © 2025 Technical Insights Simulator
    """)
