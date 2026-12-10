# Predicting Customer Churn with PostgreSQL and a Random Forest

### How I connected a database and a machine learning model in both directions — CMP307 Database Management Systems project

*Abdulkader Almslem — 240408933*

---

Most machine learning tutorials start with `pd.read_csv()`. In real systems, though, the data lives in a database, and the model's results also have to go back there so other applications can use them. In this project I built a small system that does exactly that: customer data is stored in PostgreSQL, a Random Forest model reads it with SQL, and the predictions are written back into the database and shown on a web page.

The code is on GitHub: https://github.com/Abdelqkader/cmp307-project-240408933

## The problem: customer churn

Customer churn means a customer stops using a company's service. For a telecom company, finding a new customer costs more than keeping an old one, so it helps to know early which customers are likely to leave and offer them something before they go.

I used the **Telco Customer Churn** dataset from Kaggle: 7043 customers, 21 columns (contract type, tenure, monthly charges, internet service, payment method and whether the customer left).

The question of the project: *can customer data be stored in a database, used by a model, and the model's predictions be saved back into the same database?*

## Why PostgreSQL

- The data is tabular: every customer has the same 21 columns, so a relational database fits it naturally.
- PostgreSQL is open source, stable and supports ACID transactions.
- It supports both relational tables and JSONB documents, so I could compare the two structures in the same system.
- It runs easily in Docker, and we used it in our lab sessions.

## System architecture

![System architecture](https://raw.githubusercontent.com/Abdelqkader/cmp307-project-240408933/main/diagrams/architecture.png)

Everything runs on a single machine:

- **PostgreSQL 16 in Docker** stores customers, model runs and predictions.
- **load_data.py** inserts the Kaggle CSV into the database once. After that, the CSV is never used again.
- **train.py** reads the data with SQL, trains the model and writes the predictions back.
- **app.py (Flask)** shows the predictions from the database in the browser.

Python talks to PostgreSQL with psycopg2 over TCP (port 5432), and the browser talks to Flask over HTTP (port 5001).

## Database design

![ER diagram](https://raw.githubusercontent.com/Abdelqkader/cmp307-project-240408933/main/diagrams/er_diagram.png)

There are three tables:

- **customers**: one row per customer, `customer_id` is the primary key. Money is stored as `NUMERIC` because it is exact.
- **model_runs**: one row every time the model is trained, with accuracy, precision, recall, F1-score and the date. This keeps the history of the model.
- **predictions**: the model's output — churn probability, predicted label and a risk level (High ≥ 0.7, Medium ≥ 0.4, Low). It has two foreign keys, to `customers` and to `model_runs`.

The tables are in third normal form: customer data is stored once, run metrics are stored once per run, and `predictions` only holds values that depend on (customer, run). I added indexes on `predictions.customer_id` and `predictions.run_id`, because the web page filters by these columns and the table grows with every run.

## Reading the data from the database

The model does not read a CSV file. It runs a query:

```python
query = """SELECT customer_id, gender, senior_citizen, partner, dependents, tenure,
                  phone_service, multiple_lines, internet_service, online_security,
                  online_backup, device_protection, tech_support, streaming_tv,
                  streaming_movies, contract, paperless_billing, payment_method,
                  monthly_charges, total_charges, churn
           FROM customers;"""
df = pd.read_sql(query, conn)
```

Reading all 7043 rows took about 0.02 seconds.

## Preprocessing

- 11 new customers have an empty `total_charges` (stored as NULL). I filled them with 0, because a new customer has not paid anything yet.
- `NUMERIC` values come from PostgreSQL as Decimal, so they are converted to float.
- `churn` becomes 1 (Yes) or 0 (No).
- Text columns are one-hot encoded with `pd.get_dummies`.
- No scaling is needed, because Random Forest is based on decision trees.

## The model

I used a **Random Forest** with 200 trees and `max_depth=10`. Only about 26.5% of customers churn, so I used `class_weight="balanced"` to give the churn class more weight. The data is split 80/20 with `stratify`, and `random_state=42` makes the results repeatable.

**Results on the test set (1409 customers):**

- Accuracy: **0.761**
- Precision: **0.535**
- Recall: **0.762**
- F1-score: **0.628**

The model finds 76% of the customers who really leave. Precision is lower, so some customers are marked as risky but stay — for churn this is acceptable, because missing a leaving customer costs more than offering a discount to one who would stay. Without the class weights, accuracy went up to 82.3%, but recall dropped to 57.2%, because the model mostly predicted "No".

The most important features were **tenure**, **month-to-month contract** and **total charges**: new customers on monthly contracts with high bills leave more often.

## Writing the results back

After training, the model predicts the churn probability for all 7043 customers and inserts them into `predictions` with the run id (about 1.3 seconds). The metrics go into `model_runs`. This is the two-way flow: the results are not only printed on the screen, they are stored in the database where any application can use them.

The Flask page reads them with a JOIN:

```sql
SELECT c.customer_id, c.contract, c.tenure, c.monthly_charges, c.churn,
       p.churn_probability, p.predicted_churn, p.risk_level
FROM predictions p JOIN customers c ON c.customer_id = p.customer_id
WHERE p.run_id = %s
ORDER BY p.churn_probability DESC
LIMIT 100;
```

![Web page](https://raw.githubusercontent.com/Abdelqkader/cmp307-project-240408933/main/report/images/web_page.png)

## Relational table vs JSONB

I copied the same customers into a second table where each customer is a JSONB document, and compared them:

- **Size:** 1576 kB as a table vs 4552 kB as JSONB
- **Read all data:** 16.8 ms vs 29.2 ms
- **Read 4 fields:** 5.4 ms vs 6.4 ms

JSONB is almost 3 times bigger because every document repeats the field names, and its values come as text, so they must be cast before the model can use them. For fixed, tabular data like this, the relational table is faster and simpler. JSONB makes more sense when records have different or changing fields. The model's accuracy does not change — only the storage size and loading time.

## How to run it

```bash
git clone https://github.com/Abdelqkader/cmp307-project-240408933.git
cd cmp307-project-240408933
docker compose up -d
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python load_data.py
python train.py
python compare_json.py
python app.py   # http://localhost:5001
```

## Conclusion

The project shows a real two-way integration: data goes from PostgreSQL to the model with SQL, and the predictions go back into PostgreSQL. Every training run is saved, so model versions can be compared over time.

**Weaknesses:** precision is only 0.53, training is started manually, and the database password is written in the code.

**Next steps:** try Gradient Boosting or Logistic Regression, retrain automatically every night and predict only for new customers, use `COPY` instead of `INSERT` for faster writes, and partition the `predictions` table as it grows. A single PostgreSQL server is enough for millions of customers; for more, read replicas could serve the web page while training runs on a separate machine.

## References

[1] PostgreSQL Global Development Group, "PostgreSQL 16 Documentation," 2024. https://www.postgresql.org/docs/16/

[2] PostgreSQL Global Development Group, "JSON Types," PostgreSQL 16 Documentation. https://www.postgresql.org/docs/16/datatype-json.html

[3] BlastChar, "Telco Customer Churn," Kaggle, 2018. https://www.kaggle.com/datasets/blastchar/telco-customer-churn

[4] L. Breiman, "Random Forests," Machine Learning, vol. 45, no. 1, pp. 5–32, 2001.

[5] F. Pedregosa et al., "Scikit-learn: Machine Learning in Python," JMLR, vol. 12, pp. 2825–2830, 2011.

[6] Docker Inc., "Docker Compose overview." https://docs.docker.com/compose/
