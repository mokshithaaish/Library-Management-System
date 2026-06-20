# 🌿 GreenLeaf Library — Flask Edition

A full-stack Library Book Issuance & Fine Management System, built with **Flask + HTML/CSS** for complete design control, backed by **MySQL**.

**Built by:** Deva Priya K S & Duvur Mokshitha Aishwarya

🔗 **Live Demo:** [greenleaf-library.onrender.com](https://greenleaf-library.onrender.com)
*(Free-tier hosting — the first load after inactivity may take ~30-60 seconds to wake up.)*

---

## 🗂️ Project Structure

```
library_flask/
├── app.py                      ← Flask routes (all logic)
├── db.py                       ← Database connection & queries
├── schema.sql                  ← MySQL schema + sample data
├── requirements.txt
├── templates/
│   ├── base.html                ← Shared head, fonts, flash messages
│   ├── _admin_sidebar.html      ← Admin nav (reused on every admin page)
│   ├── _student_sidebar.html    ← Student nav (reused on every student page)
│   ├── login.html
│   ├── admin_dashboard.html
│   ├── admin_students.html
│   ├── admin_student_history.html
│   ├── admin_books.html
│   ├── admin_issue_return.html
│   ├── admin_reports.html
│   ├── student_dashboard.html
│   ├── student_browse.html
│   ├── student_history.html
│   └── student_profile.html
└── static/
    ├── css/style.css            ← The entire design system lives here
    └── js/main.js
```

📊 **Database schema:** See [`ER_DIAGRAM.md`](./ER_DIAGRAM.md) for the full entity relationship diagram.

---

## ⚙️ Setup Instructions

### Step 1 — Set up MySQL
```
mysql -u root -p < schema.sql
```

### Step 2 — Configure DB credentials

Copy the example environment file and fill in your real password:
```
cp .env.example .env
```
Then open `.env` and set your MySQL password:
```
DB_PASSWORD=YOUR_PASSWORD_HERE
```

**Never commit `.env` to GitHub** — it's already excluded via `.gitignore`. Only `.env.example` (with placeholder values) gets uploaded.

### Step 3 — Install dependencies
```
pip install -r requirements.txt
```

### Step 4 — Run the app
```
python app.py
```

Open **http://localhost:5000** in your browser.

---

## 🔐 Default Logins

| Role | Username/Roll | Password |
|------|---------------|----------|
| Admin | `admin` | `admin123` |
| Student | `CS001` | `CS001` |
| Student | `CS002` | `CS002` |

---

## 🎨 Design System

Unlike the Streamlit version, **every visual detail is under your control** in `static/css/style.css`:

- **Colors** — defined as CSS variables at the top of the file (`--forest-deep`, `--gold`, `--cream`, etc.) — change one value to re-theme the entire app.
- **Fonts** — `Fraunces` (headings), `Source Serif 4` (body text), `JetBrains Mono` (roll numbers, dates, ISBNs) — loaded from Google Fonts in `base.html`.
- **Signature element** — book entries are styled as library card-catalog index cards, with a little punch-hole tab detail at the top.

To change the font, just edit the Google Fonts link in `templates/base.html` and update the `--serif-display` / `--serif-body` variables in `style.css`.

---

## 🧩 How It Works

- **No JavaScript framework** — tabs and modals are handled with small vanilla JS functions in `static/js/main.js`.
- **Forms POST directly to Flask routes**, which talk to MySQL through `db.py` and redirect back with a flash message.
- **Session-based auth** — `session["role"]` distinguishes admin vs student, and route decorators (`@admin_required`, `@student_required`) guard each page.

---

## 🌐 Deploying Live (Render + Aiven)

This app can be deployed for free using **Render** (hosts the Flask app) + **Aiven** (hosts the MySQL database), since Render's free database tier is PostgreSQL only.

### 1. Set up Aiven MySQL
1. Sign up at [aiven.io](https://aiven.io) (no card required)
2. Create a new service → **MySQL** → **Free** plan
3. Once running, copy the **Host**, **Port**, **User**, and **Password** from the service Overview page
4. Load the schema:
   ```
   mysql -h YOUR_HOST -P YOUR_PORT -u avnadmin -p --ssl-mode=REQUIRED < schema.sql
   ```

### 2. Deploy to Render
1. Push this project to GitHub (already done if you're reading this from the repo)
2. Go to [render.com](https://render.com) → **New** → **Web Service**
3. Connect your GitHub repo
4. Configure:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
5. Under **Environment**, add these variables (using your Aiven values):
   ```
   DB_HOST=your-service.aivencloud.com
   DB_PORT=12345
   DB_USER=avnadmin
   DB_PASSWORD=your_aiven_password
   DB_NAME=library_db
   DB_SSL=true
   FLASK_SECRET_KEY=some-random-secret-string
   ```
6. Click **Create Web Service** — Render builds and deploys automatically, giving you a live `https://your-app.onrender.com` URL

Render's free tier spins down after inactivity, so the first request after idle time takes about a minute to wake back up — normal for a free-tier demo/college project.

---

## 💰 Fine Configuration

Default: ₹2/day overdue, 14-day loan period. Change in MySQL:
```sql
UPDATE fine_config SET fine_per_day = 5.00, max_borrow_days = 7;
```

---

## 👥 Contributors

| Name |
|------|
| Deva Priya K S |
| Duvur Mokshitha Aishwarya |

