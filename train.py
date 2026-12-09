# 1) read data from PostgreSQL  2) clean it  3) train Random Forest
# 4) print metrics  5) write predictions back to PostgreSQL
import time
import warnings
warnings.filterwarnings("ignore")  # hide pandas warning about psycopg2
import pandas as pd
import psycopg2
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

conn = psycopg2.connect(host="localhost", port=5432, dbname="churn",
                        user="student", password="student123")
cur = conn.cursor()

# ---------- 1. get the data directly from the database ----------
query = """
SELECT customer_id, gender, senior_citizen, partner, dependents, tenure,
       phone_service, multiple_lines, internet_service, online_security,
       online_backup, device_protection, tech_support, streaming_tv,
       streaming_movies, contract, paperless_billing, payment_method,
       monthly_charges, total_charges, churn
FROM customers
"""
start = time.time()
df = pd.read_sql(query, conn)
print(f"read {len(df)} rows from PostgreSQL in {time.time() - start:.3f} s")

# ---------- 2. preprocessing ----------
df["total_charges"] = df["total_charges"].astype(float).fillna(0)
df["monthly_charges"] = df["monthly_charges"].astype(float)

y = (df["churn"] == "Yes").astype(int)          # target: 1 = left, 0 = stayed
X = df.drop(columns=["customer_id", "churn"])
X = pd.get_dummies(X)                            # text columns -> 0/1 columns

# ---------- 3. train / test split and training ----------
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y)

model = RandomForestClassifier(n_estimators=200, max_depth=10,
                               class_weight="balanced", random_state=42)
model.fit(X_train, y_train)

# ---------- 4. evaluation ----------
y_pred = model.predict(X_test)
acc = accuracy_score(y_test, y_pred)
prec = precision_score(y_test, y_pred)
rec = recall_score(y_test, y_pred)
f1 = f1_score(y_test, y_pred)

print("accuracy :", round(acc, 4))
print("precision:", round(prec, 4))
print("recall   :", round(rec, 4))
print("f1 score :", round(f1, 4))
print("confusion matrix [[TN FP] [FN TP]]:")
print(confusion_matrix(y_test, y_pred))

# top 5 most important features
imp = pd.Series(model.feature_importances_, index=X.columns).sort_values(ascending=False)
print("\nmost important features:")
print(imp.head(5))

# ---------- 5. save results back to the database ----------
cur.execute("""INSERT INTO model_runs (model_name, accuracy, precision_, recall, f1_score,
               train_rows, test_rows) VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING run_id""",
            ("RandomForest", acc, prec, rec, f1, len(X_train), len(X_test)))
run_id = cur.fetchone()[0]

probs = model.predict_proba(X)[:, 1]   # churn probability for every customer

def risk(p):
    if p >= 0.7:
        return "High"
    elif p >= 0.4:
        return "Medium"
    return "Low"

rows = []
for cid, p in zip(df["customer_id"], probs):
    rows.append((cid, run_id, round(float(p), 4), "Yes" if p >= 0.5 else "No", risk(p)))

start = time.time()
cur.executemany("""INSERT INTO predictions (customer_id, run_id, churn_probability,
                   predicted_churn, risk_level) VALUES (%s,%s,%s,%s,%s)""", rows)
conn.commit()
print(f"\nsaved {len(rows)} predictions (run {run_id}) in {time.time() - start:.3f} s")

cur.close()
conn.close()
