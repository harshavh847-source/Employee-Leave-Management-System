
from flask import Flask, render_template, request, redirect, url_for, session
from functools import wraps
import mysql.connector
import os
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("SECRET_KEY is missing from .env file")


# Database connection
def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE")
    )


# Login protection
def login_required(role=None):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if 'user_role' not in session:
                return redirect(url_for('home'))

            if role and session.get('user_role') != role:
                return "Access Denied!", 403

            return func(*args, **kwargs)
        return wrapper
    return decorator


# Login page
@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        # Admin login
        if (email == os.getenv("ADMIN_EMAIL")
                and password == os.getenv("ADMIN_PASSWORD")):
            session.clear()
            session['user_role'] = 'admin'
            session['email'] = email
            return redirect(url_for('admin_dashboard'))

        # HR login
        if (email == os.getenv("HR_EMAIL")
                and password == os.getenv("HR_PASSWORD")):
            session.clear()
            session['user_role'] = 'hr'
            session['email'] = email
            return redirect(url_for('hr_dashboard'))

        # Employee login from database
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM employees WHERE email=%s AND is_active=TRUE",
            (email,)
        )
        employee = cursor.fetchone()

        cursor.close()
        db.close()

        if employee and check_password_hash(
                employee['password_hash'], password):
            session.clear()
            session['user_role'] = 'employee'
            session['email'] = employee['email']
            session['employee_name'] = employee['name']
            return redirect(url_for('employee_dashboard'))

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


# Admin dashboard
@app.route('/admin')
@login_required('admin')
def admin_dashboard():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM employees WHERE is_active=TRUE")
    total_employees = cursor.fetchone()['total']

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
        total_employees=total_employees,
        total_requests=total_requests,
        approved=approved,
        rejected=rejected
    )


# Manage employees
@app.route('/manage_employees')
@login_required('admin')
def manage_employees():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT id, name, email, department, is_active "
        "FROM employees ORDER BY id"
    )
    employees = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'manage_employees.html',
        employees=employees
    )


# Add employee
@app.route('/add_employee', methods=['POST'])
@login_required('admin')
def add_employee():
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()
    department = request.form.get('department', '').strip()
    password = request.form.get('password', '')

    if not name or not email or not department or not password:
        return "Please fill all employee details.", 400

    if len(password) < 8:
        return "Password must contain at least 8 characters.", 400

    db = get_db_connection()
    cursor = db.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO employees
            (name, email, password_hash, department)
            VALUES (%s, %s, %s, %s)
            """,
            (
                name,
                email,
                generate_password_hash(password),
                department
            )
        )
        db.commit()
    except mysql.connector.IntegrityError:
        db.rollback()
        cursor.close()
        db.close()
        return "This employee email already exists.", 400

    cursor.close()
    db.close()

    return redirect(url_for('manage_employees'))


# Activate or deactivate employee
@app.route('/toggle_employee/<int:employee_id>', methods=['POST'])
@login_required('admin')
def toggle_employee(employee_id):
    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute(
        """
        UPDATE employees
        SET is_active = NOT is_active
        WHERE id = %s
        """,
        (employee_id,)
    )

    db.commit()
    cursor.close()
    db.close()

    return redirect(url_for('manage_employees'))


# HR dashboard
@app.route('/hr')
@login_required('hr')
def hr_dashboard():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM employees WHERE is_active=TRUE")
    total_employees = cursor.fetchone()['total']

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
        total_employees=total_employees,
        total_requests=total_requests,
        approved=approved,
        pending=pending,
        requests=requests
    )


# Manage leave requests - Admin only
@app.route('/manage_leaves')
@login_required('admin')
def manage_leaves():
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM leave_requests ORDER BY id DESC")
    requests = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template('manage_leaves.html', requests=requests)


# Approve or reject leave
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


# Employee dashboard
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


# Apply for leave
@app.route('/apply_leave', methods=['GET', 'POST'])
@login_required('employee')
def apply_leave():
    if request.method == 'POST':
        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute(
            """
            INSERT INTO leave_requests
            (employee_email, leave_type, start_date, end_date, reason, status)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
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


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
