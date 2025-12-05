from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from datetime import datetime

app = Flask(__name__)

def get_db():
    conn = sqlite3.connect("tractorS.db")
    conn.row_factory = sqlite3.Row
    return conn

conn = get_db()
cur = conn.cursor()
cur.execute(
    "CREATE TABLE IF NOT EXISTS tractor_records("
    "id INTEGER PRIMARY KEY AUTOINCREMENT,"
    "farmer_name TEXT,"
    "work_date TEXT,"
    "start_time TEXT,"
    "end_time TEXT,"
    "total_hours REAL)"
)
conn.commit()
conn.close()

def calc_hours(start, end):
    fmt = "%H:%M"
    s = datetime.strptime(start, fmt)
    e = datetime.strptime(end, fmt)
    diff = e - s
    return round(diff.total_seconds() / 3600, 2)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/add', methods=['GET', 'POST'])
def add_record():
    if request.method == 'POST':
        farmer = request.form['farmer']
        date = request.form['date']
        start = request.form['start']
        end = request.form['end']

        hours = calc_hours(start, end)

        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO tractor_records(farmer_name, work_date, start_time, end_time, total_hours) "
            "VALUES (?, ?, ?, ?, ?)",
            (farmer, date, start, end, hours)
        )
        conn.commit()
        conn.close()
        return redirect('/')
    return render_template('add_record.html')

@app.route('/total')
def total_hours():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT SUM(total_hours) AS total FROM tractor_records")
    total = cur.fetchone()['total']
    conn.close()
    total = 0 if total is None else total
    return render_template('total_hours.html', total=total)

@app.route('/report', methods=['GET', 'POST'])
def person_report():
    if request.method == 'POST':
        farmer = request.form['farmer']
        RATE = 1200

        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM tractor_records WHERE farmer_name=? ORDER BY work_date, start_time",
            (farmer,)
        )
        rows = cur.fetchall()

        cur.execute(
            "SELECT work_date, SUM(total_hours) AS daily_total "
            "FROM tractor_records WHERE farmer_name=? GROUP BY work_date ORDER BY work_date",
            (farmer,)
        )
        daily_rows = cur.fetchall()

        conn.close()

        if not rows:
            return render_template('person_report.html', error='No records found', rows=[])

        total_hours = sum(r['total_hours'] for r in rows)
        total_money = total_hours * RATE

        return render_template(
            'person_report.html',
            rows=rows,
            farmer=farmer,
            rate=RATE,
            total_hours=total_hours,
            total_money=total_money,
            daily_rows=daily_rows
        )
    return render_template('person_report.html', rows=[])

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_record(id):
    conn = get_db()
    cur = conn.cursor()

    if request.method == 'POST':
        farmer = request.form['farmer']
        date = request.form['date']
        start = request.form['start']
        end = request.form['end']
        hours = calc_hours(start, end)

        cur.execute(
            "UPDATE tractor_records SET farmer_name=?, work_date=?, start_time=?, end_time=?, total_hours=? WHERE id=?",
            (farmer, date, start, end, hours, id)
        )
        conn.commit()
        conn.close()
        return redirect('/')

    cur.execute("SELECT * FROM tractor_records WHERE id=?", (id,))
    record = cur.fetchone()
    conn.close()

    return render_template("edit_record.html", record=record)

@app.route('/delete/<int:id>')
def delete_record(id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM tractor_records WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True)
