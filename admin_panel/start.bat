@echo off
cd /d %~dp0
if not exist .venv ( python -m venv .venv )
call .venv\Scripts\activate.bat
pip install -r requirements.txt
if not exist .env ( copy .env.example .env & echo [!] .env fayli yaratildi - SECRET_KEY va parolni ozgartiring! )
python -m alembic upgrade head
python run.py