import paho.mqtt.client as mqtt
import time
import json
import random

# MQTT Settings
MQTT_BROKER = "127.0.0.1"  # Localhost since Mosquitto is on the same Ubuntu machine
MQTT_PORT = 1883
MQTT_TOPIC = "healthcare/vitals"
CLIENT_ID = f'simulator-{random.randint(0, 1000)}'

def connect_mqtt():
    def on_connect(client, userdata, flags, rc):
        if rc == 0:
            print("Connected to MQTT Broker!")
        else:
            print(f"Failed to connect, return code {rc}")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, CLIENT_ID)
    client.on_connect = on_connect
    client.connect(MQTT_BROKER, MQTT_PORT)
    return client

def publish_data(client):
    # Simulate realistic health data
    heart_rate = random.randint(65, 100)
    spo2 = random.randint(95, 100)
    temp_c = round(random.uniform(36.5, 37.5), 2)

    # Introduce a critical anomaly occasionally for testing alerts
    if random.random() < 0.1: # 10% chance of a low SpO2 event
        spo2 = random.randint(85, 92)
        print("--- CRITICAL ANOMALY SIMULATED ---")

    data = {
        "timestamp": time.time(),
        "heart_rate": heart_rate,
        "spo2": spo2,
        "temperature_c": temp_c,
        "patient_id": "PT001"
    }

    msg = json.dumps(data)
    result = client.publish(MQTT_TOPIC, msg)

    # Check if publishing was successful
    status = result[0]
    if status == 0:
        print(f"Sent: Heart Rate={heart_rate}, SpO2={spo2}% | to topic {MQTT_TOPIC}")
    else:
        print(f"Failed to send message to topic {MQTT_TOPIC}")

    return spo2

def run():
    client = connect_mqtt()
    client.loop_start()
    while True:
        publish_data(client)
        time.sleep(3) # Send data every 3 seconds

if __name__ == '__main__':
    run()
