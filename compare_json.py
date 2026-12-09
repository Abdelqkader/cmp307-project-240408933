# small test: same data stored as normal table vs JSONB documents
# compares how long it takes to read the data for the model
import time
import warnings
warnings.filterwarnings("ignore")  # hide pandas warning about psycopg2
import pandas as pd
import psycopg2

conn = psycopg2.connect(host="localhost", port=5432, dbname="churn",
                        user="student", password="student123")
cur = conn.cursor()

# copy customers into a JSONB table (one document per customer)
cur.execute("DROP TABLE IF EXISTS customers_json")
cur.execute("CREATE TABLE customers_json (id SERIAL PRIMARY KEY, doc JSONB)")
cur.execute("INSERT INTO customers_json (doc) SELECT row_to_json(c)::jsonb FROM customers c")
conn.commit()

cur.execute("SELECT pg_size_pretty(pg_total_relation_size('customers')), "
            "pg_size_pretty(pg_total_relation_size('customers_json'))")
size_table, size_json = cur.fetchone()

def avg_time(sql, n=10):
    total = 0
    for _ in range(n):
        start = time.time()
        pd.read_sql(sql, conn)
        total += time.time() - start
    return total / n

t_table = avg_time("SELECT * FROM customers")
t_json = avg_time("SELECT doc FROM customers_json")
t_json_cols = avg_time("""SELECT doc->>'customer_id' AS customer_id, doc->>'contract' AS contract,
                          (doc->>'tenure')::int AS tenure,
                          (doc->>'monthly_charges')::numeric AS monthly_charges
                          FROM customers_json""")
t_table_cols = avg_time("SELECT customer_id, contract, tenure, monthly_charges FROM customers")

print(f"size  -> table: {size_table}, jsonb: {size_json}")
print(f"read all      -> table: {t_table*1000:.1f} ms, jsonb: {t_json*1000:.1f} ms")
print(f"read 4 fields -> table: {t_table_cols*1000:.1f} ms, jsonb: {t_json_cols*1000:.1f} ms")

cur.close()
conn.close()
