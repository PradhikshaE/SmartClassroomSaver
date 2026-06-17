import sqlite3
import os
from datetime import datetime, timedelta

DB_PATH = 'classroom_energy.db'

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create sensor logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sensor_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            temperature REAL,
            humidity REAL,
            motion_detected INTEGER,
            light_status INTEGER,
            fan_status INTEGER
        )
    ''')
    
    # Create daily statistics table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS daily_stats (
            date TEXT PRIMARY KEY,
            energy_consumed_kwh REAL,
            energy_saved_kwh REAL,
            motion_duration_seconds INTEGER
        )
    ''''')
    
    conn.commit()
    
    # Pre-populate 7 days of historical stats if empty
    cursor.execute('SELECT COUNT(*) FROM daily_stats')
    if cursor.fetchone()[0] == 0:
        today = datetime.now().date()
        # Seed realistic values for the past week
        seed_data = [
            (today - timedelta(days=6), 4.5, 3.2, 14400),
            (today - timedelta(days=5), 4.1, 3.6, 12600),
            (today - timedelta(days=4), 5.2, 2.5, 18000),
            (today - timedelta(days=3), 3.8, 3.9, 10800),
            (today - timedelta(days=2), 4.8, 2.9, 16200),
            (today - timedelta(days=1), 2.9, 4.8, 9000),
            (today, 0.0, 0.0, 0) # Today starts empty
        ]
        
        for date, consumed, saved, seconds in seed_data:
            cursor.execute('''
                INSERT OR IGNORE INTO daily_stats (date, energy_consumed_kwh, energy_saved_kwh, motion_duration_seconds)
                VALUES (?, ?, ?, ?)
            ''', (date.strftime('%Y-%m-%d'), consumed, saved, seconds))
            
        # Seed initial sensor log if empty
        cursor.execute('SELECT COUNT(*) FROM sensor_logs')
        if cursor.fetchone()[0] == 0:
            cursor.execute('''
                INSERT INTO sensor_logs (temperature, humidity, motion_detected, light_status, fan_status)
                VALUES (?, ?, ?, ?, ?)
            ''', (24.5, 55.0, 0, 0, 0))
            
        conn.commit()
    
    conn.close()

def log_sensor_data(temperature, humidity, motion_detected, light_status, fan_status):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO sensor_logs (temperature, humidity, motion_detected, light_status, fan_status)
        VALUES (?, ?, ?, ?, ?)
    ''', (temperature, humidity, motion_detected, light_status, fan_status))
    conn.commit()
    conn.close()

def get_latest_data():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM sensor_logs 
        ORDER BY timestamp DESC 
        LIMIT 1
    ''')
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def get_recent_logs(limit=20):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM sensor_logs 
        ORDER BY timestamp DESC 
        LIMIT ?
    ''', (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def update_daily_energy(consumed_kwh_delta, saved_kwh_delta, motion_seconds_delta):
    conn = get_db_connection()
    cursor = conn.cursor()
    today_str = datetime.now().strftime('%Y-%m-%d')
    
    # Check if record for today exists
    cursor.execute('SELECT * FROM daily_stats WHERE date = ?', (today_str,))
    row = cursor.fetchone()
    
    if row:
        cursor.execute('''
            UPDATE daily_stats 
            SET energy_consumed_kwh = energy_consumed_kwh + ?,
                energy_saved_kwh = energy_saved_kwh + ?,
                motion_duration_seconds = motion_duration_seconds + ?
            WHERE date = ?
        ''', (consumed_kwh_delta, saved_kwh_delta, motion_seconds_delta, today_str))
    else:
        cursor.execute('''
            INSERT INTO daily_stats (date, energy_consumed_kwh, energy_saved_kwh, motion_duration_seconds)
            VALUES (?, ?, ?, ?)
        ''', (today_str, consumed_kwh_delta, saved_kwh_delta, motion_seconds_delta))
        
    conn.commit()
    conn.close()

def get_daily_stats(limit=7):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM daily_stats 
        ORDER BY date DESC 
        LIMIT ?
    ''', (limit,))
    rows = cursor.fetchall()
    conn.close()
    # Return in chronological order for chart display
    return [dict(row) for row in reversed(rows)]
