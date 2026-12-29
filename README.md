<img width="836" height="593" alt="image" src="https://github.com/user-attachments/assets/f69059c4-74f3-4c8b-8566-67a3c89b95fa" />

# Library Management System

A web-based system built with **Python** (Flask) and **SQLite** for managing books, authors, students and borrowed books.

## Features

| File | Description |
|------|-------------|
| `dashboard.html` | Overview page and navigation |
| `books.html`, `edit_book.html` | View, add and edit books |
| `authors.html`, `edit_author.html` | View, add and edit authors |
| `student.html`, `edit_student.html` | View, add and edit students |
| `borrowed_book.html` | Track borrowed and returned books |
| `base.html` | Shared layout and navigation |

## Tech Stack

- **Backend:** Python (Flask)
- **Database:** SQLite (`Library.db`)
- **Frontend:** HTML with Jinja2 templates

## Project Structure

```text
librarysystem/
├── app.py          # Application and routes
├── Library.db      # SQLite database
└── templates/      # HTML pages
```

## Setup and Running

1. Clone the repository:
   ```bash
   git clone https://github.com/johnwendylsanchez/librarysystem.git
   cd librarysystem
   ```
2. Install Flask:
   ```bash
   pip install flask
   ```
3. Run the application:
   ```bash
   python app.py
   ```
4. Open http://127.0.0.1:5000/ in your browser.
