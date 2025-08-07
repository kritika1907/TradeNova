import streamlit as st
import pandas as pd
import os
import glob
import json
import plotly.express as px

if 'logged_in' not in st.session_state or not st.session_state.logged_in:
    st.switch_page("./Login.py")
    st.stop()

# --- Page Configuration ---
st.set_page_config(layout="wide")

# --- Function to load portfolio tickers from orders.csv ---
def load_portfolio_tickers(file_path='orders.csv'):
    """Loads a list of unique stock tickers from the user's orders file."""
    if not os.path.exists(file_path):
        # A portfolio file is not essential for the news feature, so we just return an empty list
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

# --- Function to load all stock names from the data folder ---
def get_all_stock_names(folder_path):
    """Retrieves all available stock tickers from the data folder."""
    file_list = glob.glob(os.path.join(folder_path, "simulated_*.csv"))
    stock_names = [os.path.basename(f).replace("simulated_", "").replace("_live.csv", "") for f in file_list]
    return stock_names

# --- Function to load and process all news data from a folder ---
def load_all_news_data(folder_path):
    """Loads and processes news data from all JSON files in a given folder."""
    all_articles = []
    file_list = glob.glob(os.path.join(folder_path, "*.json"))
    
    for file_path in file_list:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                news_by_date = json.load(f)
            
            for date_key, articles_list in news_by_date.items():
                for article in articles_list:
                    title = article.get('title')
                    time_published = article.get('time_published')
                    
                    for ticker_info in article.get('ticker_sentiment', []):
                        all_articles.append({
                            'title': title,
                            'time_published': time_published,
                            'ticker': ticker_info.get('ticker'),
                            'sentiment': ticker_info.get('ticker_sentiment_label'),
                            'sentiment_score': float(ticker_info.get('ticker_sentiment_score', 0)),
                        })
        except (FileNotFoundError, json.JSONDecodeError) as e:
            st.error(f"Error processing {file_path}: {e}")
            continue
            
    df_news = pd.DataFrame(all_articles)
    if not df_news.empty:
        df_news['time_published'] = pd.to_datetime(df_news['time_published'], format='%Y%m%dT%H%M%S')
    return df_news

# --- Main App Logic ---
st.title("Stock & News Insights Dashboard")

# Define file paths
stock_data_folder = "simulation_price_data_July_1-Aug_30"
news_data_folder = "simulation_news_data_July_1-Aug_30"

# Load the user's portfolio tickers and all available stock names
my_portfolio_tickers = load_portfolio_tickers()
all_stock_names = get_all_stock_names(stock_data_folder)

# Load news data
df_news = load_all_news_data(news_data_folder)

# --- User Multiselect for Sentiment and News ---
st.subheader("Select Stocks for News & Sentiment Analysis")
if all_stock_names:
    # Use a multiselect for the user to choose any stock, defaulting to their portfolio if available
    default_selection = my_portfolio_tickers if my_portfolio_tickers else all_stock_names[:2]
    selected_news_stocks = st.multiselect(
        "Choose stocks to view news and sentiment for",
        options=all_stock_names,
        default=default_selection
    )
else:
    st.info("No stock data files found to select from.")
    selected_news_stocks = []

# --- Display Sentiment Analysis and News Section ---
if selected_news_stocks and not df_news.empty:
    st.markdown("---")
    
    # Filter for relevant news based on the user's multiselect
    relevant_news = df_news[df_news['ticker'].isin(selected_news_stocks)]

    if not relevant_news.empty:
        # --- Sentiment Bar Chart ---
        st.subheader("Average News Sentiment")
        sentiment_summary = relevant_news.groupby('ticker')['sentiment_score'].mean().reset_index()
        
        fig_sentiment = px.bar(
            sentiment_summary, 
            x='ticker', 
            y='sentiment_score', 
            title="Average News Sentiment for Selected Stocks",
            labels={'ticker': 'Stock Ticker', 'sentiment_score': 'Average Sentiment Score'},
            color='sentiment_score',
            color_continuous_scale=px.colors.diverging.RdYlGn,
            range_color=[-0.3, 0.3] # Adjust based on your sentiment score range
        )
        st.plotly_chart(fig_sentiment, use_container_width=True)

        # --- Detailed News Headlines ---
        st.subheader("Latest Headlines")
        relevant_news = relevant_news.sort_values(by='time_published', ascending=False)
        for stock in selected_news_stocks:
            stock_news = relevant_news[relevant_news['ticker'] == stock]
            if not stock_news.empty:
                with st.expander(f"News for {stock} ({len(stock_news)} articles)"):
                    for _, row in stock_news.iterrows():
                        st.markdown(f"**{row['title']}**")
                        st.markdown(f"Published: `{row['time_published'].strftime('%Y-%m-%d %H:%M')}` | Sentiment: `{row['sentiment']}`")
                        st.markdown("---")
    else:
        st.info("No news articles found for the selected stocks.")

elif not selected_news_stocks:
    st.info("Please select at least one stock to view news and sentiment.")
else:
    st.warning("News data could not be loaded. Please check the news folder.")
