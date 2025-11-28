import pandas as pd
from sqlalchemy import create_engine


csv_file = "./ipl_deliveries.csv"

engine = create_engine("mysql+mysqlconnector://root:Better#247@localhost/cricket")

df = pd.read_csv(csv_file)

df.to_sql("ipl", con=engine, if_exists="append", index=False)

print("CSV loaded successfully into cricket.ipl")
