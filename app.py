from flask import Flask, flash, render_template, request, redirect, session
import requests
import pymysql
import os
from werkzeug.utils import secure_filename


app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(__file__), "static", "uploads")

# ---------------- MYSQL CONNECTION ----------------

def get_connection():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="",  
        database="flask_job_portal",
        cursorclass=pymysql.cursors.DictCursor 
    )


# ---------------- HOME ----------------
@app.route('/')
def home():
    return render_template("index.html")


# ---------------- ABOUT ----------------
@app.route('/about')
def about():
    return render_template("about.html")


# ---------------- SIGNUP ----------------
@app.route('/signup', methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")

        conn = get_connection()
        c = conn.cursor(pymysql.cursors.DictCursor)

        try:
            c.execute(
                "INSERT INTO users (name,email,password) VALUES (%s,%s,%s)",
                (name, email, password)
            )
            conn.commit()

        except Exception as e:
            conn.close()
            return f"Database Error: {e}"

        conn.close()
        return redirect("/login")

    return render_template("signup.html")


# ---------------- LOGIN ----------------
@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_connection()
        c = conn.cursor()
        c.execute(
            "SELECT * FROM users WHERE email=%s AND password=%s",
            (email, password)
        )
        user = c.fetchone()
        conn.close()

        if user:
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect("/dashboard")
        else:
            return "Invalid Email or Password!"

    return render_template("login.html")


# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect("/")


# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    return render_template("dashboard.html")



# ---------------- PROFILE ----------------
@app.route('/profile', methods=['GET', 'POST'])
def profile():

    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    conn = get_connection()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    # 🔹 UPDATE PART
    if request.method == 'POST':
        name = request.form['name']
        headline = request.form['headline']
        location = request.form['location']
        phone = request.form['phone']
        skills = request.form['skills']
        bio = request.form['bio']

        image_file = request.files.get("image")

        if image_file and image_file.filename != "":
            image_name = secure_filename(image_file.filename)
            image_path = os.path.join(app.config["UPLOAD_FOLDER"], image_name)
            image_file.save(image_path)

            cursor.execute("""
                UPDATE users 
                SET name=%s, headline=%s, location=%s, phone=%s, 
                    skills=%s, bio=%s, profile_image=%s
                WHERE id=%s
            """, (name, headline, location, phone, skills, bio, image_name, user_id))

        else:
            cursor.execute("""
                UPDATE users 
                SET name=%s, headline=%s, location=%s, phone=%s, 
                    skills=%s, bio=%s
                WHERE id=%s
            """, (name, headline, location, phone, skills, bio, user_id))

        conn.commit()
        conn.close()
        return redirect('/profile')

    # 🔹 FETCH PART
    cursor.execute("SELECT * FROM users WHERE id=%s", (user_id,))
    user = cursor.fetchone()
    conn.close()

    return render_template('profile.html', user=user)

# ---------------- JOB SEARCH ----------------
@app.route('/jobs', methods=["GET"])
def jobs():
    search = request.args.get('search')
    location = request.args.get("location")

    if not search and not location:
        full_query = "Diploma Engineer OR Technician OR Polytechnic jobs in India"

    else:
        # If only search filled
        if search and not location:
            full_query = f"{search} Diploma Engineer OR Technician OR Polytechnic jobs in India"

        # If only location filled
        elif location and not search:
            full_query = f"Diploma Engineer OR Technician OR Polytechnic jobs in {location}"

        # If both filled
        else:
            full_query = f"{search} Diploma Engineer OR Technician OR Polytechnic jobs in {location}" 
        
    url = "https://jsearch.p.rapidapi.com/search"

    querystring = {
        "query": full_query,
        "page": "1",
        "num_pages": "1"
    }

    headers = {
        'x-rapidapi-key': "94a8f93627msh3455328fd91b0cdp1385c3jsnd7007b837452",
        'x-rapidapi-host': "jsearch.p.rapidapi.com" 
    }

    response = requests.get(url, headers=headers, params=querystring)

    if response.status_code != 200:
        return "API Error - Check your API key"

    data = response.json()
    jobs_data = data.get("data", [])
    
    filtered_jobs = []

    blocked_keywords = ["btech", "b.tech", "mtech", "mba", "phd"]

    for job in jobs_data:
        title = (job.get("job_title") or "").lower()

        # Remove unwanted degree jobs
        if any(word in title for word in blocked_keywords):
            continue

        filtered_jobs.append(job)

    if session.get("user_id"):
        return render_template("jobs.html", jobs=filtered_jobs, user_name=session.get("user_name"))
    return render_template("Public_jobs.html", jobs=filtered_jobs)

# ---------------- APPLY JOB ----------------
@app.route('/apply', methods=["POST"])
def apply_job():

    if "user_id" not in session:
        return redirect("/login")

    title = request.form["title"]
    company = request.form["company"]
    link = request.form["link"]

    conn = get_connection()
    c = conn.cursor()

    # Duplicate apply prevent
    c.execute(
        "SELECT * FROM apply_history WHERE user_id=%s AND link=%s",
        (session["user_id"], link)
    )
    already = c.fetchone()

    if not already:
        c.execute(
            "INSERT INTO apply_history (user_id,title,company,link) VALUES (%s,%s,%s,%s)",
            (session["user_id"], title, company, link)
        )
        conn.commit()

    conn.close()

    return redirect(link)   


# ---------------- APPLIED JOBS ----------------
@app.route('/applied')
def applied():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_connection()
    c = conn.cursor(pymysql.cursors.DictCursor)

    c.execute(
        "SELECT title,company,link,applied_date FROM apply_history WHERE user_id=%s ORDER BY applied_date DESC",
        (session["user_id"],)
    )

    jobs = c.fetchall()
    conn.close()

    return render_template("applied.html", jobs=jobs)


# ---------------- SAVE JOB ----------------
from flask import jsonify

@app.route('/save', methods=["POST"])
def save_job():

    if "user_id" not in session:
        return jsonify({"status": "login_required"})

    title = request.form.get("title")
    company = request.form.get("company")
    link = request.form.get("link")

    conn = get_connection()
    c = conn.cursor()

    # Duplicate prevent
    c.execute(
        "SELECT * FROM saved_jobs WHERE user_id=%s AND link=%s",
        (session["user_id"], link)
    )
    already = c.fetchone()

    if not already:
        c.execute(
            "INSERT INTO saved_jobs (user_id,title,company,link) VALUES (%s,%s,%s,%s)",
            (session["user_id"], title, company, link)
        )
        conn.commit()

    conn.close()

    return jsonify({"status": "saved"})  

# ---------------- SAVED JOBS ----------------
@app.route('/saved')
def saved():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_connection()
    c = conn.cursor(pymysql.cursors.DictCursor)

    c.execute(
        "SELECT id,title,company,link,saved_date FROM saved_jobs WHERE user_id=%s ORDER BY saved_date DESC",
        (session["user_id"],)
    )

    jobs = c.fetchall()
    conn.close()

    return render_template("saved.html", jobs=jobs)


# ---------------- DELETE SAVED JOB ----------------
@app.route('/delete_saved/<int:id>', methods=["POST"])
def delete_saved(id):

    if "user_id" not in session:
        return redirect("/login")

    conn = get_connection()
    c = conn.cursor()

    # Only delete user's own saved job
    c.execute(
        "DELETE FROM saved_jobs WHERE id=%s AND user_id=%s",
        (id, session["user_id"])
    )

    conn.commit()
    conn.close()

    return redirect("/saved")

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)
