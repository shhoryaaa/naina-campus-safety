@echo off
py -3.11 -m venv .venv || py -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt
python scripts\download_demo.py
python scripts\initialize_db.py
python scripts\generate_demo_data.py
streamlit run app.py
