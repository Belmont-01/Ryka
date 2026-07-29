"""
Ryka — auth.py
Copyright (c) 2026 Ryan Kyalo. All Rights Reserved.
Contact: kenshiryan421@gmail.com

Password gate for client deployments.
"""

import streamlit as st


def check_password() -> bool:
    if "APP_PASSWORD" not in st.secrets:
        return True

    if st.session_state.get("authenticated", False):
        return True

    st.title("🔒 Ryka")
    st.caption("This dashboard is password protected.")

    # Using st.form allows the user to press "Enter" to submit
    with st.form("password_form"):
        password = st.text_input("Enter password", type="password")
        submitted = st.form_submit_button("Unlock")
        
        if submitted:
            if password == st.secrets["APP_PASSWORD"]:
                st.session_state["authenticated"] = True
                st.rerun()
            else:
                st.error("Incorrect password.")

    st.stop()
    return False