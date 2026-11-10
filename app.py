from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from datetime import date

app = Flask(__name__, template_folder=".", static_folder=".", static_url_path="")
app.secret_key = "dev-secret-key"

DB_NAME = "Library.db"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS Author (
            authID INTEGER PRIMARY KEY AUTOINCREMENT,
            authLName TEXT NOT NULL,
            authFName TEXT NOT NULL,
            authMName TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS Student (
            studID INTEGER PRIMARY KEY AUTOINCREMENT,
            studFName TEXT NOT NULL,
            studMName TEXT,
            studLName TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS Book (
            bookID INTEGER PRIMARY KEY AUTOINCREMENT,
            bookTitle TEXT NOT NULL,
            bookCopies INTEGER NOT NULL DEFAULT 0,
            authID INTEGER NOT NULL,
            FOREIGN KEY (authID) REFERENCES Author(authID)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS BorrowedBook (
            borrowID INTEGER PRIMARY KEY AUTOINCREMENT,
            studID INTEGER NOT NULL,
            bookID INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'borrowed',
            borrowDate TEXT,
            returnDate TEXT,
            FOREIGN KEY (studID) REFERENCES Student(studID),
            FOREIGN KEY (bookID) REFERENCES Book(bookID)
        )
    """)
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    conn = get_db()
    author_count = conn.execute("SELECT COUNT(*) c FROM Author").fetchone()["c"]
    book_count = conn.execute("SELECT COUNT(*) c FROM Book").fetchone()["c"]
    student_count = conn.execute("SELECT COUNT(*) c FROM Student").fetchone()["c"]
    borrowed_count = conn.execute(
        "SELECT COUNT(*) c FROM BorrowedBook WHERE status = 'borrowed'"
    ).fetchone()["c"]
    conn.close()
    return render_template(
        "dashboard.html",
        author_count=author_count,
        book_count=book_count,
        student_count=student_count,
        borrowed_count=borrowed_count,
    )


# ---------------------------------------------------------------------------
# MODULE 1: AUTHOR MANAGEMENT - Add / Search / Update / Delete / View
# ---------------------------------------------------------------------------
@app.route("/authors", methods=["GET", "POST"])
def authors():
    conn = get_db()

    if request.method == "POST":
        lname = request.form["authLName"].strip()
        fname = request.form["authFName"].strip()
        mname = request.form.get("authMName", "").strip()

        if not lname or not fname:
            flash("Last Name and First Name are required.", "error")
        else:
            conn.execute(
                "INSERT INTO Author (authLName, authFName, authMName) VALUES (?, ?, ?)",
                (lname, fname, mname),
            )
            conn.commit()
            flash(f"Author '{fname} {lname}' added.", "success")

    query = request.args.get("q", "").strip()
    if query:
        like = f"%{query}%"
        author_rows = conn.execute(
            "SELECT * FROM Author WHERE authFName LIKE ? OR authLName LIKE ? ORDER BY authLName",
            (like, like),
        ).fetchall()
    else:
        author_rows = conn.execute("SELECT * FROM Author ORDER BY authLName").fetchall()

    conn.close()
    return render_template("authors.html", authors=author_rows, query=query)


@app.route("/authors/edit/<int:auth_id>", methods=["GET", "POST"])
def edit_author(auth_id):
    conn = get_db()
    author = conn.execute("SELECT * FROM Author WHERE authID = ?", (auth_id,)).fetchone()

    if not author:
        flash("Author not found.", "error")
        conn.close()
        return redirect(url_for("authors"))

    if request.method == "POST":
        lname = request.form["authLName"].strip()
        fname = request.form["authFName"].strip()
        mname = request.form.get("authMName", "").strip()

        if not lname or not fname:
            flash("Last Name and First Name are required.", "error")
        else:
            conn.execute(
                "UPDATE Author SET authLName=?, authFName=?, authMName=? WHERE authID=?",
                (lname, fname, mname, auth_id),
            )
            conn.commit()
            conn.close()
            flash("Author updated.", "success")
            return redirect(url_for("authors"))

    conn.close()
    return render_template("edit_author.html", author=author)


@app.route("/authors/delete/<int:auth_id>")
def delete_author(auth_id):
    conn = get_db()
    used = conn.execute("SELECT COUNT(*) c FROM Book WHERE authID = ?", (auth_id,)).fetchone()["c"]

    if used > 0:
        flash("Cannot delete: this author has books on record.", "error")
    else:
        conn.execute("DELETE FROM Author WHERE authID = ?", (auth_id,))
        conn.commit()
        flash("Author deleted.", "success")

    conn.close()
    return redirect(url_for("authors"))


# ---------------------------------------------------------------------------
# MODULE 2: BOOKS MANAGEMENT - Add / Search / Update / Delete / View
# ---------------------------------------------------------------------------
@app.route("/books", methods=["GET", "POST"])
def books():
    conn = get_db()

    if request.method == "POST":
        title = request.form["bookTitle"].strip()
        copies = request.form.get("bookCopies", "0").strip()
        auth_id = request.form.get("authID", "")

        if not title or not auth_id:
            flash("Title and Author are required.", "error")
        else:
            conn.execute(
                "INSERT INTO Book (bookTitle, bookCopies, authID) VALUES (?, ?, ?)",
                (title, int(copies or 0), auth_id),
            )
            conn.commit()
            flash(f"'{title}' added.", "success")

    query = request.args.get("q", "").strip()
    base_sql = """
        SELECT b.bookID, b.bookTitle, b.bookCopies, b.authID,
               a.authFName, a.authLName
        FROM Book b JOIN Author a ON a.authID = b.authID
    """
    if query:
        like = f"%{query}%"
        book_rows = conn.execute(
            base_sql + " WHERE b.bookTitle LIKE ? OR a.authLName LIKE ? ORDER BY b.bookTitle",
            (like, like),
        ).fetchall()
    else:
        book_rows = conn.execute(base_sql + " ORDER BY b.bookTitle").fetchall()

    all_authors = conn.execute("SELECT * FROM Author ORDER BY authLName").fetchall()
    conn.close()
    return render_template("books.html", books=book_rows, authors=all_authors, query=query)


@app.route("/books/edit/<int:book_id>", methods=["GET", "POST"])
def edit_book(book_id):
    conn = get_db()
    book = conn.execute("SELECT * FROM Book WHERE bookID = ?", (book_id,)).fetchone()

    if not book:
        flash("Book not found.", "error")
        conn.close()
        return redirect(url_for("books"))

    if request.method == "POST":
        title = request.form["bookTitle"].strip()
        copies = request.form.get("bookCopies", "0").strip()
        auth_id = request.form.get("authID", "")

        if not title or not auth_id:
            flash("Title and Author are required.", "error")
        else:
            borrowed_now = conn.execute(
                "SELECT COUNT(*) c FROM BorrowedBook WHERE bookID = ? AND status = 'borrowed'",
                (book_id,),
            ).fetchone()["c"]
            if int(copies or 0) < borrowed_now:
                flash(f"Copies can't be less than {borrowed_now} (currently borrowed).", "error")
            else:
                conn.execute(
                    "UPDATE Book SET bookTitle=?, bookCopies=?, authID=? WHERE bookID=?",
                    (title, int(copies or 0), auth_id, book_id),
                )
                conn.commit()
                conn.close()
                flash("Book updated.", "success")
                return redirect(url_for("books"))

    all_authors = conn.execute("SELECT * FROM Author ORDER BY authLName").fetchall()
    conn.close()
    return render_template("edit_book.html", book=book, authors=all_authors)


@app.route("/books/delete/<int:book_id>")
def delete_book(book_id):
    conn = get_db()
    active = conn.execute(
        "SELECT COUNT(*) c FROM BorrowedBook WHERE bookID = ? AND status = 'borrowed'",
        (book_id,),
    ).fetchone()["c"]

    if active > 0:
        flash("Cannot delete: this book is currently borrowed.", "error")
    else:
        try:
            conn.execute("DELETE FROM Book WHERE bookID = ?", (book_id,))
            conn.commit()
            flash("Book deleted.", "success")
        except sqlite3.IntegrityError:
            flash("Cannot delete: this book has borrow history on record.", "error")

    conn.close()
    return redirect(url_for("books"))


# ---------------------------------------------------------------------------
# MODULE 3: STUDENTS MANAGEMENT - Add / Search / Update / Delete / View
# ---------------------------------------------------------------------------
@app.route("/students", methods=["GET", "POST"])
def students():
    conn = get_db()

    if request.method == "POST":
        fname = request.form["studFName"].strip()
        mname = request.form.get("studMName", "").strip()
        lname = request.form["studLName"].strip()

        if not fname or not lname:
            flash("First Name and Last Name are required.", "error")
        else:
            conn.execute(
                "INSERT INTO Student (studFName, studMName, studLName) VALUES (?, ?, ?)",
                (fname, mname, lname),
            )
            conn.commit()
            flash(f"Student '{fname} {lname}' added.", "success")

    query = request.args.get("q", "").strip()
    if query:
        like = f"%{query}%"
        student_rows = conn.execute(
            "SELECT * FROM Student WHERE studFName LIKE ? OR studLName LIKE ? ORDER BY studLName",
            (like, like),
        ).fetchall()
    else:
        student_rows = conn.execute("SELECT * FROM Student ORDER BY studLName").fetchall()

    conn.close()
    return render_template("students.html", students=student_rows, query=query)


@app.route("/students/edit/<int:stud_id>", methods=["GET", "POST"])
def edit_student(stud_id):
    conn = get_db()
    student = conn.execute("SELECT * FROM Student WHERE studID = ?", (stud_id,)).fetchone()

    if not student:
        flash("Student not found.", "error")
        conn.close()
        return redirect(url_for("students"))

    if request.method == "POST":
        fname = request.form["studFName"].strip()
        mname = request.form.get("studMName", "").strip()
        lname = request.form["studLName"].strip()

        if not fname or not lname:
            flash("First Name and Last Name are required.", "error")
        else:
            conn.execute(
                "UPDATE Student SET studFName=?, studMName=?, studLName=? WHERE studID=?",
                (fname, mname, lname, stud_id),
            )
            conn.commit()
            conn.close()
            flash("Student updated.", "success")
            return redirect(url_for("students"))

    conn.close()
    return render_template("edit_student.html", student=student)


@app.route("/students/delete/<int:stud_id>")
def delete_student(stud_id):
    conn = get_db()
    active = conn.execute(
        "SELECT COUNT(*) c FROM BorrowedBook WHERE studID = ? AND status = 'borrowed'",
        (stud_id,),
    ).fetchone()["c"]

    if active > 0:
        flash("Cannot delete: this student currently has borrowed books.", "error")
    else:
        try:
            conn.execute("DELETE FROM Student WHERE studID = ?", (stud_id,))
            conn.commit()
            flash("Student deleted.", "success")
        except sqlite3.IntegrityError:
            flash("Cannot delete: this student has borrow history on record.", "error")

    conn.close()
    return redirect(url_for("students"))


# ---------------------------------------------------------------------------
# MODULE 4: BORROWED BOOK - all-in-one page
#   - Inquire availability of book (bookCopies vs currently borrowed)
#   - Borrow a book
#   - View only borrowed (not yet returned) records
#   - Return a borrowed book
#   - View only returned records
# ---------------------------------------------------------------------------
@app.route("/borrowedbook", methods=["GET", "POST"])
def borrowed_book():
    conn = get_db()

    if request.method == "POST":
        book_id = int(request.form["bookID"])
        stud_id = int(request.form["studID"])

        copies = conn.execute("SELECT bookCopies FROM Book WHERE bookID = ?", (book_id,)).fetchone()
        borrowed_now = conn.execute(
            "SELECT COUNT(*) c FROM BorrowedBook WHERE bookID = ? AND status = 'borrowed'", (book_id,)
        ).fetchone()["c"]

        if not copies or borrowed_now >= copies["bookCopies"]:
            flash("No available copies of this book right now.", "error")
        else:
            conn.execute(
                "INSERT INTO BorrowedBook (studID, bookID, status, borrowDate) VALUES (?, ?, 'borrowed', ?)",
                (stud_id, book_id, date.today().isoformat()),
            )
            conn.commit()
            flash("Book borrowed successfully.", "success")

    # --- Inquire availability (optionally filtered by search box) ---
    query = request.args.get("q", "").strip()
    inquire_sql = """
        SELECT b.bookID, b.bookTitle, b.bookCopies, a.authFName, a.authLName,
               (SELECT COUNT(*) FROM BorrowedBook bb WHERE bb.bookID = b.bookID AND bb.status = 'borrowed') AS borrowedCount
        FROM Book b JOIN Author a ON a.authID = b.authID
    """
    if query:
        like = f"%{query}%"
        inquire_rows = conn.execute(inquire_sql + " WHERE b.bookTitle LIKE ? ORDER BY b.bookTitle", (like,)).fetchall()
    else:
        inquire_rows = conn.execute(inquire_sql + " ORDER BY b.bookTitle").fetchall()

    availability = []
    for r in inquire_rows:
        availability.append({
            "bookTitle": r["bookTitle"], "bookCopies": r["bookCopies"],
            "author": f"{r['authFName']} {r['authLName']}",
            "borrowedCount": r["borrowedCount"], "available": r["bookCopies"] - r["borrowedCount"],
        })

    # --- Books available to borrow + students, for the Borrow form ---
    books_available = conn.execute("""
        SELECT b.bookID, b.bookTitle, b.bookCopies, a.authFName, a.authLName,
               (SELECT COUNT(*) FROM BorrowedBook bb WHERE bb.bookID = b.bookID AND bb.status = 'borrowed') AS borrowedCount
        FROM Book b JOIN Author a ON a.authID = b.authID
        WHERE b.bookCopies > (SELECT COUNT(*) FROM BorrowedBook bb WHERE bb.bookID = b.bookID AND bb.status = 'borrowed')
        ORDER BY b.bookTitle
    """).fetchall()
    all_students = conn.execute("SELECT * FROM Student ORDER BY studLName").fetchall()

    # --- Currently borrowed (not yet returned) ---
    borrowed_rows = conn.execute("""
        SELECT bb.borrowID, b.bookTitle, s.studFName, s.studLName, bb.borrowDate
        FROM BorrowedBook bb
        JOIN Book b ON b.bookID = bb.bookID
        JOIN Student s ON s.studID = bb.studID
        WHERE bb.status = 'borrowed'
        ORDER BY bb.borrowDate DESC
    """).fetchall()

    # --- Returned only ---
    returned_rows = conn.execute("""
        SELECT bb.borrowID, b.bookTitle, s.studFName, s.studLName, bb.borrowDate, bb.returnDate
        FROM BorrowedBook bb
        JOIN Book b ON b.bookID = bb.bookID
        JOIN Student s ON s.studID = bb.studID
        WHERE bb.status = 'returned'
        ORDER BY bb.returnDate DESC
    """).fetchall()

    conn.close()
    return render_template(
        "borrowed_book.html",
        query=query,
        availability=availability,
        books=books_available,
        students=all_students,
        borrowed_rows=borrowed_rows,
        returned_rows=returned_rows,
    )


@app.route("/borrowedbook/return/<int:borrow_id>")
def return_book(borrow_id):
    conn = get_db()
    record = conn.execute(
        "SELECT * FROM BorrowedBook WHERE borrowID = ? AND status = 'borrowed'", (borrow_id,)
    ).fetchone()

    if record:
        conn.execute(
            "UPDATE BorrowedBook SET status = 'returned', returnDate = ? WHERE borrowID = ?",
            (date.today().isoformat(), borrow_id),
        )
        conn.commit()
        flash("Book marked as returned.", "success")
    else:
        flash("Record not found or already returned.", "error")

    conn.close()
    return redirect(url_for("borrowed_book"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
