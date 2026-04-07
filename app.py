from contextlib import closing
import sqlite3

from flask import Flask, flash, g, redirect, render_template, request, url_for


app = Flask(__name__)
app.config["DATABASE"] = "library.db"
app.config["SECRET_KEY"] = "change-this-key"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with closing(db.cursor()) as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                year INTEGER,
                isbn TEXT
            )
            """
        )
        db.commit()


def parse_year(raw_year):
    if not raw_year:
        return None
    try:
        return int(raw_year)
    except ValueError:
        return "invalid"


@app.before_request
def ensure_database():
    init_db()


@app.route("/")
def home():
    return redirect(url_for("books"))


@app.route("/books")
def books():
    rows = get_db().execute("SELECT * FROM books ORDER BY id DESC").fetchall()
    return render_template("books.html", books=rows)


@app.route("/books/new", methods=["GET", "POST"])
def create_book():
    if request.method == "POST":
        title = request.form["title"].strip()
        author = request.form["author"].strip()
        year = request.form["year"].strip()
        isbn = request.form["isbn"].strip()

        if not title or not author:
            flash("Title and author are required.", "error")
            return render_template("book_form.html", book=request.form, action="Create")

        year_value = parse_year(year)
        if year_value == "invalid":
            flash("Year must be a number.", "error")
            return render_template("book_form.html", book=request.form, action="Create")
        get_db().execute(
            "INSERT INTO books (title, author, year, isbn) VALUES (?, ?, ?, ?)",
            (title, author, year_value, isbn or None),
        )
        get_db().commit()
        flash("Book created successfully.", "success")
        return redirect(url_for("books"))

    return render_template("book_form.html", book={}, action="Create")


@app.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
def edit_book(book_id):
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if book is None:
        flash("Book not found.", "error")
        return redirect(url_for("books"))

    if request.method == "POST":
        title = request.form["title"].strip()
        author = request.form["author"].strip()
        year = request.form["year"].strip()
        isbn = request.form["isbn"].strip()

        if not title or not author:
            flash("Title and author are required.", "error")
            return render_template("book_form.html", book=request.form, action="Update")

        year_value = parse_year(year)
        if year_value == "invalid":
            flash("Year must be a number.", "error")
            return render_template("book_form.html", book=request.form, action="Update")
        db.execute(
            "UPDATE books SET title = ?, author = ?, year = ?, isbn = ? WHERE id = ?",
            (title, author, year_value, isbn or None, book_id),
        )
        db.commit()
        flash("Book updated successfully.", "success")
        return redirect(url_for("books"))

    return render_template("book_form.html", book=book, action="Update")


@app.route("/books/<int:book_id>/delete", methods=["POST"])
def delete_book(book_id):
    db = get_db()
    db.execute("DELETE FROM books WHERE id = ?", (book_id,))
    db.commit()
    flash("Book deleted successfully.", "success")
    return redirect(url_for("books"))


if __name__ == "__main__":
    app.run(debug=True)
