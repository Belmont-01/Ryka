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

    password = st.text_input("Enter password", type="password", key="auth_pw")
    if st.button("Unlock"):
        if password == st.secrets["APP_PASSWORD"]:
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("Incorrect password.")

    st.stop()
    return False
