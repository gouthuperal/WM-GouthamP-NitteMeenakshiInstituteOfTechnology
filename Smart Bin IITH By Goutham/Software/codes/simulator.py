import paho.mqtt.client as mqtt
import json
import time
import random
from datetime import datetime
import numpy as np

class BinSimulator:
    def __init__(self, broker="localhost", port=1883):
        self.client = mqtt.Client()
        self.broker = broker
        self.port = port
        self.bins = self.initialize_bins()
        
    def initialize_bins(self, n=50):
        zones = ['MG_Residential', 'KH_Commercial', 'GC_Industrial', 'HT_Public']
        bins = []
        
        for i in range(n):
            zone = random.choice(zones)
            bin_data = {
                'bin_id': f'{zone[:2]}_{i:03d}',
                'location': {
                    'lat': 17.4485 + random.uniform(-0.05, 0.05),
                    'lon': 78.3908 + random.uniform(-0.05, 0.05)
                },
                'fill_level': random.randint(20, 60),
                'battery': random.randint(70, 100),
                'temperature': random.randint(25, 35),
                'zone': zone,
                'bin_height': 100,
                'status': 'active',
                'fill_rate': random.uniform(1, 3)
            }
            bins.append(bin_data)
        
        return bins
    
    def connect(self):
        try:
            self.client.connect(self.broker, self.port, 60)
            print(f"Connected to MQTT broker at {self.broker}:{self.port}")
            return True
        except Exception as e:
            print(f"Connection failed: {e}")
            return False
    
    def simulate_sensor_reading(self, bin_data):
        bin_data['fill_level'] += random.uniform(0, 0.5)
        bin_data['fill_level'] = min(bin_data['fill_level'], 100)
        
        bin_data['battery'] -= random.uniform(0, 0.1)
        bin_data['battery'] = max(bin_data['battery'], 0)
        
        bin_data['temperature'] += random.uniform(-1, 1)
        bin_data['temperature'] = max(25, min(45, bin_data['temperature']))
        
        fill_noise = random.uniform(-2, 2)
        
        payload = {
            'bin_id': bin_data['bin_id'],
            'location': bin_data['location'],
            'fill_level': round(bin_data['fill_level'] + fill_noise, 2),
            'temperature': round(bin_data['temperature'], 1),
            'battery': round(bin_data['battery'], 1),
            'zone': bin_data['zone'],
            'timestamp': datetime.now().isoformat(),
            'status': bin_data['status']
        }
        
        if bin_data['fill_level'] < 10:
            payload['alert'] = 'possible_sensor_fault'
        elif bin_data['fill_level'] >= 85:
            payload['alert'] = 'critical_full'
        elif bin_data['battery'] < 20:
            payload['alert'] = 'low_battery'
        
        return payload
    
    def publish_data(self):
        for bin_data in self.bins:
            payload = self.simulate_sensor_reading(bin_data)
            topic = f"smartcity/waste/bins/{bin_data['zone']}/{bin_data['bin_id']}"
            
            self.client.publish(topic, json.dumps(payload))
            print(f"Published: {bin_data['bin_id']} - Fill: {payload['fill_level']:.1f}%")
    
    def run(self, interval=30):
        if not self.connect():
            return
        
        print(f"Starting simulation with {len(self.bins)} bins")
        print(f"Publishing every {interval} seconds")
        
        try:
            while True:
                self.publish_data()
                time.sleep(interval)
        except KeyboardInterrupt:
            print("Simulation stopped")
            self.client.disconnect()

if __name__ == "__main__":
    MQTT_BROKER = "broker.hivemq.com"
    MQTT_PORT = 1883
    UPDATE_INTERVAL = 30
    
    simulator = BinSimulator(broker=MQTT_BROKER, port=MQTT_PORT)
    simulator.run(interval=UPDATE_INTERVAL)