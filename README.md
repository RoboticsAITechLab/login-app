# Resume UI (Flask) — Part 2 with Database

This Flask application provides a login-protected resume editor with SQLite database persistence for user accounts and resumes.

Quick start (PowerShell):

```powershell
cd "c:\Users\ankit\Desktop\login-app"
python -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:FLASK_APP = 'app.py'; flask run
```

Then open http://127.0.0.1:5000 and login using demo credentials `user` / `pass`.

**Database Features:**
- SQLite database (`resume_app.db`) automatically created on first run
- User accounts with persistent resume storage
- JSON storage for experiences and education arrays
- Demo user `user`/`pass` created automatically

Files created:
- `app.py` — Flask application with SQLAlchemy models (User, Resume)
- `templates/` — Jinja2 templates (`layout.html`, `login.html`, `editor.html`, `resume.html`)
- `static/css/style.css` — stylesheet for preview and layout
- `requirements.txt` — project dependencies (Flask, Flask-SQLAlchemy)
- `resume_app.db` — SQLite database (created on first run)

Next steps you might want:
- Add user registration functionality
- Hash passwords properly (bcrypt)
- Add PDF export / print styling for polished export
- Support multiple resumes per user
