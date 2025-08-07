import streamlit as st
import pandas as pd
import os
import plotly.graph_objects as go
import plotly.express as px

if 'logged_in' not in st.session_state or not st.session_state.logged_in:
    st.switch_page("./Login.py")
    st.stop()

# ---------------- Page Configuration ---------------- #
st.set_page_config(
    page_title="📈 Stock Insights Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- Style ---------------- #
st.markdown("""
    <style>
        .metric-card {
            border-radius: 1rem;
            padding: 1rem;
            box-shadow: 0 0 8px rgba(0, 0, 0, 0.05);
            text-align: center;
        }
        .block-container {
            padding-top: 2rem;
        }
        .stSubheader {
            font-size: 1.7rem;
            font-weight: 600;
            color: #003366;
            margin-bottom: 0.5rem;
        }
    </style>
""", unsafe_allow_html=True)

st.title("📊 Technical Insights Dashboard")
st.markdown("Visualizes **historical stock price movements, volume trends, ROI over time and key gain/loss days for informed technical analysis.**")

# ---------------- Load Data ---------------- #
DATA_DIR = "./simulation_historical_data"

@st.cache_data
def load_mock_stock_files():
    files = {}
    for file in os.listdir(DATA_DIR):
        if file.endswith("_historical.csv"):
            symbol_part = file.replace("_historical.csv", "").upper()
            # Exclude files where symbol has an underscore (like GOOG_2025)
            if "_" not in symbol_part:
                files[symbol_part] = os.path.join(DATA_DIR, file)
    return files

stock_files = load_mock_stock_files()

selected_stock = st.selectbox("📌 Select a Stock", sorted(stock_files.keys()), key="main_stock_selector")

# ---------------- Sidebar ---------------- #
st.sidebar.header("Controls")
if not stock_files:
    st.sidebar.error("⚠️ No stock data files found.")
    st.stop()

#selected_stock = st.sidebar.selectbox("📌 Select a Stock", sorted(stock_files.keys()))

compare_toggle = st.sidebar.checkbox("📊 ROI Comparison")
comparison_stock = None
if compare_toggle:
    comparison_stock = st.sidebar.selectbox(
        "Select Comparison Stock",
        [s for s in sorted(stock_files.keys()) if s != selected_stock]
    )


with st.sidebar.expander("ℹ️ ROI Formula"):
    st.markdown("""
        ROI is based on adjusted close:

        **ROI (%) = ((Current Value - Initial Value) / Initial Value) × 100**

        Assumes **10 shares** bought at start date.
    """)

st.sidebar.markdown("---")

# ---------------- Load Stock Data ---------------- #
def load_stock_data(symbol):
    df = pd.read_csv(stock_files[symbol])
    required_cols = {"timestamp", "open", "high", "low", "close", "adjusted_close", "volume"}
    if not required_cols.issubset(df.columns):
        st.warning(f"⚠️ Missing columns in {symbol} file. Needed: {', '.join(required_cols)}")
        return None
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df.sort_values("timestamp", inplace=True)
    return df

df = load_stock_data(selected_stock)
if df is None:
    st.stop()

# ---------------- Date Range Filter ---------------- #
min_date, max_date = df["timestamp"].min(), df["timestamp"].max()
start_date, end_date = st.date_input("📅 Select Date Range", [min_date, max_date], min_value=min_date, max_value=max_date)
df = df[(df["timestamp"] >= pd.to_datetime(start_date)) & (df["timestamp"] <= pd.to_datetime(end_date))]

# ---------------- Calculate ROI ---------------- #
shares = 10
initial_value = df["adjusted_close"].iloc[0] * shares
df["investment_value"] = df["adjusted_close"] * shares
df["ROI (%)"] = ((df["investment_value"] - initial_value) / initial_value) * 100

# ---------------- KPI Cards ---------------- #
col1, col2, col3 = st.columns(3)
latest = df.iloc[-1]
col1.markdown(f"<div class='metric-card'><h5>📈 Current Price</h5><h3>${latest['adjusted_close']:.2f}</h3></div>", unsafe_allow_html=True)
col2.markdown(f"<div class='metric-card'><h5>💼 Investment Value</h5><h3>${latest['investment_value']:.2f}</h3></div>", unsafe_allow_html=True)
col3.markdown(f"<div class='metric-card'><h5>📊 ROI (%)</h5><h3>{latest['ROI (%)']:.2f}%</h3></div>", unsafe_allow_html=True)

st.divider()

# ---------------- Top Gain/Loss Days ---------------- #
df["daily_change"] = df["adjusted_close"].pct_change() * 100
top_gains = df.nlargest(5, "daily_change")[["timestamp", "adjusted_close", "daily_change"]]
top_losses = df.nsmallest(5, "daily_change")[["timestamp", "adjusted_close", "daily_change"]]

with st.expander("📈 Top 5 Gain Days"):
    st.dataframe(top_gains.style.format({"adjusted_close": "${:.2f}", "daily_change": "{:.2f}%"}), use_container_width=True)

with st.expander("📉 Top 5 Loss Days"):
    st.dataframe(top_losses.style.format({"adjusted_close": "${:.2f}", "daily_change": "{:.2f}%"}), use_container_width=True)

# ---------------- Helper: Candlestick + Volume ---------------- #
def make_candlestick_with_volume(df):
    fig = go.Figure()
    fig.add_trace(go.Candlestick(
        x=df["timestamp"],
        open=df["open"],
        high=df["high"],
        low=df["low"],
        close=df["close"],
        name="Price",
        increasing_line_color="limegreen",
        decreasing_line_color="crimson"
    ))
    fig.add_trace(go.Bar(
        x=df["timestamp"],
        y=df["volume"],
        name="Volume",
        marker_color="rgba(0, 0, 255, 0.3)",
        yaxis="y2"
    ))
    fig.update_layout(
        template="plotly_white",
        height=600,
        xaxis_title="Date",
        yaxis=dict(title="Price"),
        yaxis2=dict(
            title="Volume",
            overlaying="y",
            side="right",
            showgrid=False
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    return fig

# ---------------- Tabs ---------------- #
tabs = st.tabs(["📉 Price Action & Volume", "📈 ROI & Comparison", "🧾 Raw Data"])

with tabs[0]:
    st.subheader(f"{selected_stock} – Price Action with Volume Overlay")
    fig = make_candlestick_with_volume(df)
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("""
    **📘 Financial Implication:**  
    Candlesticks show daily price action while volume reveals trading intensity. High volume with large moves may signal strong buying/selling interest.
    """)

with tabs[1]:
    st.subheader("📈 ROI Over Time")
    roi_fig = go.Figure()

    # Main stock ROI
    roi_fig.add_trace(go.Scatter(
        x=df["timestamp"],
        y=df["ROI (%)"],
        mode="lines+markers",
        name=f"{selected_stock} ROI",
        line=dict(shape="spline", width=2, color="blue"),
        marker=dict(size=4)
    ))

    # Comparison stock
    if comparison_stock and compare_toggle != "None":
        comp_df = load_stock_data(comparison_stock)
        if comp_df is not None:
            comp_df = comp_df[(comp_df["timestamp"] >= pd.to_datetime(start_date)) & (comp_df["timestamp"] <= pd.to_datetime(end_date))]
            initial_val = comp_df["adjusted_close"].iloc[0]
            comp_df["ROI (%)"] = ((comp_df["adjusted_close"] - initial_val) / initial_val) * 100
            roi_fig.add_trace(go.Scatter(
                x=comp_df["timestamp"],
                y=comp_df["ROI (%)"],
                mode="lines",
                name=f"{comparison_stock} ROI",
                line=dict(shape="spline", dash="dot", color="orange")
            ))

    roi_fig.add_hline(y=0, line_dash="dash", line_color="gray", annotation_text="Break-even", annotation_position="top left")

    roi_fig.update_layout(
        height=500,
        template="plotly_white",
        xaxis_title="Date",
        yaxis_title="ROI (%)",
        hovermode="x unified",
        margin=dict(l=40, r=20, t=50, b=40)
    )
    st.plotly_chart(roi_fig, use_container_width=True)

    st.markdown("""
    **📘 Financial Implication:**  
    ROI helps to track your investment performance over time starting from the first date in range. Comparing two stocks shows which one outperformed the other over the same period.
    """)

with tabs[2]:
    st.subheader("📄 Raw Data Table")
    st.dataframe(df.tail(30), use_container_width=True)

    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download Filtered Data as CSV",
        data=csv,
        file_name=f"{selected_stock}_filtered.csv",
        mime="text/csv"
    )
