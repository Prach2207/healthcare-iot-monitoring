import paho.mqtt.client as mqtt
import json
import sqlite3
import time

# --- MQTT and System Settings ---
MQTT_BROKER = "127.0.0.1"
MQTT_PORT = 1883
MQTT_TOPIC = "healthcare/vitals"

# --- Alert Thresholds ---
SPO2_CRITICAL_THRESHOLD = 93
HR_HIGH_THRESHOLD = 100
HR_LOW_THRESHOLD = 50

# --- Database Setup ---
DB_NAME = 'health_data.db'

def init_db():
    """Ensures the database table exists."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vitals (
            id INTEGER PRIMARY KEY,
            timestamp REAL,
            patient_id TEXT,
            heart_rate INTEGER,
            spo2 INTEGER,
            temperature_c REAL
        )
    ''')
    conn.commit()
    conn.close()

def log_data(data):
    """Logs incoming vital signs data to the SQLite database."""
    # Note: isolation_level=None was the fix we implemented later for autocommit
    conn = sqlite3.connect(DB_NAME, isolation_level=None) 
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO vitals (timestamp, patient_id, heart_rate, spo2, temperature_c)
        VALUES (?, ?, ?, ?, ?)
    ''', (
        data['timestamp'], 
        data['patient_id'], 
        data['heart_rate'], 
        data['spo2'], 
        data['temperature_c']
    ))
    conn.commit()
    conn.close()

def check_for_alerts(data):
    """Analyzes data against thresholds and prints alerts to the console."""
    hr = data['heart_rate']
    spo2 = data['spo2']
    temp = data['temperature_c']
    patient_id = data['patient_id']
    
    alert_message = ""
    
    if spo2 < SPO2_CRITICAL_THRESHOLD:
        alert_message += f"**CRITICAL ALERT: Low SpO2 ({spo2}%)!** "
    if hr > HR_HIGH_THRESHOLD:
        alert_message += f"**ALERT: High Heart Rate ({hr} BPM)!** "
    elif hr < HR_LOW_THRESHOLD:
        alert_message += f"**ALERT: Low Heart Rate ({hr} BPM)!** "
    
    if alert_message:
        print("\n" + "="*50)
        print(f"!!! EMERGENCY FOR PATIENT {patient_id} !!!")
        print(alert_message)
        print(f"Current Vitals: HR={hr}, SpO2={spo2}%, Temp={temp}°C")
        print("="*50 + "\n")
        # In this original version, there is no email or lifecycle logic here

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Monitoring Server Connected to MQTT Broker!")
        client.subscribe(MQTT_TOPIC)
    else:
        print(f"Connection failed with code {rc}")

def on_message(client, userdata, msg):
    try:
        # Decode, parse, and monitor the incoming message
        payload = msg.payload.decode()
        data = json.loads(payload)
        
        # Print status to the console
        current_time = time.strftime('%H:%M:%S', time.localtime(data['timestamp']))
        print(f"[{current_time}] Received Data: Patient {data['patient_id']} | HR: {data['heart_rate']} | SpO2: {data['spo2']}%")
        
        # Perform core functions
        log_data(data)
        check_for_alerts(data)

    except Exception as e:
        print(f"Error processing message: {e}")
        
def run():
    init_db() # Ensure the database table exists
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    client.loop_forever() # Keep the subscriber running indefinitely

if __name__ == '__main__':
    print("Starting Real-Time Healthcare IoT Monitoring Server...")
    run()
