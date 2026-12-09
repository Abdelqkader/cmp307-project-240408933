-- customers table (one row = one customer from the dataset)
CREATE TABLE customers (
    customer_id       VARCHAR(20) PRIMARY KEY,
    gender            VARCHAR(10),
    senior_citizen    INTEGER,
    partner           VARCHAR(5),
    dependents        VARCHAR(5),
    tenure            INTEGER,
    phone_service     VARCHAR(5),
    multiple_lines    VARCHAR(20),
    internet_service  VARCHAR(20),
    online_security   VARCHAR(20),
    online_backup     VARCHAR(20),
    device_protection VARCHAR(20),
    tech_support      VARCHAR(20),
    streaming_tv      VARCHAR(20),
    streaming_movies  VARCHAR(20),
    contract          VARCHAR(20),
    paperless_billing VARCHAR(5),
    payment_method    VARCHAR(30),
    monthly_charges   NUMERIC(8,2),
    total_charges     NUMERIC(10,2),
    churn             VARCHAR(5)
);

-- every time we train the model we save its results here
CREATE TABLE model_runs (
    run_id      SERIAL PRIMARY KEY,
    model_name  VARCHAR(50),
    accuracy    NUMERIC(5,4),
    precision_  NUMERIC(5,4),
    recall      NUMERIC(5,4),
    f1_score    NUMERIC(5,4),
    train_rows  INTEGER,
    test_rows   INTEGER,
    created_at  TIMESTAMP DEFAULT NOW()
);

-- model output for each customer is written back here
CREATE TABLE predictions (
    id                SERIAL PRIMARY KEY,
    customer_id       VARCHAR(20) REFERENCES customers(customer_id),
    run_id            INTEGER REFERENCES model_runs(run_id),
    churn_probability NUMERIC(5,4),
    predicted_churn   VARCHAR(5),
    risk_level        VARCHAR(10),
    created_at        TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_predictions_customer ON predictions(customer_id);
CREATE INDEX idx_predictions_run ON predictions(run_id);
