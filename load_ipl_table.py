import pandas as pd
from sqlalchemy import create_engine

DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "cricket")

csv_file = "./ipl_deliveries.csv"

engine = create_engine(f"mysql+mysqlconnector://{DB_USER}:{DB_PASS}@{DB_HOST}/{DB_NAME}")

df = pd.read_csv(csv_file)

df.to_sql("ipl", con=engine, if_exists="append", index=False)

print("CSV loaded successfully into cricket.ipl")
