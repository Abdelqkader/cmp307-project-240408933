# small web page that shows the predictions stored in PostgreSQL
from flask import Flask, render_template, request
import psycopg2

app = Flask(__name__)


def get_conn():
    return psycopg2.connect(host="localhost", port=5432, dbname="churn",
                            user="student", password="student123")


@app.route("/")
def index():
    risk = request.args.get("risk", "All")
    conn = get_conn()
    cur = conn.cursor()

    # latest model run
    cur.execute("SELECT * FROM model_runs ORDER BY run_id DESC LIMIT 1")
    run = cur.fetchone()

    # count per risk level for the latest run
    cur.execute("""SELECT risk_level, COUNT(*) FROM predictions
                   WHERE run_id = %s GROUP BY risk_level""", (run[0],))
    counts = dict(cur.fetchall())

    # join customers with their prediction
    sql = """SELECT c.customer_id, c.contract, c.tenure, c.monthly_charges, c.churn,
                    p.churn_probability, p.predicted_churn, p.risk_level
             FROM predictions p JOIN customers c ON c.customer_id = p.customer_id
             WHERE p.run_id = %s"""
    params = [run[0]]
    if risk != "All":
        sql += " AND p.risk_level = %s"
        params.append(risk)
    sql += " ORDER BY p.churn_probability DESC LIMIT 100"
    cur.execute(sql, params)
    customers = cur.fetchall()

    cur.close()
    conn.close()
    return render_template("index.html", run=run, counts=counts,
                           customers=customers, risk=risk)


@app.route("/customer/<cid>")
def customer(cid):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM customers WHERE customer_id = %s", (cid,))
    row = cur.fetchone()
    cols = [d[0] for d in cur.description]
    cur.execute("""SELECT run_id, churn_probability, predicted_churn, risk_level, created_at
                   FROM predictions WHERE customer_id = %s ORDER BY run_id DESC""", (cid,))
    preds = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("customer.html", info=zip(cols, row), cid=cid, preds=preds)


if __name__ == "__main__":
    app.run(debug=True, port=5001)
