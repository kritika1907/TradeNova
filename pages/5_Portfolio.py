import os
import glob
import streamlit as st
import pandas as pd
import plotly.graph_objs as go
import plotly.express as px
import numpy as np
from streamlit_autorefresh import st_autorefresh
import datetime

# --- Session Management ---
if 'logged_in' not in st.session_state or not st.session_state.logged_in:
    st.switch_page("./Login.py")
    st.stop()
    
if 'simulated_prices' not in st.session_state:
    st.session_state['simulated_prices'] = {}

st.set_page_config(layout="wide")
logged_in_username = st.session_state.get("username", None)
if not logged_in_username:
    st.warning("Please log in to continue.")
    st.page_link("Login.py", label="Login", icon="🏠")
    st.stop()

# --- Global Data ---
DATA_FOLDER_LIVE = "simulation_price_data_July_1-Aug_30"
DATA_FOLDER_HISTORICAL = "simulation_historical_data"
ORDERS_FILE = "orders.csv"

st_autorefresh(interval=60000, key="data_refresh")

current_datetime = datetime.datetime.now()
st.markdown(f"**Current Date and Time (Refreshes every minute):** `{current_datetime}`")

def load_orders(file_path, username):
    """
    Loads the orders CSV file and filters it by username.
    Returns the filtered DataFrame or None if an error occurs or no data is found.
    """
    if not os.path.exists(file_path):
        st.error(f"Error: `{file_path}` not found. Please ensure the file exists.")
        return None
    try:
        df = pd.read_csv(file_path)
        # Filter the DataFrame based on the provided username
        user_df = df[df['Username'] == username].copy()
        if user_df.empty:
            st.info(f"No transactions found for user: **{username}**.")
            st.stop()
        return user_df
    except Exception as e:
        st.error(f"Error reading `{file_path}`: {e}")
        return None
        
# The rest of your functions (get_simulated_prices, get_latest_prices, etc.) remain unchanged
# as they will now receive the correctly filtered DataFrame.

def get_simulated_prices(tickers):
    """
    Loads the price for each ticker at a specific historical time (current time minus 3 hours) from a CSV file.
    """
    price_data = []  # A list to store dictionaries of ticker and price
    target_datetime = datetime.datetime.now() - datetime.timedelta(hours=0)

    for ticker in tickers:
        file_path = os.path.join(DATA_FOLDER_LIVE, f"simulated_{ticker}_live.csv")
        try:
            df = pd.read_csv(file_path)
            df['timestamp'] = df['timestamp'].str.split('.').str[0]
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.set_index('timestamp')
            price_row = df.asof(target_datetime)
            
            if price_row is not None and not price_row.empty:
                new_price = price_row['close']
            else:
                st.warning(f"No data found for {ticker} at or before {target_datetime}. Using the earliest available price.")
                new_price = df['close'].iloc[0]

        except (FileNotFoundError, KeyError, IndexError) as e:
            st.warning(f"Could not load or find price data for {ticker}. Error: {e}")
            new_price = 0.0

        st.session_state['simulated_prices'][ticker] = new_price
        price_data.append({'Ticker': ticker, 'Price': new_price})

    if price_data:
        prices_df = pd.DataFrame(price_data)
        prices_df['Price'] = prices_df['Price'].apply(lambda x: f"₹{x:,.2f}")
        prices_df = prices_df.set_index('Ticker')
        st.subheader(f"Latest Prices (based on time: {target_datetime.strftime('%Y-%m-%d %H:%M:%S')})")
        st.dataframe(prices_df.T, use_container_width=True)
    else:
        st.info("No simulated price data to display.")
        
    return st.session_state['simulated_prices']

def get_latest_prices(tickers, directory):
    """
    Loads the latest closing price for each ticker from individual CSV files.
    """
    latest_prices = {}
    price_strings = []
    for ticker in tickers:
        file_path = os.path.join(directory, f"simulated_{ticker}_live.csv")
        if os.path.exists(file_path):
            try:
                live_price_df = pd.read_csv(file_path)
                latest_price = live_price_df['close'].iloc[-1]
                latest_prices[ticker] = latest_price
                price_strings.append(f"{ticker}: ${latest_price:,.2f}")
            
            except KeyError:
                st.warning(f"The 'close' column was not found in the file for {ticker}.")
            except Exception as e:
                st.warning(f"Could not read data for {ticker}. Error: {e}")
        else:
            st.warning(f"Live price file for {ticker} not found. Skipping.")
    
    return latest_prices

def calculate_portfolio_pnl(orders_df, live_prices, as_of_date=None):
    """
    Calculates portfolio's net position, P&L, and market value.
    Returns a DataFrame with the summary.
    """
    if 'timestamp' in orders_df.columns:
        orders_df['timestamp'] = pd.to_datetime(orders_df['timestamp'])
    else:
        raise ValueError("orders_df must contain a 'timestamp' column for date-based calculations.")

    if as_of_date:
        filled_orders = orders_df[(orders_df['Status'] == 'Filled') & (orders_df['timestamp'] <= as_of_date)].copy()
    else:
        filled_orders = orders_df[orders_df['Status'] == 'Filled'].copy()

    net_positions = filled_orders.groupby('Ticker').apply(
        lambda x: x[x['Action'] == 'Buy']['Quantity'].sum() - x[x['Action'] == 'Sell']['Quantity'].sum()
    ).rename('Net Quantity')

    buy_values = filled_orders[filled_orders['Action'] == 'Buy'].groupby('Ticker')['Total'].sum().rename('Total Buy Value')
    buy_quantities = filled_orders[filled_orders['Action'] == 'Buy'].groupby('Ticker')['Quantity'].sum()
    avg_costs = (buy_values / buy_quantities).rename('Average Cost').fillna(0)
    
    final_results = pd.DataFrame({
        'Net Quantity': net_positions,
        'Average Cost': avg_costs,
    }).fillna(0)

    sell_values = filled_orders[filled_orders['Action'] == 'Sell'].groupby('Ticker')['Total'].sum()
    shares_sold = filled_orders[orders_df['Action'] == 'Sell'].groupby('Ticker')['Quantity'].sum()
    realized_pnl = sell_values.fillna(0) - (shares_sold.fillna(0) * final_results['Average Cost'])
    final_results['Realized P&L'] = realized_pnl.fillna(0)

    final_results['Market Value'] = final_results.apply(
        lambda row: row['Net Quantity'] * live_prices.get(row.name, 0), axis=1
    )
    final_results['Unrealized P&L'] = final_results['Market Value'] - (final_results['Net Quantity'] * final_results['Average Cost'])
    
    for col in ['Average Cost', 'Realized P&L', 'Market Value', 'Unrealized P&L']:
        final_results[col] = final_results[col].map(lambda x: f'${x:,.2f}' if isinstance(x, (int, float)) else x)
    
    return final_results


def create_position_chart(df):
    """
    Creates a Plotly bar chart for net positions.
    """
    chart_df = df.copy()
    chart_df['Net Quantity'] = pd.to_numeric(
        chart_df['Net Quantity'].astype(str).str.replace('[$,]', '', regex=True).replace('N/A .*', '0', regex=True),
        errors='coerce'
    )
    chart_df = chart_df.reset_index().rename(columns={'index': 'Ticker'})
    chart_df['Color'] = chart_df['Net Quantity'].apply(lambda x: 'green' if x > 0 else 'red')
    
    fig = px.bar(
        chart_df,
        x='Ticker',
        y='Net Quantity',
        color='Color',
        color_discrete_map={'green': 'green', 'red': 'red'},
        title='Portfolio Net Positions',
        labels={'Net Quantity': 'Net Quantity of Shares'}
    )
    fig.update_layout(showlegend=False)
    return fig

def load_risk_data(tickers, historical_data_folder):
    """
    Loads historical data for risk metric calculations.
    """
    historical_dfs = {}
    for ticker in tickers:
        file_path = os.path.join(historical_data_folder, f'{ticker}_2025_historical.csv')
        if os.path.exists(file_path):
            try:
                historical_dfs[ticker] = pd.read_csv(file_path, index_col='timestamp', parse_dates=True)
            except Exception as e:
                st.warning(f"Error reading historical data for {ticker}: {e}")
    return historical_dfs

def calculate_risk_metrics(historical_dfs):
    """
    Calculates annualized standard deviation (volatility) and beta.
    """
    if not historical_dfs:
        return None

    aligned_df = pd.concat([df['close'] for df in historical_dfs.values()], axis=1)
    aligned_df.columns = historical_dfs.keys()
    daily_returns = aligned_df.pct_change().dropna()
    
    if daily_returns.empty:
        return None

    market_returns = daily_returns.mean(axis=1)

    risk_data = []
    for ticker in daily_returns.columns:
        volatility = daily_returns[ticker].std() * np.sqrt(252)
        if market_returns.var() != 0:
            beta = daily_returns[ticker].cov(market_returns) / market_returns.var()
        else:
            beta = 0 # Avoid division by zero
        
        risk_data.append({
            'Ticker': ticker,
            'Annualized Standard Deviation (Volatility)': volatility,
            'Beta': beta
        })
    return pd.DataFrame(risk_data)

# --- Main Streamlit App Layout ---
st.title(f"Portfolio Dashboard for {logged_in_username}")
st.markdown("---")

# Load the orders and filter them by the logged-in user
user_orders_df = load_orders(ORDERS_FILE, logged_in_username)

# The rest of the code now works with the filtered DataFrame `user_orders_df`
if user_orders_df is not None:
    # --- Section 1: Portfolio Holdings and P&L Summary ---
    st.header("Current Portfolio Holdings")
    
    portfolio_tickers = user_orders_df['Ticker'].unique().tolist()
    st.write(f"Holdings: {', '.join(portfolio_tickers)}")

    # Load live prices for P&L calculation
    live_prices = get_latest_prices(portfolio_tickers, DATA_FOLDER_LIVE)
    simulated_prices = get_simulated_prices(portfolio_tickers)

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("### Portfolio Allocation")
        df_filled = user_orders_df[user_orders_df['Status'] == 'Filled']
        holdings_df = df_filled.groupby(['Ticker', 'Action'])['Quantity'].sum().unstack(fill_value=0)
        holdings_df['Net Quantity'] = holdings_df.get('Buy', 0) - holdings_df.get('Sell', 0)
        holdings_df = holdings_df[holdings_df['Net Quantity'] > 0]
        
        holdings_df['Market Value'] = holdings_df.apply(lambda row: row['Net Quantity'] * simulated_prices.get(row.name, 0), axis=1)

        if not holdings_df.empty and holdings_df['Market Value'].sum() > 0:
            fig_pie = go.Figure(data=[
                go.Pie(labels=holdings_df.index, values=holdings_df['Market Value'], hole=0.4)
            ])
            fig_pie.update_layout(title="Current Portfolio Allocation (by Value)")
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.table(holdings_df)
            st.info("No holdings available to display in the pie chart.")

    with col2:
        st.markdown("### Portfolio Summary & P&L")
        
        selected_date = st.date_input("View portfolio as of:", value=datetime.date.today())
        selected_time = st.time_input("View portfolio as of time:", value=datetime.time(14,0,0))
        
        combined_datetime = datetime.datetime.combine(selected_date, selected_time)
        as_of_datetime = pd.to_datetime(combined_datetime)
        
        st.markdown(as_of_datetime)
        portfolio_summary = calculate_portfolio_pnl(user_orders_df, simulated_prices, as_of_datetime)

        if not portfolio_summary.empty:
            st.dataframe(
                portfolio_summary[['Net Quantity', 'Average Cost', 'Market Value', 'Unrealized P&L', 'Realized P&L']],
                use_container_width=True
            )
        else:
            st.info("No filled transactions found on or before the selected date.")
        
        total_unrealized = pd.to_numeric(portfolio_summary['Unrealized P&L'].str.replace('[$,]', '', regex=True), errors='coerce').sum()
        total_realized = pd.to_numeric(portfolio_summary['Realized P&L'].str.replace('[$,]', '', regex=True), errors='coerce').sum()
        total_pnl = total_unrealized + total_realized
        st.metric(label="Total Net Profit/Loss", value=f"${total_pnl:,.2f}")

    st.markdown("---")
    st.header("Portfolio Positions")
    col1, col2 = st.columns(2)
    with col1:
        position_chart = create_position_chart(portfolio_summary)
        st.plotly_chart(position_chart, use_container_width=True)
    with col2:
        st.markdown(
            """
            This bar chart visualizes your **Net Quantity of Shares** for each ticker in your portfolio.
            * **Green Bars (Positive Quantity):** Indicate a **long position**, meaning you own these shares.
            * **Red Bars (Negative Quantity):** Indicate a **short position**, meaning you have sold shares you don't own.
            This chart helps you quickly understand your exposure to each stock.
            """
        )
    st.markdown("---")

    # --- Section 2: Stock Price Trends Visualizer ---
    st.title("Stock Price Trends Visualizer")
    file_list = glob.glob(os.path.join(DATA_FOLDER_LIVE, "simulated_*.csv"))
    all_stock_names = [
        os.path.basename(file).replace("simulated_", "").replace("_live.csv", "")
        for file in file_list
    ]

    if not all_stock_names:
        st.error(f"No stock data files found in the '{DATA_FOLDER_LIVE}' folder.")
    else:
        selected_stocks = st.multiselect(
            "Choose stocks to compare", 
            all_stock_names, 
            default=all_stock_names[:2]
        )

        if selected_stocks:
            all_dfs = []
            for stock in selected_stocks:
                file_path = os.path.join(DATA_FOLDER_LIVE, f"simulated_{stock}_live.csv")
                try:
                    df = pd.read_csv(file_path).rename(columns={'Date': 'timestamp', 'Open': 'open', 'High': 'high', 'Low': 'low', 'Close': 'close'})
                    df['timestamp'] = df['timestamp'].str.split('.').str[0]
                    df['timestamp'] = pd.to_datetime(df['timestamp'])
                    df['stock_ticker'] = stock
                    all_dfs.append(df)
                except (FileNotFoundError, KeyError) as e:
                    st.warning(f"Could not load data for {stock}. Error: {e}")
            
            if all_dfs:
                combined_df = pd.concat(all_dfs, ignore_index=True)

                def plot_stock_trend(df, column, title):
                    fig = px.line(df, x='timestamp', y=column, color='stock_ticker', 
                                  title=title, labels={'timestamp': 'Date', column: 'Price', 'stock_ticker': 'Stock'})
                    fig.update_layout(height=400)
                    return fig

                st.subheader(f"Price Trends for {', '.join(selected_stocks)}")
                col1_chart, col2_chart = st.columns(2)
                
                with col1_chart:
                    st.plotly_chart(plot_stock_trend(combined_df, 'open', 'Open Price Over Time'), use_container_width=True)
                    st.plotly_chart(plot_stock_trend(combined_df, 'high', 'High Price Over Time'), use_container_width=True)
                
                with col2_chart:
                    st.plotly_chart(plot_stock_trend(combined_df, 'close', 'Close Price Over Time'), use_container_width=True)
                    st.plotly_chart(plot_stock_trend(combined_df, 'low', 'Low Price Over Time'), use_container_width=True)
            else:
                st.info("No data available for the selected stocks.")
        else:
            st.info("Please select at least one stock to display.")
    st.markdown("---")

    # --- Section 3: Risk Analysis ---
    st.header("Risk Analysis")
    historical_dfs = load_risk_data(portfolio_tickers, DATA_FOLDER_HISTORICAL)
    risk_df = calculate_risk_metrics(historical_dfs)

    if risk_df is not None and not risk_df.empty:
        col1_risk, col2_risk = st.columns(2)

        with col1_risk:
            st.subheader("Volatility Plot (Annualized Standard Deviation)")
            fig_volatility = px.bar(
                risk_df,
                x='Ticker',
                y='Annualized Standard Deviation (Volatility)',
                title='Stock Volatility',
                labels={'Annualized Standard Deviation (Volatility)': 'Annualized Standard Deviation'}
            )
            st.plotly_chart(fig_volatility, use_container_width=True)
            st.markdown(
                "**Explanation:** Volatility quantifies price swings and risk. A higher standard deviation indicates greater price variation."
            )
            st.markdown(
                "**Formula:** Annualized Standard Deviation $= {Daily Standard Deviation} * \sqrt{252}$"
            )

        with col2_risk:
            st.subheader("Beta Plot")
            fig_beta = px.bar(
                risk_df,
                x='Ticker',
                y='Beta',
                title='Stock Beta',
                labels={'Beta': 'Beta Value'}
            )
            st.plotly_chart(fig_beta, use_container_width=True)
            st.markdown(
                "**Explanation:** Beta measures a stock's volatility relative to the market. A beta of 1 moves with the market; >1 is more volatile, <1 is less volatile."
            )
            st.markdown(
                "**Formula:** $\\beta = \\frac{\\text{Covariance}(\\text{Stock Returns}, \\text{Market Returns})}{\\text{Variance}(\\text{Market Returns})}$"
            )
    else:
        st.warning("No risk metrics could be calculated for the stocks in your portfolio.")