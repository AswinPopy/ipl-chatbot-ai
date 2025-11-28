import mysql.connector

def get_db():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Better#247",
        database="cricket"
    )

    class DBWrapper:
        def get_table_info(self):
            cursor = conn.cursor()
            cursor.execute("DESCRIBE ipl")     # ⬅ changed from deliveries → ipl
            columns = cursor.fetchall()

            schema_text = "Table: ipl\nColumns:\n"
            for col in columns:
                schema_text += f"- {col[0]}\n"
            return schema_text

        def run(self, query):
            cursor = conn.cursor()
            cursor.execute(query)
            return cursor.fetchall()

    return DBWrapper()
