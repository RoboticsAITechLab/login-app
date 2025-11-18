from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from markupsafe import escape
import json
import os

app = Flask(__name__)
app.secret_key = "change-me-to-a-secure-random-key"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///resume_app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Add enumerate to Jinja2 environment
app.jinja_env.globals.update(enumerate=enumerate)

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)  # In production, hash this!
    resumes = db.relationship('Resume', backref='user', lazy=True)

class Resume(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    title = db.Column(db.String(100))
    summary = db.Column(db.Text)
    experiences = db.Column(db.Text)  # JSON string
    education = db.Column(db.Text)    # JSON string
    skills = db.Column(db.Text)
    
    def get_experiences(self):
        return json.loads(self.experiences) if self.experiences else []
    
    def set_experiences(self, exp_list):
        self.experiences = json.dumps(exp_list)
    
    def get_education(self):
        return json.loads(self.education) if self.education else []
    
    def set_education(self, edu_list):
        self.education = json.dumps(edu_list)


def login_required(f):
    from functools import wraps

    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            flash("Please log in to access that page.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return wrapped


@app.route("/")
def index():
    if session.get("logged_in"):
        return redirect(url_for("editor"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username, password=password).first()
        if user:
            session["logged_in"] = True
            session["user_id"] = user.id
            flash("Logged in successfully.", "success")
            return redirect(url_for("editor"))
        flash("Invalid credentials.", "danger")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        
        # Validation
        if not username or not password:
            flash("Username and password are required.", "danger")
        elif len(username) < 3:
            flash("Username must be at least 3 characters long.", "danger")
        elif len(password) < 4:
            flash("Password must be at least 4 characters long.", "danger")
        elif password != confirm_password:
            flash("Passwords do not match.", "danger")
        elif User.query.filter_by(username=username).first():
            flash("Username already exists. Please choose a different one.", "danger")
        else:
            # Create new user
            new_user = User(username=username, password=password)
            db.session.add(new_user)
            db.session.commit()
            flash("Registration successful! You can now log in.", "success")
            return redirect(url_for("login"))
    
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


def default_resume():
    return {
        "name": "Your Name",
        "title": "Job Title",
        "summary": "A short, compelling professional summary.",
        "experiences": [
            {"role": "Job Role", "company": "Company", "dates": "2022 - Present", "details": "What you did and achieved."}
        ],
        "education": [{"degree": "Degree", "school": "University", "dates": "Year"}],
        "skills": "skill1, skill2, skill3",
    }


@app.route("/editor", methods=["GET", "POST"])
@login_required
def editor():
    user_id = session.get("user_id")
    resume = Resume.query.filter_by(user_id=user_id).first()
    
    if request.method == "POST":
        # Collect basic resume fields
        name = escape(request.form.get("name", "")).strip()
        title = escape(request.form.get("title", "")).strip()
        summary = escape(request.form.get("summary", "")).strip()
        skills = escape(request.form.get("skills", "")).strip()

        # Experiences: expect fields like exp_role_1, exp_company_1, exp_dates_1, exp_details_1
        experiences = []
        i = 1
        while True:
            role = request.form.get(f"exp_role_{i}")
            if not role:
                break
            company = request.form.get(f"exp_company_{i}", "")
            dates = request.form.get(f"exp_dates_{i}", "")
            details = request.form.get(f"exp_details_{i}", "")
            experiences.append({"role": escape(role), "company": escape(company), "dates": escape(dates), "details": escape(details)})
            i += 1

        # Education similar pattern
        education = []
        i = 1
        while True:
            degree = request.form.get(f"edu_degree_{i}")
            if not degree:
                break
            school = request.form.get(f"edu_school_{i}", "")
            dates = request.form.get(f"edu_dates_{i}", "")
            education.append({"degree": escape(degree), "school": escape(school), "dates": escape(dates)})
            i += 1

        # Create or update resume
        if not resume:
            resume = Resume(user_id=user_id)
            db.session.add(resume)
        
        resume.name = name
        resume.title = title
        resume.summary = summary
        resume.skills = skills
        resume.set_experiences(experiences)
        resume.set_education(education)
        
        db.session.commit()
        flash("Resume saved. Preview below.", "success")
        return redirect(url_for("preview"))

    # Convert resume to dict for template compatibility
    if resume:
        resume_data = {
            "name": resume.name,
            "title": resume.title,
            "summary": resume.summary,
            "skills": resume.skills,
            "experiences": resume.get_experiences(),
            "education": resume.get_education()
        }
    else:
        resume_data = default_resume()
    
    return render_template("editor.html", resume=resume_data)


@app.route("/preview")
@login_required
def preview():
    user_id = session.get("user_id")
    resume = Resume.query.filter_by(user_id=user_id).first()
    
    if resume:
        resume_data = {
            "name": resume.name,
            "title": resume.title,
            "summary": resume.summary,
            "skills": resume.skills,
            "experiences": resume.get_experiences(),
            "education": resume.get_education()
        }
    else:
        resume_data = default_resume()
    
    # Convert skills CSV to list
    skills = [s.strip() for s in resume_data.get("skills", "").split(",") if s.strip()]
    return render_template("resume.html", resume=resume_data, skills=skills)


# Initialize database and create demo user
def init_db():
    with app.app_context():
        db.create_all()
        # Create demo user if doesn't exist
        if not User.query.filter_by(username='user').first():
            demo_user = User(username='user', password='pass')
            db.session.add(demo_user)
            db.session.commit()

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
