# Customer Churn Prediction with PostgreSQL and Machine Learning

**Course:** CMP307 Database Management Systems  
**Project:** Database and Machine Learning Integration  
**Student:** Abdulkader Almslem  
**Student Number:** 240408933  
**Date:** December 2026

---

## Abstract

The goal of this project is to show that a database can be used not only for storing data but also together with a machine learning model. I used the Telco Customer Churn dataset (7043 customers) and stored it in a PostgreSQL 16 database running in a Docker container. A Python script reads the data directly from the database with an SQL query, cleans it, and trains a Random Forest classifier that predicts if a customer will leave the company (churn). The model results are written back into the database in a `predictions` table, and the metrics of every training run are saved in a `model_runs` table. A small Flask web page reads these tables and shows the customers ordered by their churn risk.

The model reached 76.1% accuracy, 0.53 precision, 0.76 recall and 0.63 F1-score on the test set. The most important features were tenure, month-to-month contract and total charges. I also compared storing the same data as a normal relational table and as JSONB documents in PostgreSQL. The relational table was about 3 times smaller and reading it was about 1.7 times faster, so for this kind of fixed, tabular data the relational structure is a better choice.

---

## 1. Introduction

### 1.1 Problem

Customer churn means a customer stops using a company's service. For telecom companies, finding a new customer is more expensive than keeping an old one, so it is useful to know early which customers are likely to leave. If the company knows this, it can offer them a discount or better support.

The question of this project is: **can we build a system where customer data is stored in a database, a machine learning model learns from it, and the model's predictions go back into the same database so other applications can use them?**

### 1.2 Why PostgreSQL

I chose PostgreSQL because:

- The dataset is tabular (every customer has the same 21 columns), so a relational database fits it naturally.
- PostgreSQL is open source, very stable and supports ACID transactions.
- It supports both relational tables and JSONB documents, so I could compare both structures in the same system.
- It is easy to run with Docker, and we used it in our lab sessions.

PostgreSQL is used in many real systems, for example by Instagram, Spotify and Reddit, and in banking and telecom systems where data consistency is important.

### 1.3 Theoretical background

**Relational model:** data is stored in tables with rows and columns. Each table has a primary key, and tables are connected with foreign keys. SQL is used to query the data.

**Classification:** a supervised machine learning task where the model learns from labeled examples and predicts a class. Here the classes are "churn = Yes" and "churn = No".

**Random Forest:** an ensemble method that trains many decision trees on random parts of the data and combines their votes. It works well with mixed numeric and categorical data, it does not need feature scaling, and it gives feature importance values, so we can see which columns affect the result most [4].

**Metrics:** accuracy is the percentage of correct predictions. Precision shows how many of the customers predicted as "churn" really churned. Recall shows how many of the real churners the model found. F1-score is the harmonic mean of precision and recall [5].

---

## 2. System Architecture

![Architecture](images/architecture.png)

The system runs on a **single machine**. It has these components:

| Component | Technology | Role |
|---|---|---|
| Database | PostgreSQL 16 in Docker | stores customers, model runs and predictions |
| Data loader | Python, pandas, psycopg2 | inserts the Kaggle CSV into the database once |
| ML module | Python, scikit-learn | reads data with SQL, trains the model, writes predictions |
| Web application | Flask | shows the predictions from the database |
| Client | Web browser | the user opens the page |

**Data flow:**

1. `load_data.py` reads the CSV file one time and inserts 7043 rows into the `customers` table. After this step the CSV is not used anymore.
2. `train.py` runs a `SELECT` query on `customers` and gets the data as a pandas DataFrame.
3. The data is cleaned and the Random Forest model is trained and tested.
4. The metrics are inserted into `model_runs`, and the churn probability of every customer is inserted into `predictions` (two-way data flow).
5. `app.py` runs a `SELECT ... JOIN` between `predictions` and `customers` and shows the result in the browser.

**Protocols:** Python connects to PostgreSQL with the psycopg2 driver over TCP (port 5432, PostgreSQL wire protocol). The browser talks to Flask with HTTP on port 5001.

---

## 3. Database Design

![ER Diagram](images/er_diagram.png)

The database has three tables.

**customers** – one row per customer. `customer_id` is the primary key. Categorical values like contract type or payment method are stored as `VARCHAR`, numeric values as `INTEGER` or `NUMERIC`. `NUMERIC` is used for money because it is exact (no floating point rounding).

**model_runs** – every time `train.py` runs, one row is added with the model name, accuracy, precision, recall, F1-score, train/test sizes and date. This way we keep the history of the model and can compare runs.

**predictions** – the output of the model. Each row has the customer, the run it belongs to, the churn probability, the predicted label and a risk level (High ≥ 0.7, Medium ≥ 0.4, Low < 0.4). It has two foreign keys: `customer_id → customers` and `run_id → model_runs`.

**Relationships:** one customer can have many predictions (one per run), and one model run has many predictions. So `predictions` connects the two tables (1:N and N:1).

**Normalization:** the tables are in third normal form (3NF). Customer information is stored only once in `customers`; model metrics are stored only once per run in `model_runs`, not repeated in every prediction row. `predictions` only stores the values that depend on (customer, run). I did not split the service columns (internet, streaming, etc.) into separate tables because each customer has exactly one value for each, so splitting would only add joins without removing redundancy.

**Indexes:** primary keys are indexed automatically. I added `idx_predictions_customer` and `idx_predictions_run` because the web page filters predictions by `run_id` and the customer page searches by `customer_id`. Without these indexes PostgreSQL would scan the whole predictions table, which grows with every run.

---

## 4. Machine Learning Process

### 4.1 Getting the data from the database

The data is not read from a CSV file. It is pulled from PostgreSQL with this query:

```sql
SELECT customer_id, gender, senior_citizen, partner, dependents, tenure,
       phone_service, multiple_lines, internet_service, online_security,
       online_backup, device_protection, tech_support, streaming_tv,
       streaming_movies, contract, paperless_billing, payment_method,
       monthly_charges, total_charges, churn
FROM customers;
```

```python
df = pd.read_sql(query, conn)
```

Reading the 7043 rows took about 0.02–0.04 seconds.

### 4.2 Preprocessing

- **Missing values:** 11 customers have an empty `total_charges` because they are new (tenure = 0). They are stored as `NULL` in the database and filled with 0, because a new customer has not paid anything yet.
- **Type conversion:** `NUMERIC` columns come from PostgreSQL as Decimal, so they are converted to float.
- **Target:** `churn` is converted to 1 (Yes) and 0 (No).
- **Encoding:** text columns are converted with one-hot encoding (`pd.get_dummies`), for example `contract` becomes `contract_Month-to-month`, `contract_One year`, `contract_Two year`.
- **Normalization:** not needed, because Random Forest is based on decision trees and is not affected by the scale of the features.
- `customer_id` is removed from the features because it is only an identifier.

### 4.3 Algorithm and training

- Algorithm: **Random Forest** with 200 trees and `max_depth=10`.
- The dataset is unbalanced (about 26.5% churn), so I used `class_weight="balanced"` to give more weight to churn customers.
- The data is split 80% train (5634 rows) and 20% test (1409 rows) with `stratify` so both parts have the same churn ratio. `random_state=42` makes the results repeatable.

### 4.4 Results

```
accuracy : 0.7608
precision: 0.5347
recall   : 0.762
f1 score : 0.6284
confusion matrix [[TN FP] [FN TP]]:
[[787 248]
 [ 89 285]]
```

| Metric | Value |
|---|---|
| Accuracy | 0.7608 |
| Precision | 0.5347 |
| Recall | 0.7620 |
| F1-score | 0.6284 |

The model finds 76% of the customers who really leave (recall). Precision is lower, which means some customers are marked as risky but stay. For a churn problem this is acceptable, because missing a leaving customer is worse than offering a discount to a customer who would stay. I also tried the model without `class_weight="balanced"`: accuracy went up to 82.3% but recall dropped to 57.2%, because the model mostly predicted "No". So I kept the balanced version.

**Most important features:**

| Feature | Importance |
|---|---|
| tenure | 0.120 |
| contract_Month-to-month | 0.111 |
| total_charges | 0.108 |
| monthly_charges | 0.078 |
| contract_Two year | 0.061 |

This makes sense: new customers with month-to-month contracts and high monthly bills leave more often, while customers with two-year contracts usually stay.

### 4.5 Writing the results back and showing them

After training, the model predicts the churn probability for all 7043 customers and inserts them into `predictions` together with the run id. Saving 7043 rows took about 1.3 seconds. The metrics are saved in `model_runs`.

The Flask page reads the latest run with this query:

```sql
SELECT c.customer_id, c.contract, c.tenure, c.monthly_charges, c.churn,
       p.churn_probability, p.predicted_churn, p.risk_level
FROM predictions p JOIN customers c ON c.customer_id = p.customer_id
WHERE p.run_id = %s
ORDER BY p.churn_probability DESC
LIMIT 100;
```

![Web page](images/web_page.png)

The user can filter by risk level and click a customer to see all their information and the predictions from each run.

![Customer page](images/customer_page.png)

### 4.6 Effect of the data structure (Relational vs JSONB)

To see how the data structure affects processing, I copied the same customers into a second table where every customer is one JSONB document (`compare_json.py`), and measured the size and the average read time over 10 runs:

| | Relational table | JSONB documents |
|---|---|---|
| Table size | 1576 kB | 4552 kB |
| Read all data | 16.8 ms | 29.2 ms |
| Read 4 fields | 5.4 ms | 6.4 ms |

The JSONB table is almost 3 times bigger because every document repeats the field names. Reading it is also slower, and the values come as text, so they must be cast (`(doc->>'tenure')::int`) before the model can use them. For this dataset, where every record has the same fields, the relational table is faster and simpler. JSONB would be more useful if customers had different or changing attributes. The model accuracy itself does not change, because after loading into pandas the data is the same; only the storage size and loading time change.

---

## 5. Implementation and Setup

**Software versions:**

| Software | Version |
|---|---|
| Docker | 29.10 (Colima on macOS) |
| PostgreSQL | 16.16 (official `postgres:16` image) |
| Python | 3.12 |
| pandas | 3.1.2 |
| scikit-learn | 1.10.0 |
| psycopg2-binary | 2.9.13 |
| Flask | 3.1.3 |

**docker-compose.yml:**

```yaml
services:
  db:
    image: postgres:16
    container_name: churn_db
    environment:
      POSTGRES_USER: student
      POSTGRES_PASSWORD: student123
      POSTGRES_DB: churn
      TZ: Europe/Istanbul
      PGTZ: Europe/Istanbul
    ports:
      - "5432:5432"
    volumes:
      - ./db/init.sql:/docker-entrypoint-initdb.d/init.sql
      - pgdata:/var/lib/postgresql/data
volumes:
  pgdata:
```

The `init.sql` file is mounted into `/docker-entrypoint-initdb.d/`, so PostgreSQL creates the tables automatically the first time the container starts. The `pgdata` volume keeps the data when the container is stopped.

**Steps to run:**

```bash
git clone https://github.com/Abdelqkader/cmp307-project-240408933.git
cd cmp307-project-240408933

docker compose up -d                 # start PostgreSQL
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

python load_data.py                  # load dataset into the database (once)
python train.py                      # train model + save predictions
python compare_json.py               # relational vs JSONB test
python app.py                        # open http://localhost:5001
```

To check the tables directly:

```bash
docker exec -it churn_db psql -U student -d churn
SELECT risk_level, COUNT(*) FROM predictions WHERE run_id = 1 GROUP BY risk_level;
```

---

## 6. Conclusion and Evaluation

In this project I built a small system where PostgreSQL and a machine learning model work together. The data goes from the database to the model with SQL, and the model results go back to the database, so the predictions can be used by any other application (for example a CRM or a report), not only shown on the screen.

**Strengths:**
- Real two-way integration between the database and the model.
- Every training run is saved, so we can compare model versions over time.
- Easy to run anywhere with Docker and a few commands.
- Good recall (76%), which is important for finding customers who will leave.

**Weaknesses:**
- Precision is only 0.53, so many customers are marked as risky even though they stay.
- The model is retrained manually; there is no automatic schedule.
- Database credentials are written in the code; in a real system they should be in environment variables.
- All predictions are written again on every run, so the `predictions` table grows quickly.

**Improvements:**
- Try other algorithms (Gradient Boosting, Logistic Regression) and tune the hyperparameters.
- Run training automatically every night (cron job) and only predict for new or changed customers.
- Add a form in the web page to predict for a new customer.
- Use `COPY` instead of `INSERT` for faster bulk writes.

**Scalability and real-world use:** for a few thousand or a few million customers, a single PostgreSQL server is enough, with indexes and partitioning of the `predictions` table by `run_id` or date. For larger data, read replicas could be used for the web page so it does not slow down the main database, and training could run on a separate machine. The same idea (store data → read with SQL → predict → write back) is used in real telecom and banking systems for customer retention.

---

## References

[1] PostgreSQL Global Development Group, "PostgreSQL 16 Documentation," 2024. [Online]. Available: https://www.postgresql.org/docs/16/

[2] PostgreSQL Global Development Group, "JSON Types," PostgreSQL 16 Documentation. [Online]. Available: https://www.postgresql.org/docs/16/datatype-json.html

[3] BlastChar, "Telco Customer Churn," Kaggle, 2018. [Online]. Available: https://www.kaggle.com/datasets/blastchar/telco-customer-churn

[4] L. Breiman, "Random Forests," *Machine Learning*, vol. 45, no. 1, pp. 5–32, 2001.

[5] F. Pedregosa et al., "Scikit-learn: Machine Learning in Python," *Journal of Machine Learning Research*, vol. 12, pp. 2825–2830, 2011.

[6] Docker Inc., "Docker Compose overview," Docker Documentation. [Online]. Available: https://docs.docker.com/compose/

[7] Psycopg Team, "Psycopg 2 documentation." [Online]. Available: https://www.psycopg.org/docs/
