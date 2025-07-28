import streamlit as st
import pandas as pd
import random
import os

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

st.title("📈 Mock Order Placement")

with st.form("order_form"):
    st.subheader("Place a Mock Order")
    ticker = st.text_input("Ticker Symbol (e.g., AAPL, TSLA)").upper()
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
                price = float(input_price) if input_price else round(random.uniform(100, 1000), 2)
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
st.info(f"💰 Available Funds: ₹{st.session_state.funds:.2f}")

# Show ledger
st.subheader("📜 Trade Ledger")
st.dataframe(st.session_state.orders, use_container_width=True)
