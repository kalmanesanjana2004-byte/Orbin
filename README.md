# 🎉 Orbin – Event Management Platform

> A full-stack Python Flask web application for discovering, booking and managing event professionals.

---

## 📁 Project Structure

```
Orbin/
├── app.py                    ← Main Flask application (routes, models, DB)
├── requirements.txt          ← Python dependencies
├── Orbin.db                 ← SQLite database (auto-created on first run)
├── static/
│   ├── css/
│   │   └── style.css         ← Complete stylesheet
│   ├── js/
│   │   └── main.js           ← Frontend JavaScript
│   └── images/
│       └── uploads/          ← Uploaded provider images
└── templates/
    ├── base.html             ← Shared navbar/footer layout
    ├── index.html            ← Home page
    ├── search.html           ← Search & filter providers
    ├── provider_profile.html ← Public provider profile
    ├── login.html            ← Login page
    ├── signup.html           ← Registration page
    ├── messages.html         ← Conversations list
    ├── chat.html             ← Individual chat
    ├── review.html           ← Write a review
    ├── user_profile.html     ← Edit user profile
    ├── booking/
    │   ├── book.html         ← Booking form
    │   ├── payment.html      ← Payment page
    │   └── confirmation.html ← Booking confirmation
    └── dashboard/
        ├── user_dashboard.html     ← Client dashboard
        ├── provider_dashboard.html ← Provider dashboard
        ├── admin_dashboard.html    ← Admin dashboard
        └── edit_profile.html       ← Provider profile editor
```

---

## 🚀 How to Run in VS Code

### Step 1 — Prerequisites
Make sure you have Python 3.8+ installed.
```bash
python --version
```

### Step 2 — Open in VS Code
```bash
# Clone or extract the project folder
cd Orbin
code .
```

### Step 3 — Create a Virtual Environment
```bash
# Open VS Code terminal (Ctrl + `)
python -m venv venv

# Activate it:
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### Step 4 — Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 5 — Run the Application
```bash
python app.py
```

Open your browser at **http://localhost:5000**

> The database is created automatically on first run with 8 sample providers, 3 users, and sample bookings.

---

## 👤 Demo Accounts

| Role     | Email                  | Password      |
|----------|------------------------|---------------|
| Admin    | admin@Orbin.com       | admin123      |
| Provider | priya@Orbin.com       | provider123   |
| Provider | rajesh@Orbin.com      | provider123   |
| User     | alice@gmail.com        | user123       |
| User     | bob@gmail.com          | user123       |

---

## ✨ Features

### For Users (Clients)
- 🔍 Search & filter event managers by category, location, price, rating
- 📋 View detailed provider profiles with reviews
- 📅 Book event managers with full event details
- 💳 Simulated payment (UPI / Card / Net Banking)
- ✅ Booking confirmation with confetti
- ⭐ Write reviews for completed events
- 📬 In-app messaging with providers
- 📊 Dashboard with booking history and notifications

### For Providers (Event Managers)
- 🏢 Create and manage business profile
- 📷 Upload portfolio images
- ✅ Accept / Reject booking requests
- ✅ Mark bookings as completed
- 💰 Revenue tracking dashboard
- 📊 Upcoming events view
- 📬 Chat with clients

### For Admin
- 👥 View and manage all users
- 🏢 View and toggle provider availability
- 📊 Platform-wide statistics
- 📋 All bookings overview

---

## 🗄️ Database Schema

Tables: **users**, **providers**, **bookings**, **reviews**, **messages**, **notifications**

All created automatically by `init_db()` on startup.

---

## 🌐 REST API Endpoints

| Method | URL                        | Description              |
|--------|----------------------------|--------------------------|
| GET    | `/api/providers`           | List active providers    |
| GET    | `/api/bookings/<id>`       | Get booking details      |
| GET    | `/api/notifications/count` | Unread notification count|
| POST   | `/notifications/mark-read` | Mark all notifications read|

---

## ☁️ Deployment on Render (Free)

1. Push project to GitHub
2. Go to [render.com](https://render.com) → New → Web Service
3. Connect your GitHub repo
4. Set:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
   - **Environment Variables:** `SECRET_KEY=your-secret-here`
5. Click Deploy

---

## 🛠️ Tech Stack

| Layer    | Technology          |
|----------|---------------------|
| Backend  | Python 3 + Flask    |
| Database | SQLite (via sqlite3)|
| Frontend | HTML5 + CSS3 + Vanilla JS |
| Auth     | Session + Werkzeug password hashing |
| Styling  | Custom CSS (no Bootstrap) |
| Icons    | Font Awesome 6      |
| Fonts    | Google Fonts – Inter |

---

## 💡 Why Flask over Django?

- **Simpler** — minimal setup, beginner-friendly
- **Flexible** — full control over routing and structure  
- **Lightweight** — no ORM overhead for this project size
- **Fast to learn** — routes are just Python functions with decorators

---

*Built with ❤️ for Orbin*
