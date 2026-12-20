import os
import mysql.connector
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv()

db = mysql.connector.connect(
    host=os.getenv("MYSQL_HOST"),
    user=os.getenv("MYSQL_USER"),
    password=os.getenv("MYSQL_PASSWORD"),
    database=os.getenv("MYSQL_DATABASE")
)

cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS employees (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    department VARCHAR(100) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

# Preserve the existing employee account from .env
existing_email = os.getenv("EMPLOYEE_EMAIL")
existing_password = os.getenv("EMPLOYEE_PASSWORD")

if existing_email and existing_password:
    cursor.execute("""
        INSERT IGNORE INTO employees
        (name, email, password_hash, department)
        VALUES (%s, %s, %s, %s)
    """, (
        "Employee 1",
        existing_email,
        generate_password_hash(existing_password),
        "General"
    ))

# Add four more initial employees
demo_employees = [
    ("Employee 2", "employee2@company.com", "Emp2@2026", "IT"),
    ("Employee 3", "employee3@company.com", "Emp3@2026", "HR"),
    ("Employee 4", "employee4@company.com", "Emp4@2026", "Finance"),
    ("Employee 5", "employee5@company.com", "Emp5@2026", "Operations")
]

for name, email, password, department in demo_employees:
    cursor.execute("""
        INSERT IGNORE INTO employees
        (name, email, password_hash, department)
        VALUES (%s, %s, %s, %s)
    """, (
        name,
        email,
        generate_password_hash(password),
        department
    ))

db.commit()

cursor.execute("SELECT COUNT(*) FROM employees")
print("Total employees:", cursor.fetchone()[0])

cursor.close()
db.close()

print("Employee database setup completed!")