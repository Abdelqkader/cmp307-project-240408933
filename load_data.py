# loads the Kaggle telco dataset into the customers table (run once)
import pandas as pd
import psycopg2

conn = psycopg2.connect(host="localhost", port=5432, dbname="churn",
                        user="student", password="student123")
cur = conn.cursor()

df = pd.read_csv("data/telco_churn.csv")

# TotalCharges has some empty values (new customers with tenure 0)
df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")

sql = """INSERT INTO customers VALUES
         (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
         ON CONFLICT (customer_id) DO NOTHING"""

rows = []
for _, r in df.iterrows():
    total = None if pd.isna(r["TotalCharges"]) else float(r["TotalCharges"])
    rows.append((r["customerID"], r["gender"], int(r["SeniorCitizen"]), r["Partner"],
                 r["Dependents"], int(r["tenure"]), r["PhoneService"], r["MultipleLines"],
                 r["InternetService"], r["OnlineSecurity"], r["OnlineBackup"],
                 r["DeviceProtection"], r["TechSupport"], r["StreamingTV"],
                 r["StreamingMovies"], r["Contract"], r["PaperlessBilling"],
                 r["PaymentMethod"], float(r["MonthlyCharges"]), total, r["Churn"]))

cur.executemany(sql, rows)
conn.commit()

cur.execute("SELECT COUNT(*) FROM customers")
print("customers in database:", cur.fetchone()[0])

cur.close()
conn.close()
