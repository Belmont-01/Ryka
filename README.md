# Ryka — Performance Tracking Dashboard

Built by Ryan Kyalo. Turns any CSV, Excel, or JSON file into a live analytics dashboard.

**Live demo:** https://ryka-analytics.streamlit.app
**GitHub:** https://github.com/Belmont-01/Ryka
**Contact:** kenshiryan421@gmail.com

## Setup

```bash
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
streamlit run app.py
