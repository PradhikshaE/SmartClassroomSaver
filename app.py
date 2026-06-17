import os
import time
import json
from datetime import datetime
from flask import Flask, render_template, jsonify, request, Response
import database
from simulator import IoTClassroomSimulator

app = Flask(__name__)

# Initialize database
database.init_db()

# Start simulator thread
# Ensure it only starts once if Flask runs in debug mode with auto-reloader
simulator_instance = None
if not app.debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
    simulator_instance = IoTClassroomSimulator()
    simulator_instance.start()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/components')
def components():
    return render_template('components.html')

@app.route('/process')
def process():
    return render_template('process.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/api/telemetry')
def api_telemetry():
    latest = database.get_latest_data()
    
    # Query today's energy metrics
    conn = database.get_db_connection()
    today_str = datetime.now().strftime('%Y-%m-%d')
    row = conn.execute('SELECT * FROM daily_stats WHERE date = ?', (today_str,)).fetchone()
    conn.close()
    
    stats = {
        'energy_consumed_kwh': round(row['energy_consumed_kwh'], 4) if row else 0.0,
        'energy_saved_kwh': round(row['energy_saved_kwh'], 4) if row else 0.0,
        'motion_duration_seconds': row['motion_duration_seconds'] if row else 0
    }
    
    # If simulator_instance is not running (e.g. running unit tests without thread)
    if simulator_instance:
        time_since_motion = round(time.time() - simulator_instance.last_motion_time, 1)
        timeout = simulator_instance.motion_timeout
        temp_threshold = simulator_instance.temp_threshold
    else:
        time_since_motion = 999.0
        timeout = 10
        temp_threshold = 25.0
        
    return jsonify({
        'sensor': latest,
        'stats': stats,
        'simulator_config': {
            'motion_timeout': timeout,
            'temp_threshold': temp_threshold,
            'time_since_motion': time_since_motion
        }
    })

@app.route('/api/logs')
def api_logs():
    limit = request.args.get('limit', 15, type=int)
    logs = database.get_recent_logs(limit)
    return jsonify(logs)

@app.route('/api/history')
def api_history():
    stats = database.get_daily_stats(limit=7)
    return jsonify(stats)

@app.route('/api/simulate', methods=['POST'])
def api_simulate():
    if not simulator_instance:
        return jsonify({'status': 'error', 'message': 'Simulator not active'}), 503
        
    data = request.json or {}
    action = data.get('action')
    
    if action == 'trigger_motion':
        duration = data.get('duration', 15)
        simulator_instance.trigger_motion(duration)
        return jsonify({'status': 'success', 'message': f'Motion triggered for {duration}s'})
        
    elif action == 'set_temp':
        temp = data.get('temperature')
        if temp is not None:
            simulator_instance.adjust_temperature(temp)
            return jsonify({'status': 'success', 'message': f'Temperature set to {temp}'})
        
    elif action == 'set_timeout':
        timeout = data.get('timeout')
        if timeout is not None:
            simulator_instance.set_timeout(timeout)
            return jsonify({'status': 'success', 'message': f'Timeout set to {timeout}s'})
            
    elif action == 'toggle_auto':
        simulator_instance.auto_mode = not simulator_instance.auto_mode
        return jsonify({'status': 'success', 'auto_mode': simulator_instance.auto_mode})
        
    return jsonify({'status': 'error', 'message': 'Invalid action'}), 400

@app.route('/api/stream')
def api_stream():
    """Server-Sent Events endpoint for real-time streaming updates."""
    def event_generator():
        while True:
            # Generate the telemetry structure
            latest = database.get_latest_data()
            conn = database.get_db_connection()
            today_str = datetime.now().strftime('%Y-%m-%d')
            row = conn.execute('SELECT * FROM daily_stats WHERE date = ?', (today_str,)).fetchone()
            conn.close()
            
            stats = {
                'energy_consumed_kwh': round(row['energy_consumed_kwh'], 4) if row else 0.0,
                'energy_saved_kwh': round(row['energy_saved_kwh'], 4) if row else 0.0,
                'motion_duration_seconds': row['motion_duration_seconds'] if row else 0
            }
            
            if simulator_instance:
                time_since_motion = round(time.time() - simulator_instance.last_motion_time, 1)
                timeout = simulator_instance.motion_timeout
                temp_threshold = simulator_instance.temp_threshold
                auto_mode = simulator_instance.auto_mode
            else:
                time_since_motion = 999.0
                timeout = 10
                temp_threshold = 25.0
                auto_mode = True
                
            payload = {
                'sensor': latest,
                'stats': stats,
                'simulator_config': {
                    'motion_timeout': timeout,
                    'temp_threshold': temp_threshold,
                    'time_since_motion': time_since_motion,
                    'auto_mode': auto_mode
                }
            }
            
            yield f"data: {json.dumps(payload)}\n\n"
            time.sleep(1.0)
            
    return Response(event_generator(), mimetype='text/event-stream')

if __name__ == '__main__':
    app.run(debug=True, port=5000)
