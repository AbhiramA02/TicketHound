How to run this phase: <br>
cd services/api <br>
python3 -m venv .venv <br>
source  .venv/bin/activate  <br>
pip install -r requirements.txt  <br>
uvicorn app.main:app --reload --host 127.0.0.1  --port 8000  <br>