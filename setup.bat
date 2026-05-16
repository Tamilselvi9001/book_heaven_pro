@echo off
echo ========================================
echo   BookHaven - Django Setup Script
echo ========================================
echo.
echo [1/4] Installing requirements...
pip install -r requirements.txt
echo.
echo [2/4] Running migrations...
python manage.py migrate
echo.
echo [3/4] Loading sample data...
python manage.py shell -c "
from django.contrib.auth.models import User
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@bookhaven.com', 'admin123')
    print('Superuser created: admin / admin123')
else:
    print('Admin already exists')
"
echo.
echo [4/4] Starting server...
echo.
echo ========================================
echo   Open: http://127.0.0.1:8000/
echo   Admin: http://127.0.0.1:8000/admin/
echo   Login: admin / admin123
echo ========================================
echo.
python manage.py runserver
