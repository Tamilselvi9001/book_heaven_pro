# 📚 BookHaven — Online Book Store (Django)

A full-stack web application with AI-powered book summaries using Google Gemini.

## 🚀 Quick Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run migrations
python manage.py makemigrations
python manage.py migrate

# 3. Create superuser (admin)
python manage.py createsuperuser

# 4. Load sample data (optional)
python manage.py loaddata sample_data.json

# 5. Run server
python manage.py runserver
```

## 🔑 Gemini AI Setup
In `bookstore/settings.py`, replace:
```python
GEMINI_API_KEY = 'YOUR_GEMINI_API_KEY_HERE'
```
Get your free API key at: https://aistudio.google.com/

## 🌐 URLs
- Home: http://127.0.0.1:8000/
- Admin Panel: http://127.0.0.1:8000/admin/
- All Books: http://127.0.0.1:8000/books/

## 📋 Features
- ✅ Admin Panel (add/edit/delete books, categories)
- ✅ Book categories with filter
- ✅ Best Sellers & New Arrivals sections
- ✅ Audiobooks section
- ✅ AI Book Summary (Google Gemini API)
- ✅ Add to Cart & Cart Management
- ✅ Dummy Checkout with Order Confirmation
- ✅ Newsletter Subscriber System
- ✅ Professional Responsive UI (Bootstrap 5)

## 🛠 Tech Stack
- Backend: Python 3.x + Django 4.2
- Frontend: HTML5, CSS3, Bootstrap 5, Font Awesome
- Database: SQLite (Django ORM)
- AI: Google Gemini API

## 🖼️ Book Cover Images

### Option A — Auto-fetch Real Covers (Internet required)
```bash
python manage.py fetch_covers
```
This automatically downloads real book covers from Open Library API (free, no key needed).

### Option B — Manual Upload
Go to Admin Panel → Books → Select a book → Upload cover image.

> **Note:** The project already includes beautiful generated covers for all 12 sample books. Run `fetch_covers` to replace them with real ones.
