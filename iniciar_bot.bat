@echo off
cd /d "%~dp0"
if not exist .venv (
  echo Instalando o bot pela primeira vez...
  python -m venv .venv
  .venv\Scripts\pip install -r requirements.txt
)
if not exist .env (
  copy .env.exemplo .env
  echo.
  echo Abra o arquivo .env, cole o seu BOT_TOKEN e o CANAL_ID, salve e rode de novo.
  notepad .env
  pause
  exit /b
)
.venv\Scripts\python bot.py
pause
