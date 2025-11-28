import pandas as pd
import mysql.connector


df = pd.read_csv("./ipl_deliveries.csv")
teams = {}

for match_id, sub in df.groupby("match_id"):
    team1 = sub["batting_team"].iloc[0]  
    team2 = sub["bowling_team"].iloc[0] 
    teams[match_id] = (team1, team2)

team_map = {mid: (vals[0], vals[1]) for mid, vals in teams.items()}

match_total = df.groupby(['match_id', 'batting_team'], as_index=False)['total_runs'].sum()

records = []

for match_id, sub in df.groupby("match_id"):

    team1, team2 = team_map[match_id]

    bat_stats = sub.groupby("batter").agg(
        runs_scored=("batsman_runs", "sum"),
        balls_faced=("ball", "count"),
        fours=("batsman_runs", lambda x: (x == 4).sum()),
        sixes=("batsman_runs", lambda x: (x == 6).sum())
    )
    bat_stats["strike_rate"] = (bat_stats["runs_scored"] / bat_stats["balls_faced"]) * 100

    bowl_runs = sub.groupby("bowler")["total_runs"].sum()

    ball_count = sub.groupby("bowler")["ball"].count()

    economy = (bowl_runs * 6 / ball_count).fillna(0)

    wickets = sub[sub["is_wicket"] == 1].groupby("bowler")["player_dismissed"].count()
    wickets = wickets.reindex(bowl_runs.index, fill_value=0)

    maiden = (
        sub.groupby(["bowler", "over"])["total_runs"].sum()
        .reset_index()
        .groupby("bowler")["total_runs"]
        .apply(lambda x: (x == 0).sum())
    )
    maiden = maiden.reindex(bowl_runs.index, fill_value=0)


    players = set(bat_stats.index) | set(bowl_runs.index)
    for p in players:
        rec = {
            "match_id": match_id,
            "team_1": team1,
            "team_2": team2,
            "player_name": p,
            "runs_scored": bat_stats["runs_scored"].get(p, 0),
            "balls_faced": bat_stats["balls_faced"].get(p, 0),
            "fours": bat_stats["fours"].get(p, 0),
            "sixes": bat_stats["sixes"].get(p, 0),
            "strike_rate": bat_stats["strike_rate"].get(p, 0),
            "wickets": wickets.get(p, 0),
            "economy": economy.get(p, 0),
            "maidens": maiden.get(p, 0),
        }
        print(f"record is : {rec}")
        records.append(rec)

df_final = pd.DataFrame(records)

DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")
DB_HOST = os.getenv("DB_HOST")
DB_NAME = os.getenv("DB_NAME")

conn = mysql.connector.connect(
    host=DB_HOST,
    user=DB_USER,
    password=DB_PASS,
    database=DB_NAME
)
cursor = conn.cursor()

insert_sql = """
INSERT INTO matches (
    match_id, team_1, team_2, player_name,
    runs_scored, balls_faced, fours, sixes, strike_rate,
    wickets, economy, maidens
)
VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s);

"""
cols = [
    "match_id", "team_1", "team_2", "player_name",
    "runs_scored", "balls_faced", "fours", "sixes", "strike_rate",
    "wickets", "economy", "maidens"
]

for _, row in df_final[cols].iterrows():
    cursor.execute(insert_sql, tuple(row[col] for col in cols))


conn.commit()
cursor.close()
conn.close()

