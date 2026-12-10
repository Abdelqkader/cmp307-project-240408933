# سكريبت فيديو الديمو (4–5 دقايق)

**التسجيل:** اكبس `Cmd + Shift + 5` ← "Record Entire Screen" ← Options: Microphone = MacBook Microphone ← Record.
للإيقاف: زر الإيقاف بشريط القوائم فوق. الفيديو بينحفظ على الـ Desktop.

**قبل ما تبلّش:** افتح Terminal على فولدر المشروع، وكبّر الخط (`Cmd +`) مشان يبين منيح.
```bash
cd ~/University/Database\ Management\ Systems/Project/churn-project
colima start          # إذا Docker مو شغّال
docker compose down -v   # نبلّش من الصفر مشان يبين كل شي
```

الكلام بالإنكليزي تحت كل خطوة، قوله بطريقتك، مو لازم حرفي.

---

## 1. المقدمة (20 ثانية) — افتح صفحة GitHub
> Hi, I'm Abdulkader Almslem, 240408933. This is my CMP307 project: customer churn prediction.
> The data is stored in PostgreSQL, a Random Forest model reads it directly with SQL,
> and the predictions are saved back into the database and shown on a web page.

## 2. تشغيل الداتابيس (40 ثانية)
```bash
docker compose up -d
docker ps
```
> PostgreSQL 16 runs in Docker. When the container starts, init.sql creates three tables:
> customers, model_runs and predictions.

افتح `db/init.sql` دقيقة وفرجي الجداول الثلاث والـ foreign keys.

## 3. تحميل البيانات (30 ثانية)
```bash
source venv/bin/activate
python load_data.py
docker exec -it churn_db psql -U student -d churn -c "SELECT COUNT(*) FROM customers;"
```
> The Kaggle Telco dataset is loaded once into the customers table: 7043 rows.
> After this, the CSV is not used anymore. Everything comes from the database.

## 4. التدريب (60 ثانية) — أهم جزء
```bash
python train.py
```
> train.py reads the data with a SELECT query, does the preprocessing
> (empty total_charges filled with 0, one-hot encoding for text columns),
> splits 80/20 and trains a Random Forest with 200 trees.
> Accuracy is 76%, recall 76%, F1 0.63.
> Then it writes the run into model_runs and a prediction for every customer into predictions.

## 5. النتايج رجعت للداتابيس (40 ثانية)
```bash
docker exec -it churn_db psql -U student -d churn
```
```sql
SELECT * FROM model_runs;
SELECT risk_level, COUNT(*) FROM predictions GROUP BY risk_level;
\q
```
> This is the two-way flow: the model's output is stored in the database, not only printed.

## 6. صفحة الويب (50 ثانية)
```bash
python app.py
```
افتح المتصفح على `http://localhost:5001`، فرجي الجدول، جرّب فلتر **High**، واكبس على زبون.
> The Flask page reads the predictions with a JOIN between customers and predictions,
> so the results are displayed again on the system.

## 7. JSON ولا جداول (30 ثانية)
ارجع للـ Terminal، اكبس `Ctrl + C` لتوقف الصفحة، وبعدين:
```bash
python compare_json.py
```
> The same data stored as JSONB is almost 3 times bigger and slower to read,
> so the relational table is the better choice for this model.

## 8. الختام (10 ثواني)
> Thank you. The code, report and diagrams are on GitHub.

---
**بعد التسجيل:** ارفع الفيديو على YouTube كـ **Unlisted** (أو Google Drive)، وجيب الرابط لنحطه بالإيميل.
