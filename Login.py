import streamlit as st
import pandas as pd
import os

# --- Page config ---
st.set_page_config(page_title="Login / Sign Up", layout="centered")

# --- Constants ---
USER_CSV = "users.csv"

# --- Initialize CSV if not exists ---
if not os.path.exists(USER_CSV):
    df = pd.DataFrame(columns=["username", "password", "balance"])
    df.to_csv(USER_CSV, index=False)

# --- Functions ---
def load_users():
    return pd.read_csv(USER_CSV)

def save_user(username, password):
    df = load_users()
    if username in df['username'].values:
        return False  # username already exists
    df.loc[len(df)] = [username, password, 25000]  # default balance = 0
    df.to_csv(USER_CSV, index=False)
    return True

def authenticate_user(username, password):
    df = load_users()
    match = df[(df['username'] == username) & (df['password'] == password)]
    return not match.empty

# --- App Logic ---
st.title("🔐 Login / Create Account")

mode = st.radio("Select Option", ["Login", "Create Account"])

with st.form("auth_form"):
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    submitted = st.form_submit_button("Continue")

    if submitted:
        if not username or not password:
            st.warning("Please fill in all fields.")
        else:
            if mode == "Login":
                if authenticate_user(username, password):
                    st.success("Login successful ✅")
                    st.session_state.logged_in = True
                    st.session_state.username = username
                    # Save to localStorage using JS
                    st.markdown(f"""
                        <script>
                        localStorage.setItem("logged_in_user", "{username}");
                        window.location.reload();
                        </script>
                    """, unsafe_allow_html=True)
                else:
                    st.error("Invalid credentials ❌")
            else:  # Create Account
                if save_user(username, password):
                    st.success("Account created successfully! Please login.")
                else:
                    st.warning("Username already exists ❗")

# --- Lock other pages ---
# Add this block to top of all your other pages to restrict access:
# import streamlit as st
# st.set_page_config(layout="wide")
# st.markdown("""
#     <script>
#         const user = localStorage.getItem("logged_in_user");
#         if (!user) window.location.href = "/Login";
#     </script>
# """, unsafe_allow_html=True)

# Show logout button if already logged in
if st.session_state.get("logged_in"):
    if st.button("Logout"):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.markdown("""
            <script>
            localStorage.removeItem("logged_in_user");
            window.location.reload();
            </script>
        """, unsafe_allow_html=True)
