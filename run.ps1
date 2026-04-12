# Run script for Placement Portal Application

Write-Host "Starting application modules in separate windows..." -ForegroundColor Cyan

# Start Flask Backend in new window
cd backend
Start-Process cmd -ArgumentList "/k .\venv\Scripts\activate.bat & python app.py"

# Start Celery Worker in new window
Start-Process cmd -ArgumentList "/k .\venv\Scripts\activate.bat & python -m celery -A tasks.celery worker --loglevel=info -P eventlet"

# Start Celery Beat Scheduler in new window
Start-Process cmd -ArgumentList "/k .\venv\Scripts\activate.bat & python -m celery -A tasks.celery beat --loglevel=info"

# Start Frontend Dev Server in new window
cd ..\frontend
Start-Process cmd -ArgumentList "/k npm run dev"

Write-Host "All processes have been launched in separate terminal windows." -ForegroundColor Green
Write-Host "You can view the frontend at http://localhost:5173" -ForegroundColor Green
Write-Host "You can view the backend at http://localhost:5002" -ForegroundColor Green
