import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src import db, demo
db.init_db(); demo.seed_zones(); demo.generate(); print("Synthetic demo data generated (tagged source='synthetic').")
