import os
import streamlit as st
import pandas as pd
import plotly.graph_objs as go
import plotly.express as px
import glob
# import json
import numpy as np

if 'logged_in' not in st.session_state or not st.session_state.logged_in:
    st.switch_page("./Login.py")
    st.stop()

data_folder = "simulation_historical_data"
files = os.listdir(data_folder)
assets = [f.split('_')[0] for f in files if f.endswith('.csv')]


#===============================================================================================
st.header("Current Portfolio Holdings")
data_folder_liveprice = "simulation_price_data_July_1-Aug_30"

# --- Load and process orders data ---
try:
    df_trades = pd.read_csv("orders.csv")
except FileNotFoundError:
    st.error("`orders.csv` not found. Please ensure the file exists.")
    st.stop() # Stop execution if the orders file is missing

myassets = df_trades['Ticker'].unique().tolist()
st.write(f"Holdings: {', '.join(myassets)}")

df_filled = df_trades[df_trades['Status'] == 'Filled']
df_filled['Quantity'] = df_filled['Quantity'].astype(float)

# --- 1. Correct the file path for `latest_prices` ---
latest_prices = {}
for asset in myassets:
    file_path = os.path.join(data_folder_liveprice, f"simulated_{asset}_live.csv")
    if os.path.exists(file_path):
        try:
            # Get the latest closing price
            latest_price_df = pd.read_csv(file_path)
            latest_prices[asset] = latest_price_df['close'].iloc[-1]
        except Exception as e:
            st.warning(f"Could not read data for {asset}. Error: {e}" + file_path)
    else:
        st.warning(f"Data file for {asset} not found at {file_path}. Skipping.")


# --- Calculate net holdings (Buys - Sells) ---
holdings_df = df_filled.groupby(['Ticker', 'Action'])['Quantity'].sum().unstack(fill_value=0)
holdings_df['Net Quantity'] = holdings_df.get('Buy', 0) - holdings_df.get('Sell', 0)
holdings_df = holdings_df[holdings_df['Net Quantity'] > 0]

# --- Merge with latest prices
holdings_df['Latest Price'] = holdings_df.index.map(latest_prices)
holdings_df['Market Value'] = holdings_df['Net Quantity'] * holdings_df['Latest Price']

# Reset index for plotting
holdings_df = holdings_df.reset_index()

# 📊 PIE CHART
col1, col2 = st.columns([1, 1])

with col1:
    st.markdown("### Portfolio Allocation")
    if not holdings_df.empty:
        # Check for non-zero market value
        if holdings_df['Market Value'].sum() > 0:
            fig_pie = go.Figure(data=[
                go.Pie(labels=holdings_df['Ticker'], values=holdings_df['Market Value'], hole=0.4)
            ])
            fig_pie.update_layout(title="Current Portfolio Allocation (by Value)")
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.info("Market values are zero. Nothing to display in pie chart.")
    else:
        st.info("No holdings available to display in the pie chart.")

# 📋 TABLE
with col2:
    st.markdown("### Holdings Table")
    # Clean up the table display
    display_df = holdings_df[['Ticker', 'Net Quantity', 'Latest Price', 'Market Value']]
    display_df = display_df.sort_values(by='Market Value', ascending=False).reset_index(drop=True)
    
    # Format the columns for better readability
    st.dataframe(display_df.style.format({
        'Net Quantity': '{:.2f}',
        'Latest Price': '₹{:.2f}',
        'Market Value': '₹{:.2f}'
    }), use_container_width=True)
#===============================================================================================
data_folder = "simulation_price_data_July_1-Aug_30"

# --- Step 1: Get a list of all available stock files ---
# This will find all files that match the pattern in the data folder.
file_list = glob.glob(os.path.join(data_folder, "simulated_*.csv"))

# --- Step 2: Extract just the stock names from the file paths ---
# This list will be used for the selectbox.

# --- Configuration for wider layout ---
st.set_page_config(layout="wide")

# Define the data folder
data_folder = "simulation_price_data_July_1-Aug_30"

st.title("Stock Price Trends Visualizer")

# --- Step 1: Get a list of all available stock files ---
file_list = glob.glob(os.path.join(data_folder, "simulated_*.csv"))
stock_names = [
    os.path.basename(file).replace("simulated_", "").replace("_live.csv", "")
    for file in file_list
]

if not stock_names:
    st.error(f"No stock data files found in the '{data_folder}' folder.")
else:
    # --- Step 3: Use st.multiselect for multiple selections ---
    selected_stocks = st.multiselect("Choose stocks to compare", stock_names, default=stock_names[0])

    # --- Check if any stocks were selected ---
    if selected_stocks:
        all_dfs = []
        # --- Step 4: Loop through the selected stocks to load their data ---
        for stock in selected_stocks:
            file_path = os.path.join(data_folder, f"simulated_{stock}_live.csv")

            try:
                df = pd.read_csv(file_path)
                
                # --- Preprocess and Rename Columns (as before) ---
                df = df.rename(columns={
                    'Date': 'timestamp',
                    'Open': 'open',
                    'High': 'high',
                    'Low': 'low',
                    'Close': 'close'
                })
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df = df.sort_values('timestamp')
                
                # --- Add a new column to identify the stock ---
                df['stock_ticker'] = stock
                all_dfs.append(df)

            except FileNotFoundError:
                st.error(f"File not found for {stock}: {file_path}")
        
        # --- Step 5: Combine all dataframes into a single dataframe ---
        if all_dfs:
            combined_df = pd.concat(all_dfs, ignore_index=True)

            # --- Plot function for multiple stocks ---
            def plot_stock_trend(df, column, title):
                # We use the 'stock_ticker' column to create multiple lines
                fig = px.line(df, x='timestamp', y=column, color='stock_ticker', 
                              title=title, 
                              labels={'timestamp': 'Date', column: 'Price', 'stock_ticker': 'Stock'})
                fig.update_layout(height=400)
                return fig

            # --- Display the plots in a 2x2 grid ---
            st.header(f"Price Trends for {', '.join(selected_stocks)}")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.plotly_chart(plot_stock_trend(combined_df, 'open', 'Open Price Over Time'), use_container_width=True)
                st.plotly_chart(plot_stock_trend(combined_df, 'high', 'High Price Over Time'), use_container_width=True)
            
            with col2:
                st.plotly_chart(plot_stock_trend(combined_df, 'close', 'Close Price Over Time'), use_container_width=True)
                st.plotly_chart(plot_stock_trend(combined_df, 'low', 'Low Price Over Time'), use_container_width=True)
    else:
        st.info("Please select at least one stock to display.")

#===============================================================================================
def load_portfolio_tickers(file_path='orders.csv'):
    """Loads a list of unique stock tickers from the user's orders file."""
    if not os.path.exists(file_path):
        return []
    try:
        df_trades = pd.read_csv(file_path)
        if 'Ticker' in df_trades.columns:
            return df_trades['Ticker'].unique().tolist()
        else:
            return []
    except Exception as e:
        st.error(f"Error reading 'orders.csv': {e}")
        return []

# --- Main Function to Calculate and Display Risk Metrics ---
def show_risk_analysis():
    st.header("📉 Portfolio Risk Analysis")
    st.markdown("""
        This section provides key risk metrics for your portfolio stocks.
    """)
    
    # Define data folder
    DATA_DIR = "simulation_price_data_July_1-Aug_30"
    
    # Load all available stock names
    stock_files = glob.glob(os.path.join(DATA_DIR, "simulated_*.csv"))
    all_stock_names = [os.path.basename(f).replace("simulated_", "").replace("_live.csv", "") for f in stock_files]

    # Load portfolio tickers
    portfolio_tickers = load_portfolio_tickers()
    
    if not portfolio_tickers:
        st.warning("No portfolio data found in 'orders.csv' to analyze.")
        return

    # --- Step 1: Load all historical data and calculate daily returns ---
    all_returns = {}
    for ticker in all_stock_names:
        file_path = os.path.join(DATA_DIR, f"simulated_{ticker}_live.csv")
        try:
            df = pd.read_csv(file_path, index_col='timestamp', parse_dates=True)
            df.sort_index(inplace=True)
            df['Daily_Return'] = df['close'].pct_change()
            all_returns[ticker] = df['Daily_Return']
        except FileNotFoundError:
            continue

    if not all_returns:
        st.error("No historical data found to perform risk analysis.")
        return

    returns_df = pd.DataFrame(all_returns)
    returns_df = returns_df.dropna()
    
    if returns_df.empty:
        st.warning("Historical data is too short to calculate returns.")
        return

    # --- Step 2: Create a mock market index ---
    returns_df['Market'] = returns_df.mean(axis=1)

    # --- Step 3: Calculate Metrics for Portfolio Stocks ---
    risk_metrics = []
    for ticker in portfolio_tickers:
        if ticker in returns_df.columns:
            # Calculate Standard Deviation
            std_dev = returns_df[ticker].std() * np.sqrt(252) # Annualized Std Dev

            # Calculate Beta
            covariance = returns_df[[ticker, 'Market']].cov().iloc[0, 1]
            market_variance = returns_df['Market'].var()
            beta = covariance / market_variance if market_variance != 0 else np.nan
            
            risk_metrics.append({
                'Ticker': ticker,
                'Annualized Standard Deviation (Volatility)': std_dev,
                'Beta': beta
            })
    
    # --- Step 4: Display the results as a DataFrame and a Graph ---
    if risk_metrics:
        risk_df = pd.DataFrame(risk_metrics).round(2)
        st.dataframe(risk_df, use_container_width=True)

        st.markdown("---")
        st.subheader("Risk & Volatility Scatter Plot")
        
        # Create the scatter plot
        fig = px.scatter(
            risk_df,
            x='Beta',
            y='Annualized Standard Deviation (Volatility)',
            text='Ticker',
            title='Stock Risk Profile: Volatility vs. Market Sensitivity',
            hover_name='Ticker',
            color='Beta' # Color the points based on their beta value
        )
        
        # Customize the layout
        fig.update_traces(textposition='top center')
        cols = st.columns([1,1])
        with cols[0]:
            st.plotly_chart(fig, use_container_width=True)

        with cols[1]:
            st.subheader("Explanation of Metrics:")
            st.markdown(
                "**Standard Deviation (Volatility):** A measure of how much a stock's daily returns fluctuate. "
                "A higher value indicates a more volatile (and therefore riskier) stock."
            )
            st.markdown(
                "**Beta:** Measures a stock's volatility relative to the overall market. "
                "A value greater than 1 suggests the stock is more volatile than the market, "
                "while a value less than 1 suggests it's less volatile."
            )
    else:
        st.warning("No risk metrics could be calculated for the stocks in your portfolio.")
        
# --- Run the Risk Analysis Function ---
if __name__ == "__main__":
    show_risk_analysis()