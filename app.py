
from flask import Flask, render_template, request, redirect, url_for, session
from functools import wraps
import mysql.connector
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Flask Secret Key
app.secret_key = os.getenv("SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("SECRET_KEY is missing from .env file")


# MySQL Database Connection
def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE")
    )


# Login Protection
def login_required(role=None):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if 'user_role' not in session:
                return redirect(url_for('home'))

            if role and session.get('user_role') != role:
                return "Access Denied! You are not authorized.", 403

            return func(*args, **kwargs)
        return wrapper
    return decorator


# Login Page
@app.route('/', methods=['GET', 'POST'])
def home():

    if request.method == 'POST':

        email = request.form.get('email')
        password = request.form.get('password')

        if (email == os.getenv("ADMIN_EMAIL")
                and password == os.getenv("ADMIN_PASSWORD")):
            session['user_role'] = 'admin'
            session['email'] = email
            return redirect(url_for('admin_dashboard'))

        elif (email == os.getenv("EMPLOYEE_EMAIL")
                and password == os.getenv("EMPLOYEE_PASSWORD")):
            session['user_role'] = 'employee'
            session['email'] = email
            return redirect(url_for('employee_dashboard'))

        elif (email == os.getenv("HR_EMAIL")
                and password == os.getenv("HR_PASSWORD")):
            session['user_role'] = 'hr'
            session['email'] = email
            return redirect(url_for('hr_dashboard'))

        return render_template(
            'login.html',
            message="Invalid Email or Password!"
        )

    return render_template('login.html')


# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))


# Admin Dashboard
@app.route('/admin')
@login_required('admin')
def admin_dashboard():

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM leave_requests")
    total_requests = cursor.fetchone()['total']

    cursor.execute(
        "SELECT COUNT(*) AS total FROM leave_requests WHERE status='Approved'"
    )
    approved = cursor.fetchone()['total']

    cursor.execute(
        "SELECT COUNT(*) AS total FROM leave_requests WHERE status='Rejected'"
    )
    rejected = cursor.fetchone()['total']

    cursor.close()
    db.close()

    return render_template(
        'admin_dashboard.html',
        total_employees=1,
        total_requests=total_requests,
        approved=approved,
        rejected=rejected
    )


# HR Dashboard
@app.route('/hr')
@login_required('hr')
def hr_dashboard():

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM leave_requests")
    total_requests = cursor.fetchone()['total']

    cursor.execute(
        "SELECT COUNT(*) AS total FROM leave_requests WHERE status='Approved'"
    )
    approved = cursor.fetchone()['total']

    cursor.execute(
        "SELECT COUNT(*) AS total FROM leave_requests WHERE status='Pending'"
    )
    pending = cursor.fetchone()['total']

    cursor.execute("SELECT * FROM leave_requests ORDER BY id DESC")
    requests = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'hr_dashboard.html',
        total_employees=1,
        total_requests=total_requests,
        approved=approved,
        pending=pending,
        requests=requests
    )


# Manage Leave Requests - Admin Only
@app.route('/manage_leaves')
@login_required('admin')
def manage_leaves():

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM leave_requests ORDER BY id DESC")
    requests = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'manage_leaves.html',
        requests=requests
    )


# Approve or Reject Leave - Admin Only
@app.route('/update_leave/<int:leave_id>', methods=['POST'])
@login_required('admin')
def update_leave(leave_id):

    status = request.form.get('status')

    if status in ['Approved', 'Rejected']:

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute(
            "UPDATE leave_requests SET status=%s WHERE id=%s",
            (status, leave_id)
        )

        db.commit()
        cursor.close()
        db.close()

    return redirect(url_for('manage_leaves'))


# Employee Dashboard
@app.route('/employee')
@login_required('employee')
def employee_dashboard():

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM leave_requests "
        "WHERE employee_email=%s ORDER BY id DESC",
        (session['email'],)
    )

    requests = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'employee_dashboard.html',
        requests=requests
    )


# Apply for Leave - Employee Only
@app.route('/apply_leave', methods=['GET', 'POST'])
@login_required('employee')
def apply_leave():

    if request.method == 'POST':

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute(
            """INSERT INTO leave_requests
            (employee_email, leave_type, start_date, end_date, reason, status)
            VALUES (%s, %s, %s, %s, %s, %s)""",
            (
                session['email'],
                request.form.get('leave_type'),
                request.form.get('start_date'),
                request.form.get('end_date'),
                request.form.get('reason'),
                "Pending"
            )
        )

        db.commit()
        cursor.close()
        db.close()

        return redirect(url_for('employee_dashboard'))

    return render_template('apply_leave.html')


# Run Flask application for Docker
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
