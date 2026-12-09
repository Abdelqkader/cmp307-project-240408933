# Customer Churn Prediction with PostgreSQL and Machine Learning

CMP307 Database Management Systems – Term Project
Abdulkader Almslem – 240408933

The project predicts which telecom customers are likely to leave (churn).
Data is stored in PostgreSQL, the model reads it with SQL, and the predictions
are written back into the database and shown on a small web page.

## Requirements
- Docker (Docker Desktop or Colima)
- Python 3.10+

## How to run

```bash
# 1. start PostgreSQL (tables are created by db/init.sql)
docker compose up -d

# 2. create virtual environment and install libraries
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. load the Kaggle dataset into the customers table (only once)
python load_data.py

# 4. train the model and save predictions into the database
python train.py

# 5. (optional) compare normal table vs JSONB
python compare_json.py

# 6. open the web page -> http://localhost:5001
python app.py
```

Connect to the database from the terminal:
```bash
docker exec -it churn_db psql -U student -d churn
```

## Files
| File | What it does |
|---|---|
| docker-compose.yml | runs PostgreSQL 16 in a container |
| db/init.sql | creates the tables `customers`, `model_runs`, `predictions` |
| load_data.py | reads the CSV once and inserts it into `customers` |
| train.py | SELECT from DB → preprocessing → Random Forest → metrics → INSERT predictions |
| compare_json.py | same data as JSONB, compares size and read time |
| app.py + templates/ | Flask page that shows the predictions from the DB |

## Dataset
Telco Customer Churn (IBM sample data, Kaggle): 7043 customers, 21 columns.
https://www.kaggle.com/datasets/blastchar/telco-customer-churn
