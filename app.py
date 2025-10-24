# app.py
# Library Management System (Python + SQLite)
# Features: Books, Members, Issue/Return, Fine

import sqlite3
from datetime import datetime, timedelta
import os

DB = "library.db"
FINE_PER_DAY = 5  # rupees per late day

def connect():
    return sqlite3.connect(DB)

# --- DB create ---
def init_db():
    if os.path.exists(DB):  # skip if already exists
        return
    conn = connect()
    cur = conn.cursor()
    # Books table
    cur.execute("""
    CREATE TABLE books(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT,
        isbn TEXT UNIQUE,
        copies INTEGER DEFAULT 1
    );
    """)
    # Members table
    cur.execute("""
    CREATE TABLE members(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE,
        phone TEXT
    );
    """)
    # Issues table
    cur.execute("""
    CREATE TABLE issues(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER,
        member_id INTEGER,
        issue_date TEXT,
        due_date TEXT,
        return_date TEXT,
        fine_paid INTEGER DEFAULT 0,
        FOREIGN KEY(book_id) REFERENCES books(id),
        FOREIGN KEY(member_id) REFERENCES members(id)
    );
    """)
    conn.commit()
    conn.close()

# --- Book functions ---
def add_book(title, author="", isbn="", copies=1):
    conn = connect()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO books(title,author,isbn,copies) VALUES(?,?,?,?)",
                    (title, author, isbn, copies))
        conn.commit()
        print("✅ Book added.")
    except sqlite3.IntegrityError:
        print("⚠️ ISBN already exists.")
    finally:
        conn.close()

def list_books():
    conn = connect()
    cur = conn.cursor()
    cur.execute("SELECT id,title,author,isbn,copies FROM books")
    rows = cur.fetchall()
    conn.close()
    if not rows:
        print("No books.")
    else:
        for r in rows:
            print(r)

# --- Member functions ---
def add_member(name, email="", phone=""):
    conn = connect()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO members(name,email,phone) VALUES(?,?,?)",
                    (name, email, phone))
        conn.commit()
        print("✅ Member added.")
    except sqlite3.IntegrityError:
        print("⚠️ Email already exists.")
    finally:
        conn.close()

def list_members():
    conn = connect()
    cur = conn.cursor()
    cur.execute("SELECT id,name,email,phone FROM members")
    rows = cur.fetchall()
    conn.close()
    if not rows:
        print("No members.")
    else:
        for r in rows:
            print(r)

# --- Issue / Return ---
def issue_book(book_id, member_id, days=14):
    conn = connect()
    cur = conn.cursor()
    cur.execute("SELECT copies FROM books WHERE id=?", (book_id,))
    b = cur.fetchone()
    if not b:
        print("Book not found.")
        conn.close()
        return
    if b[0] <= 0:
        print("No copies available.")
        conn.close()
        return
    issue_date = datetime.now()
    due_date = issue_date + timedelta(days=days)
    cur.execute("INSERT INTO issues(book_id,member_id,issue_date,due_date) VALUES(?,?,?,?)",
                (book_id, member_id, issue_date.isoformat(), due_date.isoformat()))
    cur.execute("UPDATE books SET copies = copies - 1 WHERE id=?", (book_id,))
    conn.commit()
    conn.close()
    print("✅ Book issued. Due:", due_date.date())

def return_book(issue_id):
    conn = connect()
    cur = conn.cursor()
    cur.execute("SELECT book_id,due_date,return_date FROM issues WHERE id=?", (issue_id,))
    row = cur.fetchone()
    if not row:
        print("Issue record not found.")
        conn.close()
        return
    book_id, due_iso, ret_iso = row
    if ret_iso:
        print("Already returned.")
        conn.close()
        return
    return_date = datetime.now()
    due_date = datetime.fromisoformat(due_iso)
    days_late = (return_date.date() - due_date.date()).days
    fine = FINE_PER_DAY * days_late if days_late > 0 else 0
    cur.execute("UPDATE issues SET return_date=?, fine_paid=? WHERE id=?",
                (return_date.isoformat(), fine, issue_id))
    cur.execute("UPDATE books SET copies = copies + 1 WHERE id=?", (book_id,))
    conn.commit()
    conn.close()
    print(f"✅ Returned. Fine: ₹{fine}")

def list_issued():
    conn = connect()
    cur = conn.cursor()
    cur.execute("""
    SELECT i.id,b.title,m.name,i.issue_date,i.due_date,i.return_date,i.fine_paid
    FROM issues i
    JOIN books b ON i.book_id=b.id
    JOIN members m ON i.member_id=m.id
    ORDER BY i.issue_date DESC
    """)
    rows = cur.fetchall()
    conn.close()
    for r in rows:
        print(r)

# --- Menu ---
def menu():
    init_db()
    while True:
        print("""
1.Add Book  2.List Books
3.Add Member 4.List Members
5.Issue Book 6.Return Book 7.List Issued
8.Exit
""")
        choice = input("Choose: ").strip()
        if choice == "1":
            add_book(input("Title: "), input("Author: "), input("ISBN: "), int(input("Copies: ") or "1"))
        elif choice == "2":
            list_books()
        elif choice == "3":
            add_member(input("Name: "), input("Email: "), input("Phone: "))
        elif choice == "4":
            list_members()
        elif choice == "5":
            issue_book(int(input("Book ID: ")), int(input("Member ID: ")), int(input("Days: ") or "14"))
        elif choice == "6":
            return_book(int(input("Issue ID: ")))
        elif choice == "7":
            list_issued()
        elif choice == "8":
            print("Bye 👋")
            break
        else:
            print("Invalid choice.")

# --- Run ---
if __name__ == "__main__":
    menu()
