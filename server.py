from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import psycopg2
import json
import os
from datetime import datetime

app = FastAPI()

# Allow ANY frontend URL to talk to this backend
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# This gets the URL from the cloud server automatically!
DATABASE_URL = os.getenv("DATABASE_URL")

def get_db_connection():
    return psycopg2.connect(DATABASE_URL)

def init_db():
    # Only try to init if we have a database URL (prevents crashing if not set up yet)
    if not DATABASE_URL: return 
    
    conn = get_db_connection()
    cursor = conn.cursor()
    # PostgreSQL uses SERIAL instead of AUTOINCREMENT
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS history (
            id SERIAL PRIMARY KEY,
            timestamp TEXT,
            items JSONB,
            total REAL
        )
    ''')
    conn.commit()
    cursor.close()
    conn.close()

class Order(BaseModel):
    items: list
    total: float

@app.on_event("startup")
def startup_event():
    init_db()

@app.post("/checkout")
def save_order(order: Order):
    conn = get_db_connection()
    cursor = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # PostgreSQL uses %s instead of ? for variables
    cursor.execute('INSERT INTO history (timestamp, items, total) VALUES (%s, %s, %s)', 
                  (timestamp, json.dumps(order.items), order.total))
    conn.commit()
    cursor.close()
    conn.close()
    return {"status": "success", "timestamp": timestamp}

@app.get("/history")
def get_history():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT timestamp, items, total FROM history ORDER BY id DESC')
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return [{"date": row[0], "items": row[1], "total": row[2]} for row in rows]