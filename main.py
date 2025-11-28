import os
import logging
from pydantic import BaseModel
import google.generativeai as genai
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_google_genai import ChatGoogleGenerativeAI
from adapters.sql_adapter import get_db

genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

db = get_db()

def get_schema(context):
    user_query = context.get("question", "")

    if any(word in user_query.lower() for word in ["last match", "deliveries", "ball", "over", "innings", "century", "dismissal"]):
        return """
TABLE: ipl (ball-by-ball, NOT matchwise)

IMPORTANT TRUTHS:
• Each row = ONE DELIVERY.
• To compute runs/score for a batter, we must SUM(runs_by_bat).
• Last match = MAX(match_id) for that batter.
• No match_date, match_type, strike_rate, or results column exists.

RULES:
• Use SUM() for runs/fours/sixes.
• is_wicket = 1 AND player_dismissed = batter for dismissals.
• Do not invent columns.
• Use exact player names from ChromaDB.

COLUMNS:
id, match_id, inning, batting_team, bowling_team, over_number, ball_number,
batter, bowler, non_striker, runs_by_bat, extra_runs, total_runs,
extras_type, is_wicket, player_dismissed, dismissal_kind, fielder
"""
    else:
        return """
TABLE: matches (matchwise aggregated per player per match)

IMPORTANT TRUTHS:
• Each row = ONE PLAYER in ONE MATCH.
• Runs, balls, boundaries, wickets, economy, maidens, catches are already aggregated.
• Columns: match_id, team_1, team_2, player_name, runs_scored, balls_faced, fours, sixes, strike_rate, wickets, economy, maidens, catches

RULES:
• For runs/fours/sixes/strike_rate → read directly from columns.
• For wickets/maidens/economy → read directly from columns.
• Do not invent or guess missing columns.
• Use exact player names from ChromaDB.
"""


# ---------------- LLM (Gemini 2.5 Flash) ----------------
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0.1,
    max_output_tokens=1024,
    top_p=0.8
)

template_sql = """
You are a SQL expert. Using ONLY the table schema below, generate the SQL query.

{schema}

Question: {question}
SQL Query:
"""
prompt_sql = ChatPromptTemplate.from_template(template_sql)

sql_chain = (
    RunnablePassthrough.assign(schema=get_schema)
    | prompt_sql
    | llm.bind(stop=["\nSQLResult:"])
    | StrOutputParser()
)

template_nl = """
Write a friendly natural language answer based on the SQL result.

{schema}
Question: {question}
SQL Query: {query}
SQL Response: {response}

Answer:
"""
prompt_nl = ChatPromptTemplate.from_template(template_nl)

full_chain = (
    RunnablePassthrough.assign(schema=get_schema)
    | prompt_nl
    | llm
    | StrOutputParser()
)


def convert_nl_resp(user_query: str):
    print("User Query:", user_query)

    generated_sql = sql_chain.invoke({"question": user_query}).strip()
    print("Generated SQL:", generated_sql)

    generated_sql = generated_sql.replace("```sql", "").replace("```", "").strip()
    print(f"formatted sql query : {generated_sql}")

    if "SELECT" in generated_sql.upper():
        logging.info("about to execute the sql query ----")
        try:
            print("about to execute sql query ---")
            db_response = db.run(generated_sql)
            print("SQL Executed Successfully")

            return full_chain.invoke({
                "question": user_query,
                "query": generated_sql,
                "response": db_response
            })

        except Exception as e:
            print("SQL Error:", e)
            return "I’m unable to fetch the result due to a database problem."

if __name__ == "__main__":
    while True:
        q = input("\nAsk cricket question: ")
        print(convert_nl_resp(q))
