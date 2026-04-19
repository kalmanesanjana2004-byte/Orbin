"""
Orbin - Event Handler Discovery, Booking & Management Platform
Flask Application Entry Point

Why Flask over Django?
- Lightweight and minimal boilerplate — perfect for beginners
- More control over project structure
- Easy to understand routing (@app.route)
- Great for REST APIs
- Faster to set up and deploy
"""

import os
import sqlite3
import uuid
from datetime import datetime, date
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, jsonify, g
)

# ─── App Setup ───────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "Orbin-secret-key-2025-change-in-prod")

BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
DATABASE      = os.path.join(BASE_DIR, "Orbin.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "images", "uploads")
ALLOWED_EXT   = {"png", "jpg", "jpeg", "gif", "webp"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"]      = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB

# ─── Database Helpers ─────────────────────────────────────────────────────────
def get_db():
    """Get or create a database connection for the current request."""
    if "_database" not in g:
        g._database = sqlite3.connect(DATABASE)
        g._database.row_factory = sqlite3.Row
        g._database.execute("PRAGMA foreign_keys = ON")
    return g._database

@app.teardown_appcontext
def close_db(exception):
    """Close database connection after each request."""
    db = g.pop("_database", None)
    if db:
        db.close()

def query(sql, args=(), one=False):
    """Run a SELECT query and return results."""
    cur = get_db().execute(sql, args)
    rv  = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv

def execute(sql, args=()):
    """Run an INSERT/UPDATE/DELETE query and return last row id."""
    db  = get_db()
    cur = db.execute(sql, args)
    db.commit()
    return cur.lastrowid

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT

# ─── Database Initialization ─────────────────────────────────────────────────
def init_db():
    """Create all tables and seed initial data."""
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")

    # Create tables
    db.executescript("""
    -- Users table (both clients and providers)
    CREATE TABLE IF NOT EXISTS users (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT    NOT NULL,
        email       TEXT    NOT NULL UNIQUE,
        phone       TEXT,
        password    TEXT    NOT NULL,
        role        TEXT    NOT NULL DEFAULT 'user',  -- 'user', 'provider', 'admin'
        avatar      TEXT    DEFAULT 'default-avatar.png',
        is_active   INTEGER NOT NULL DEFAULT 1,
        created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
    );

    -- Provider profiles
    CREATE TABLE IF NOT EXISTS providers (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id         INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
        business_name   TEXT    NOT NULL,
        category        TEXT    NOT NULL,  -- 'wedding', 'corporate', 'personal', 'public'
        location        TEXT    NOT NULL,
        description     TEXT,
        price_per_day   REAL    NOT NULL DEFAULT 0,
        experience_years INTEGER DEFAULT 0,
        team_size       INTEGER DEFAULT 1,
        rating          REAL    DEFAULT 0,
        total_reviews   INTEGER DEFAULT 0,
        portfolio_img   TEXT    DEFAULT '',
        is_available    INTEGER DEFAULT 1,
        services_offered TEXT   DEFAULT '',
        created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
    );

    -- Bookings
    CREATE TABLE IF NOT EXISTS bookings (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        provider_id     INTEGER NOT NULL REFERENCES providers(id) ON DELETE CASCADE,
        event_type      TEXT    NOT NULL,
        event_date      DATE    NOT NULL,
        event_location  TEXT    NOT NULL,
        guests_count    INTEGER DEFAULT 100,
        duration_days   INTEGER DEFAULT 1,
        total_price     REAL    NOT NULL DEFAULT 0,
        special_requests TEXT,
        status          TEXT    NOT NULL DEFAULT 'pending',  -- pending, confirmed, rejected, completed, cancelled
        payment_status  TEXT    NOT NULL DEFAULT 'pending',  -- pending, paid
        payment_id      TEXT,
        created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
    );

    -- Reviews & Ratings
    CREATE TABLE IF NOT EXISTS reviews (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        provider_id INTEGER NOT NULL REFERENCES providers(id) ON DELETE CASCADE,
        booking_id  INTEGER REFERENCES bookings(id) ON DELETE SET NULL,
        rating      INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
        comment     TEXT,
        created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
    );

    -- Messages
    CREATE TABLE IF NOT EXISTS messages (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        sender_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        receiver_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        content     TEXT    NOT NULL,
        is_read     INTEGER DEFAULT 0,
        created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
    );

    -- Notifications
    CREATE TABLE IF NOT EXISTS notifications (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title       TEXT    NOT NULL,
        message     TEXT    NOT NULL,
        type        TEXT    DEFAULT 'info',  -- info, booking, payment, review
        is_read     INTEGER DEFAULT 0,
        created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # ── Seed Admin ────────────────────────────────────────────────────────────
    admin = db.execute("SELECT id FROM users WHERE role='admin'").fetchone()
    if not admin:
        db.execute(
            "INSERT INTO users (name,email,phone,password,role) VALUES (?,?,?,?,?)",
            ("Admin", "admin@Orbin.com", "9999999999",
             generate_password_hash("admin123"), "admin")
        )

    # ── Seed sample providers ─────────────────────────────────────────────────
    if db.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 0:
        sample_providers = [
            ("Priya Sharma",     "Elegant Occasions",    "priya@Orbin.com",   "9876543210",
             "wedding",   "Mumbai, Maharashtra", "We specialize in creating dreamy weddings with floral arrangements, music, catering, and photography. Over 200 weddings executed.",
             85000, 8, 15, 4.9, "https://images.unsplash.com/photo-1519741497674-611481863552?w=600",
             "Stage Decoration,Catering,Photography,Lighting,Invitations"),

            ("Rajesh Kumar",     "Summit Events",        "rajesh@Orbin.com",  "9876543211",
             "corporate", "Bangalore, Karnataka", "Professional corporate event management for conferences, product launches, team events, and award ceremonies.",
             65000, 6, 20, 4.7, "https://images.unsplash.com/photo-1540575467063-178a50c2df87?w=600",
             "AV Setup,Branding,Registration,Catering,Security"),

            ("Meera Nair",       "Celebration Hub",      "meera@Orbin.com",   "9876543212",
             "personal",  "Chennai, Tamil Nadu",  "From birthday bashes to baby showers, we craft personal celebrations that become lifelong memories.",
             25000, 4, 8,  4.6, "https://images.unsplash.com/photo-1530103862676-de8c9debad1d?w=600",
             "Balloon Décor,Cakes,DJ,Photography,Gifts"),

            ("Arjun Patel",      "Festival Masters",     "arjun@Orbin.com",   "9876543213",
             "public",    "Ahmedabad, Gujarat",   "Large-scale public events, concerts, cultural festivals, and community gatherings with expert crowd management.",
             120000, 10, 50, 4.8, "https://images.unsplash.com/photo-1501281668745-f7f57925c3b4?w=600",
             "Stage,Sound,Security,Permissions,Stalls"),

            ("Sunita Reddy",     "Dream Weddings",       "sunita@Orbin.com",  "9876543214",
             "wedding",   "Hyderabad, Telangana", "Luxury wedding planners creating fairy-tale moments with impeccable attention to detail.",
             110000, 12, 18, 4.9, "https://images.unsplash.com/photo-1465495976277-4387d4b0b4c6?w=600",
             "Mandap Design,Mehndi,Sangeet,Catering,Honeymoon"),

            ("Vikram Singh",     "Corporate Connect",    "vikram@Orbin.com",  "9876543215",
             "corporate", "Delhi, NCR",            "End-to-end corporate solutions for seminars, trade shows, and annual company gatherings.",
             75000, 7, 25, 4.5, "https://images.unsplash.com/photo-1475721027785-f74eccf877e2?w=600",
             "Venue,AV,Hospitality,Transport,Branding"),

            ("Kavya Menon",      "Joy Events",           "kavya@Orbin.com",   "9876543216",
             "personal",  "Kochi, Kerala",         "Your go-to partner for intimate celebrations — birthdays, anniversaries, engagements, and naming ceremonies.",
             20000, 3, 6,  4.4, "https://images.unsplash.com/photo-1528605248644-14dd04022da1?w=600",
             "Decoration,DJ,Catering,Photography,Surprises"),

            ("Anil Verma",       "Grand Stage",          "anil@Orbin.com",    "9876543217",
             "public",    "Jaipur, Rajasthan",     "Cultural festivals, political rallies, sports events, and city-level public gatherings executed flawlessly.",
             95000, 9, 40, 4.6, "https://images.unsplash.com/photo-1459749411175-04bf5292ceea?w=600",
             "Stage,Lighting,Sound,Permissions,Crowd Management"),
        ]

        for sp in sample_providers:
            (name, biz, email, phone, cat, loc, desc,
             price, exp, team, rating, img, services) = sp
            # Create user
            uid = db.execute(
                "INSERT INTO users (name,email,phone,password,role) VALUES (?,?,?,?,?)",
                (name, email, phone, generate_password_hash("provider123"), "provider")
            ).lastrowid
            # Create provider profile
            db.execute(
                """INSERT INTO providers
                   (user_id,business_name,category,location,description,
                    price_per_day,experience_years,team_size,rating,total_reviews,
                    portfolio_img,services_offered)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (uid, biz, cat, loc, desc, price, exp, team, rating, 0, img, services)
            )

        # ── Seed sample regular users ──────────────────────────────────────────
        sample_users = [
            ("Alice Johnson", "alice@gmail.com",   "9111111111"),
            ("Bob Williams",  "bob@gmail.com",     "9222222222"),
            ("Carol Davis",   "carol@gmail.com",   "9333333333"),
        ]
        user_ids = []
        for name, email, phone in sample_users:
            uid = db.execute(
                "INSERT INTO users (name,email,phone,password,role) VALUES (?,?,?,?,?)",
                (name, email, phone, generate_password_hash("user123"), "user")
            ).lastrowid
            user_ids.append(uid)

        # ── Seed sample bookings & reviews ────────────────────────────────────
        providers_list = db.execute("SELECT id, price_per_day FROM providers").fetchall()
        if user_ids and providers_list:
            # Booking 1 – completed
            bid = db.execute(
                """INSERT INTO bookings
                   (user_id,provider_id,event_type,event_date,event_location,
                    guests_count,duration_days,total_price,status,payment_status,payment_id)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (user_ids[0], providers_list[0]["id"], "Wedding",
                 "2025-12-15", "Mumbai", 300, 2,
                 providers_list[0]["price_per_day"] * 2,
                 "completed", "paid", f"TXN{uuid.uuid4().hex[:10].upper()}")
            ).lastrowid
            # Review for booking 1
            db.execute(
                "INSERT INTO reviews (user_id,provider_id,booking_id,rating,comment) VALUES (?,?,?,?,?)",
                (user_ids[0], providers_list[0]["id"], bid, 5,
                 "Absolutely stunning wedding! Every detail was perfect.")
            )
            # Update provider rating
            db.execute(
                "UPDATE providers SET total_reviews = total_reviews + 1 WHERE id = ?",
                (providers_list[0]["id"],)
            )

            # Booking 2 – confirmed
            db.execute(
                """INSERT INTO bookings
                   (user_id,provider_id,event_type,event_date,event_location,
                    guests_count,duration_days,total_price,status,payment_status,payment_id)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (user_ids[1], providers_list[1]["id"], "Corporate Conference",
                 "2026-02-20", "Bangalore", 150, 1,
                 providers_list[1]["price_per_day"],
                 "confirmed", "paid", f"TXN{uuid.uuid4().hex[:10].upper()}")
            )

            # Booking 3 – pending
            db.execute(
                """INSERT INTO bookings
                   (user_id,provider_id,event_type,event_date,event_location,
                    guests_count,duration_days,total_price,status,payment_status)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (user_ids[2], providers_list[2]["id"], "Birthday Party",
                 "2026-03-10", "Chennai", 80, 1,
                 providers_list[2]["price_per_day"],
                 "pending", "pending")
            )

            # Notifications
            db.execute(
                "INSERT INTO notifications (user_id,title,message,type) VALUES (?,?,?,?)",
                (user_ids[0], "Booking Confirmed!",
                 "Your wedding booking with Elegant Occasions is confirmed.", "booking")
            )

    db.commit()
    db.close()
    print("✅ Database initialised successfully.")


# ─── Auth Decorators ──────────────────────────────────────────────────────────
def login_required(f):
    """Redirect to login if not authenticated."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def provider_required(f):
    """Allow only providers."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") not in ("provider", "admin"):
            flash("Provider access required.", "danger")
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    """Allow only admins."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin access required.", "danger")
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return decorated


# ─── Utility ─────────────────────────────────────────────────────────────────
def get_unread_notifications(user_id):
    return query(
        "SELECT COUNT(*) as c FROM notifications WHERE user_id=? AND is_read=0",
        (user_id,), one=True
    )["c"]

def add_notification(user_id, title, message, ntype="info"):
    execute(
        "INSERT INTO notifications (user_id,title,message,type) VALUES (?,?,?,?)",
        (user_id, title, message, ntype)
    )

def rows_to_dicts(rows):
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────────────────────────────────────
# PUBLIC ROUTES
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    """Home page with featured providers."""
    # Top-rated providers
    top_providers = rows_to_dicts(query("""
        SELECT p.*, u.name AS owner_name
        FROM providers p JOIN users u ON u.id = p.user_id
        WHERE p.is_available = 1
        ORDER BY p.rating DESC LIMIT 8
    """))

    # Stats
    stats = {
        "providers": query("SELECT COUNT(*) as c FROM providers", one=True)["c"],
        "bookings":  query("SELECT COUNT(*) as c FROM bookings WHERE status='completed'", one=True)["c"],
        "users":     query("SELECT COUNT(*) as c FROM users WHERE role='user'", one=True)["c"],
    }
    return render_template("index.html",
                           top_providers=top_providers,
                           stats=stats,
                           active_page="home")


@app.route("/search")
def search():
    """Search & filter event managers."""
    keyword  = request.args.get("q",        "").strip()
    category = request.args.get("category", "").strip()
    location = request.args.get("location", "").strip()
    min_p    = request.args.get("min_price", 0,     type=float)
    max_p    = request.args.get("max_price", 999999, type=float)
    min_r    = request.args.get("min_rating", 0,    type=float)
    sort_by  = request.args.get("sort", "rating")

    sql = """
        SELECT p.*, u.name AS owner_name
        FROM providers p JOIN users u ON u.id = p.user_id
        WHERE p.price_per_day BETWEEN ? AND ?
          AND p.rating >= ?
    """
    args = [min_p, max_p, min_r]

    if keyword:
        sql += " AND (p.business_name LIKE ? OR p.description LIKE ? OR p.location LIKE ?)"
        kw = f"%{keyword}%"
        args += [kw, kw, kw]
    if category:
        sql += " AND p.category = ?"
        args.append(category)
    if location:
        sql += " AND p.location LIKE ?"
        args.append(f"%{location}%")

    order_map = {
        "rating":    "p.rating DESC",
        "price_asc": "p.price_per_day ASC",
        "price_desc":"p.price_per_day DESC",
        "newest":    "p.created_at DESC",
    }
    sql += f" ORDER BY {order_map.get(sort_by, 'p.rating DESC')}"

    providers = rows_to_dicts(query(sql, args))
    return render_template("search.html",
                           providers=providers,
                           keyword=keyword, category=category,
                           location=location, sort_by=sort_by,
                           active_page="search")


@app.route("/provider/<int:pid>")
def provider_profile(pid):
    """Public provider profile page."""
    prov = query("""
        SELECT p.*, u.name AS owner_name, u.email, u.phone, u.avatar
        FROM providers p JOIN users u ON u.id = p.user_id
        WHERE p.id = ?
    """, (pid,), one=True)

    if not prov:
        flash("Provider not found.", "danger")
        return redirect(url_for("search"))

    reviews = rows_to_dicts(query("""
        SELECT r.*, u.name AS reviewer_name
        FROM reviews r JOIN users u ON u.id = r.user_id
        WHERE r.provider_id = ?
        ORDER BY r.created_at DESC LIMIT 10
    """, (pid,)))

    return render_template("provider_profile.html",
                           provider=dict(prov),
                           reviews=reviews,
                           active_page="search")


# ─────────────────────────────────────────────────────────────────────────────
# AUTH ROUTES
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard_redirect"))

    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        pwd   = request.form.get("password", "")

        user = query("SELECT * FROM users WHERE email=? AND is_active=1",
                     (email,), one=True)

        if user and check_password_hash(user["password"], pwd):
            session.clear()
            session.update({
                "user_id":  user["id"],
                "name":     user["name"],
                "email":    user["email"],
                "role":     user["role"],
                "avatar":   user["avatar"],
            })
            flash(f"Welcome back, {user['name']}! 🎉", "success")
            return redirect(url_for("dashboard_redirect"))
        else:
            error = "Invalid email or password."

    return render_template("login.html", error=error)


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if "user_id" in session:
        return redirect(url_for("dashboard_redirect"))

    error = None
    if request.method == "POST":
        name  = request.form.get("name",  "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        pwd   = request.form.get("password", "")
        pwd2  = request.form.get("confirm_password", "")
        role  = request.form.get("role", "user")  # user or provider

        if not all([name, email, pwd, pwd2]):
            error = "All fields are required."
        elif pwd != pwd2:
            error = "Passwords do not match."
        elif len(pwd) < 6:
            error = "Password must be at least 6 characters."
        elif query("SELECT id FROM users WHERE email=?", (email,), one=True):
            error = "Email already registered."
        elif role not in ("user", "provider"):
            error = "Invalid role."
        else:
            uid = execute(
                "INSERT INTO users (name,email,phone,password,role) VALUES (?,?,?,?,?)",
                (name, email, phone, generate_password_hash(pwd), role)
            )
            # If provider, create a blank profile to fill in
            if role == "provider":
                execute(
                    """INSERT INTO providers
                       (user_id,business_name,category,location,description,price_per_day)
                       VALUES (?,?,?,?,?,?)""",
                    (uid, f"{name}'s Events", "wedding", "Your City",
                     "Tell clients about your services.", 50000)
                )
            add_notification(uid, "Welcome to Orbin! 🎉",
                             "Complete your profile to get started.", "info")
            session.clear()
            session.update({
                "user_id": uid, "name": name,
                "email": email, "role": role, "avatar": "default-avatar.png"
            })
            flash("Account created! Welcome to Orbin 🎊", "success")
            if role == "provider":
                flash("Please complete your provider profile.", "info")
                return redirect(url_for("edit_provider_profile"))
            return redirect(url_for("user_dashboard"))

    return render_template("signup.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard_redirect():
    role = session.get("role")
    if role == "admin":
        return redirect(url_for("admin_dashboard"))
    elif role == "provider":
        return redirect(url_for("provider_dashboard"))
    return redirect(url_for("user_dashboard"))


# ─────────────────────────────────────────────────────────────────────────────
# USER ROUTES
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/user/dashboard")
@login_required
def user_dashboard():
    uid = session["user_id"]

    bookings = rows_to_dicts(query("""
        SELECT b.*, p.business_name, p.category, p.portfolio_img, u.name AS provider_name
        FROM bookings b
        JOIN providers p ON p.id = b.provider_id
        JOIN users u ON u.id = p.user_id
        WHERE b.user_id = ?
        ORDER BY b.created_at DESC
    """, (uid,)))

    notifs = rows_to_dicts(query(
        "SELECT * FROM notifications WHERE user_id=? ORDER BY created_at DESC LIMIT 10",
        (uid,)
    ))
    unread = get_unread_notifications(uid)

    # Stats
    total_bookings    = len(bookings)
    confirmed_bookings= sum(1 for b in bookings if b["status"] == "confirmed")
    completed_bookings= sum(1 for b in bookings if b["status"] == "completed")
    total_spent       = sum(b["total_price"] for b in bookings if b["payment_status"] == "paid")

    return render_template("dashboard/user_dashboard.html",
                           bookings=bookings,
                           notifications=notifs,
                           unread=unread,
                           stats={
                               "total":     total_bookings,
                               "confirmed": confirmed_bookings,
                               "completed": completed_bookings,
                               "spent":     total_spent,
                           })


@app.route("/user/profile", methods=["GET", "POST"])
@login_required
def user_profile():
    uid = session["user_id"]
    if request.method == "POST":
        name  = request.form.get("name",  "").strip()
        phone = request.form.get("phone", "").strip()
        if name:
            execute("UPDATE users SET name=?, phone=? WHERE id=?", (name, phone, uid))
            session["name"] = name
            flash("Profile updated!", "success")
        return redirect(url_for("user_dashboard"))

    user = query("SELECT * FROM users WHERE id=?", (uid,), one=True)
    return render_template("user_profile.html", user=dict(user))


# ─────────────────────────────────────────────────────────────────────────────
# BOOKING ROUTES
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/book/<int:pid>", methods=["GET", "POST"])
@login_required
def book_provider(pid):
    """User books a provider."""
    if session.get("role") != "user":
        flash("Only regular users can book providers.", "warning")
        return redirect(url_for("provider_profile", pid=pid))

    prov = query("""
        SELECT p.*, u.name AS owner_name
        FROM providers p JOIN users u ON u.id = p.user_id
        WHERE p.id = ?
    """, (pid,), one=True)

    if not prov:
        flash("Provider not found.", "danger")
        return redirect(url_for("search"))

    if request.method == "POST":
        event_type    = request.form.get("event_type",    "").strip()
        event_date    = request.form.get("event_date",    "").strip()
        event_location= request.form.get("event_location","").strip()
        guests        = int(request.form.get("guests_count", 100))
        days          = int(request.form.get("duration_days", 1))
        special_req   = request.form.get("special_requests", "").strip()
        total_price   = prov["price_per_day"] * days

        if not all([event_type, event_date, event_location]):
            flash("Please fill all required fields.", "danger")
            return redirect(url_for("book_provider", pid=pid))

        bid = execute(
            """INSERT INTO bookings
               (user_id,provider_id,event_type,event_date,event_location,
                guests_count,duration_days,total_price,special_requests)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (session["user_id"], pid, event_type, event_date, event_location,
             guests, days, total_price, special_req)
        )

        # Notify provider
        prov_user = query("SELECT id FROM users WHERE id=?", (prov["user_id"],), one=True)
        if prov_user:
            add_notification(prov_user["id"],
                             "New Booking Request!",
                             f"{session['name']} wants to book you for {event_type} on {event_date}.",
                             "booking")

        flash("Booking request sent! Proceed to payment.", "success")
        return redirect(url_for("payment_page", bid=bid))

    return render_template("booking/book.html", provider=dict(prov))


@app.route("/payment/<int:bid>", methods=["GET", "POST"])
@login_required
def payment_page(bid):
    """Simulated payment page."""
    uid = session["user_id"]
    booking = query("""
        SELECT b.*, p.business_name, p.portfolio_img, u.name AS provider_name
        FROM bookings b
        JOIN providers p ON p.id = b.provider_id
        JOIN users u ON u.id = p.user_id
        WHERE b.id = ? AND b.user_id = ?
    """, (bid, uid), one=True)

    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for("user_dashboard"))

    if booking["payment_status"] == "paid":
        return redirect(url_for("booking_confirmation", bid=bid))

    if request.method == "POST":
        method = request.form.get("payment_method", "")
        pay_id = f"EVZ{uuid.uuid4().hex[:10].upper()}"
        execute(
            "UPDATE bookings SET payment_status='paid', payment_id=? WHERE id=?",
            (pay_id, bid)
        )
        add_notification(uid, "Payment Successful! 💳",
                         f"Payment of ₹{booking['total_price']:,.0f} confirmed. ID: {pay_id}",
                         "payment")
        flash("Payment successful! 🎉", "success")
        return redirect(url_for("booking_confirmation", bid=bid))

    return render_template("booking/payment.html", booking=dict(booking))


@app.route("/booking/confirmation/<int:bid>")
@login_required
def booking_confirmation(bid):
    uid = session["user_id"]
    booking = query("""
        SELECT b.*, p.business_name, p.category, p.portfolio_img,
               p.location AS provider_location,
               u.name AS provider_name, u.phone AS provider_phone, u.email AS provider_email
        FROM bookings b
        JOIN providers p ON p.id = b.provider_id
        JOIN users u ON u.id = p.user_id
        WHERE b.id = ? AND b.user_id = ?
    """, (bid, uid), one=True)

    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for("user_dashboard"))

    return render_template("booking/confirmation.html", booking=dict(booking))


@app.route("/booking/cancel/<int:bid>", methods=["POST"])
@login_required
def cancel_booking(bid):
    uid = session["user_id"]
    booking = query(
        "SELECT * FROM bookings WHERE id=? AND user_id=?", (bid, uid), one=True
    )
    if booking and booking["status"] in ("pending", "confirmed"):
        execute("UPDATE bookings SET status='cancelled' WHERE id=?", (bid,))
        flash("Booking cancelled.", "info")
    return redirect(url_for("user_dashboard"))


@app.route("/review/<int:bid>", methods=["GET", "POST"])
@login_required
def write_review(bid):
    """User writes a review after booking is completed."""
    uid = session["user_id"]
    booking = query(
        "SELECT * FROM bookings WHERE id=? AND user_id=? AND status='completed'",
        (bid, uid), one=True
    )
    if not booking:
        flash("Review only allowed for completed bookings.", "warning")
        return redirect(url_for("user_dashboard"))

    existing = query(
        "SELECT id FROM reviews WHERE booking_id=? AND user_id=?", (bid, uid), one=True
    )
    if existing:
        flash("You have already reviewed this booking.", "info")
        return redirect(url_for("user_dashboard"))

    if request.method == "POST":
        rating  = int(request.form.get("rating", 5))
        comment = request.form.get("comment", "").strip()
        execute(
            "INSERT INTO reviews (user_id,provider_id,booking_id,rating,comment) VALUES (?,?,?,?,?)",
            (uid, booking["provider_id"], bid, rating, comment)
        )
        # Recalculate provider rating
        avg = query(
            "SELECT AVG(rating) as avg, COUNT(*) as cnt FROM reviews WHERE provider_id=?",
            (booking["provider_id"],), one=True
        )
        execute(
            "UPDATE providers SET rating=?, total_reviews=? WHERE id=?",
            (round(avg["avg"], 1), avg["cnt"], booking["provider_id"])
        )
        flash("Review submitted! Thank you. ⭐", "success")
        return redirect(url_for("user_dashboard"))

    prov = query(
        "SELECT p.*, u.name FROM providers p JOIN users u ON u.id=p.user_id WHERE p.id=?",
        (booking["provider_id"],), one=True
    )
    return render_template("review.html", booking=dict(booking), provider=dict(prov))


# ─────────────────────────────────────────────────────────────────────────────
# PROVIDER ROUTES
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/provider/dashboard")
@login_required
@provider_required
def provider_dashboard():
    uid = session["user_id"]
    prov = query(
        "SELECT * FROM providers WHERE user_id=?", (uid,), one=True
    )
    if not prov:
        flash("Provider profile not found. Please complete setup.", "warning")
        return redirect(url_for("edit_provider_profile"))

    pid = prov["id"]

    bookings = rows_to_dicts(query("""
        SELECT b.*, u.name AS client_name, u.email AS client_email, u.phone AS client_phone
        FROM bookings b JOIN users u ON u.id = b.user_id
        WHERE b.provider_id = ?
        ORDER BY b.created_at DESC
    """, (pid,)))

    reviews = rows_to_dicts(query("""
        SELECT r.*, u.name AS reviewer_name
        FROM reviews r JOIN users u ON u.id = r.user_id
        WHERE r.provider_id = ?
        ORDER BY r.created_at DESC LIMIT 5
    """, (pid,)))

    notifs = rows_to_dicts(query(
        "SELECT * FROM notifications WHERE user_id=? ORDER BY created_at DESC LIMIT 10",
        (uid,)
    ))
    unread = get_unread_notifications(uid)

    total_revenue = sum(
        b["total_price"] for b in bookings if b["payment_status"] == "paid"
    )
    upcoming = [b for b in bookings if b["status"] == "confirmed"
                and b["event_date"] >= str(date.today())]

    stats = {
        "total_bookings":   len(bookings),
        "pending":          sum(1 for b in bookings if b["status"] == "pending"),
        "confirmed":        sum(1 for b in bookings if b["status"] == "confirmed"),
        "completed":        sum(1 for b in bookings if b["status"] == "completed"),
        "revenue":          total_revenue,
        "upcoming_count":   len(upcoming),
    }

    return render_template("dashboard/provider_dashboard.html",
                           provider=dict(prov),
                           bookings=bookings,
                           upcoming=upcoming[:5],
                           reviews=reviews,
                           notifications=notifs,
                           unread=unread,
                           stats=stats)


@app.route("/provider/booking/<int:bid>/update", methods=["POST"])
@login_required
@provider_required
def update_booking_status(bid):
    """Provider accepts or rejects a booking."""
    uid    = session["user_id"]
    prov   = query("SELECT id FROM providers WHERE user_id=?", (uid,), one=True)
    status = request.form.get("status")

    if prov and status in ("confirmed", "rejected", "completed"):
        booking = query(
            "SELECT * FROM bookings WHERE id=? AND provider_id=?",
            (bid, prov["id"]), one=True
        )
        if booking:
            execute("UPDATE bookings SET status=? WHERE id=?", (status, bid))
            msg_map = {
                "confirmed": ("Booking Confirmed! ✅",
                              f"Your booking on {booking['event_date']} has been confirmed!"),
                "rejected":  ("Booking Rejected",
                              f"Your booking request on {booking['event_date']} was declined."),
                "completed": ("Event Completed! 🎉",
                              "Your event is marked complete. Please leave a review!"),
            }
            add_notification(booking["user_id"], *msg_map[status], "booking")
            flash(f"Booking {status}.", "success")

    return redirect(url_for("provider_dashboard"))


@app.route("/provider/profile/edit", methods=["GET", "POST"])
@login_required
@provider_required
def edit_provider_profile():
    uid  = session["user_id"]
    prov = query("SELECT * FROM providers WHERE user_id=?", (uid,), one=True)

    if request.method == "POST":
        biz_name  = request.form.get("business_name",  "").strip()
        category  = request.form.get("category",       "wedding").strip()
        location  = request.form.get("location",       "").strip()
        desc      = request.form.get("description",    "").strip()
        price     = float(request.form.get("price_per_day", 0))
        exp       = int(request.form.get("experience_years", 0))
        team      = int(request.form.get("team_size", 1))
        services  = request.form.get("services_offered", "").strip()
        available = 1 if request.form.get("is_available") else 0

        # Handle image upload
        portfolio_img = prov["portfolio_img"] if prov else ""
        img_file = request.files.get("portfolio_img")
        if img_file and img_file.filename and allowed_file(img_file.filename):
            ts       = datetime.now().strftime("%Y%m%d%H%M%S")
            filename = f"{ts}_{secure_filename(img_file.filename)}"
            img_file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            portfolio_img = url_for("static", filename=f"images/uploads/{filename}")

        if prov:
            execute(
                """UPDATE providers SET business_name=?,category=?,location=?,description=?,
                   price_per_day=?,experience_years=?,team_size=?,services_offered=?,
                   is_available=?,portfolio_img=? WHERE user_id=?""",
                (biz_name, category, location, desc, price, exp, team,
                 services, available, portfolio_img, uid)
            )
        else:
            execute(
                """INSERT INTO providers
                   (user_id,business_name,category,location,description,
                    price_per_day,experience_years,team_size,services_offered,
                    is_available,portfolio_img)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (uid, biz_name, category, location, desc, price, exp, team,
                 services, available, portfolio_img)
            )
        flash("Profile updated successfully! ✅", "success")
        return redirect(url_for("provider_dashboard"))

    return render_template("dashboard/edit_profile.html",
                           provider=dict(prov) if prov else {})


# ─────────────────────────────────────────────────────────────────────────────
# MESSAGING
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/messages")
@login_required
def messages():
    uid = session["user_id"]
    # Get all conversation partners
    convs = rows_to_dicts(query("""
        SELECT DISTINCT u.id, u.name, u.avatar, u.role,
               (SELECT m2.content FROM messages m2
                WHERE (m2.sender_id=u.id AND m2.receiver_id=?)
                   OR (m2.sender_id=? AND m2.receiver_id=u.id)
                ORDER BY m2.created_at DESC LIMIT 1) AS last_msg,
               (SELECT COUNT(*) FROM messages m3
                WHERE m3.sender_id=u.id AND m3.receiver_id=? AND m3.is_read=0) AS unread
        FROM messages m
        JOIN users u ON (u.id = CASE WHEN m.sender_id=? THEN m.receiver_id ELSE m.sender_id END)
        WHERE m.sender_id=? OR m.receiver_id=?
    """, (uid, uid, uid, uid, uid, uid)))

    return render_template("messages.html", conversations=convs)


@app.route("/messages/<int:other_id>", methods=["GET", "POST"])
@login_required
def chat(other_id):
    uid   = session["user_id"]
    other = query("SELECT * FROM users WHERE id=?", (other_id,), one=True)
    if not other:
        flash("User not found.", "danger")
        return redirect(url_for("messages"))

    if request.method == "POST":
        content = request.form.get("content", "").strip()
        if content:
            execute(
                "INSERT INTO messages (sender_id,receiver_id,content) VALUES (?,?,?)",
                (uid, other_id, content)
            )

    # Mark as read
    execute(
        "UPDATE messages SET is_read=1 WHERE sender_id=? AND receiver_id=?",
        (other_id, uid)
    )

    msgs = rows_to_dicts(query("""
        SELECT m.*, u.name AS sender_name
        FROM messages m JOIN users u ON u.id = m.sender_id
        WHERE (m.sender_id=? AND m.receiver_id=?)
           OR (m.sender_id=? AND m.receiver_id=?)
        ORDER BY m.created_at ASC
    """, (uid, other_id, other_id, uid)))

    return render_template("chat.html", messages=msgs, other=dict(other))


# ─────────────────────────────────────────────────────────────────────────────
# NOTIFICATIONS
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/notifications/mark-read", methods=["POST"])
@login_required
def mark_notifications_read():
    execute(
        "UPDATE notifications SET is_read=1 WHERE user_id=?",
        (session["user_id"],)
    )
    return jsonify({"status": "ok"})


# ─────────────────────────────────────────────────────────────────────────────
# ADMIN ROUTES
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/admin/dashboard")
@login_required
@admin_required
def admin_dashboard():
    stats = {
        "users":     query("SELECT COUNT(*) as c FROM users WHERE role='user'", one=True)["c"],
        "providers": query("SELECT COUNT(*) as c FROM providers", one=True)["c"],
        "bookings":  query("SELECT COUNT(*) as c FROM bookings", one=True)["c"],
        "revenue":   query(
            "SELECT COALESCE(SUM(total_price),0) as s FROM bookings WHERE payment_status='paid'",
            one=True)["s"],
        "pending":   query("SELECT COUNT(*) as c FROM bookings WHERE status='pending'", one=True)["c"],
        "completed": query("SELECT COUNT(*) as c FROM bookings WHERE status='completed'", one=True)["c"],
    }

    recent_bookings = rows_to_dicts(query("""
        SELECT b.*, u.name AS client_name, p.business_name
        FROM bookings b JOIN users u ON u.id=b.user_id
        JOIN providers p ON p.id=b.provider_id
        ORDER BY b.created_at DESC LIMIT 10
    """))

    all_users = rows_to_dicts(query(
        "SELECT * FROM users WHERE role='user' ORDER BY created_at DESC LIMIT 20"
    ))
    all_providers = rows_to_dicts(query(
        "SELECT p.*, u.name, u.email FROM providers p JOIN users u ON u.id=p.user_id ORDER BY p.rating DESC"
    ))

    return render_template("dashboard/admin_dashboard.html",
                           stats=stats,
                           recent_bookings=recent_bookings,
                           all_users=all_users,
                           all_providers=all_providers)


@app.route("/admin/user/<int:uid>/toggle", methods=["POST"])
@login_required
@admin_required
def toggle_user(uid):
    user = query("SELECT is_active FROM users WHERE id=?", (uid,), one=True)
    if user:
        execute("UPDATE users SET is_active=? WHERE id=?",
                (0 if user["is_active"] else 1, uid))
        flash("User status updated.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/provider/<int:pid>/toggle", methods=["POST"])
@login_required
@admin_required
def toggle_provider(pid):
    prov = query("SELECT is_available FROM providers WHERE id=?", (pid,), one=True)
    if prov:
        execute("UPDATE providers SET is_available=? WHERE id=?",
                (0 if prov["is_available"] else 1, pid))
        flash("Provider availability updated.", "success")
    return redirect(url_for("admin_dashboard"))


# ─────────────────────────────────────────────────────────────────────────────
# REST API ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/providers")
def api_providers():
    """GET all active providers as JSON."""
    category = request.args.get("category", "")
    location = request.args.get("location", "")
    sql  = "SELECT p.*, u.name FROM providers p JOIN users u ON u.id=p.user_id WHERE p.is_available=1"
    args = []
    if category:
        sql += " AND p.category=?"; args.append(category)
    if location:
        sql += " AND p.location LIKE ?"; args.append(f"%{location}%")
    sql += " ORDER BY p.rating DESC LIMIT 50"
    return jsonify(rows_to_dicts(query(sql, args)))


@app.route("/api/bookings/<int:bid>")
@login_required
def api_booking(bid):
    """GET booking details as JSON."""
    uid = session["user_id"]
    b = query("SELECT * FROM bookings WHERE id=? AND user_id=?", (bid, uid), one=True)
    if not b:
        return jsonify({"error": "Not found"}), 404
    return jsonify(dict(b))


@app.route("/api/notifications/count")
@login_required
def api_notif_count():
    return jsonify({"count": get_unread_notifications(session["user_id"])})


# ─────────────────────────────────────────────────────────────────────────────
# STARTUP
# ─────────────────────────────────────────────────────────────────────────────
with app.app_context():
    init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
