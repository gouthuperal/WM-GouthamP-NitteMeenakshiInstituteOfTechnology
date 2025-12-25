from sqlalchemy import create_engine, Column, Integer, Float, String, DateTime, Boolean, JSON, func
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from datetime import datetime, timedelta
import pandas as pd
import random

class Base(DeclarativeBase):
    pass

class Bin(Base):
    __tablename__ = 'bins'
    
    bin_id = Column(String(50), primary_key=True)
    zone = Column(String(50), nullable=False, index=True)
    location_lat = Column(Float, nullable=False)
    location_lon = Column(Float, nullable=False)
    bin_height = Column(Float, default=100.0)
    installation_date = Column(DateTime, default=datetime.utcnow)
    status = Column(String(20), default='active')
    last_maintenance = Column(DateTime)
    extra_info = Column(JSON)


class SensorReading(Base):
    __tablename__ = 'sensor_readings'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    bin_id = Column(String(50), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    fill_level = Column(Float, nullable=False)
    temperature = Column(Float)
    battery_level = Column(Float)
    signal_strength = Column(Float)
    gas_level = Column(Float)
    humidity = Column(Float)
    alert_type = Column(String(50))


class Collection(Base):
    __tablename__ = 'collections'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    collection_date = Column(DateTime, nullable=False, default=datetime.utcnow)
    route_id = Column(String(50))
    bin_id = Column(String(50), nullable=False)
    truck_id = Column(String(50))
    collector_id = Column(String(50))
    fill_level_before = Column(Float)
    weight_collected = Column(Float)
    duration = Column(Integer)
    notes = Column(String(500))


class Route(Base):
    __tablename__ = 'routes'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    route_id = Column(String(50), unique=True, nullable=False)
    date = Column(DateTime, nullable=False)
    truck_id = Column(String(50))
    total_distance = Column(Float)
    estimated_time = Column(Integer)
    actual_time = Column(Integer)
    bins_collected = Column(JSON)
    status = Column(String(20))
    route_coordinates = Column(JSON)


class Alert(Base):
    __tablename__ = 'alerts'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)
    bin_id = Column(String(50), nullable=False)
    alert_type = Column(String(50), nullable=False)
    severity = Column(String(20))
    message = Column(String(500))
    acknowledged = Column(Boolean, default=False)
    acknowledged_by = Column(String(50))
    resolved = Column(Boolean, default=False)


class DatabaseHandler:
    def __init__(self, connection_string=None):
        if connection_string is None:
            connection_string = "postgresql://postgres:postgres@localhost:5432/smart_waste"
        
        self.engine = create_engine(connection_string)
        Base.metadata.create_all(self.engine)
        
        Session = sessionmaker(bind=self.engine)
        self.session = Session()
        self._setup_timescale()

    def _setup_timescale(self):
        try:
            with self.engine.connect() as conn:
                conn.execute("CREATE EXTENSION IF NOT EXISTS timescaledb;")
                conn.execute("SELECT create_hypertable('sensor_readings', 'timestamp', if_not_exists => TRUE);")
                print("TimescaleDB setup completed")
        except Exception as e:
            print(f"TimescaleDB setup skipped: {e}")

    def add_bin(self, bin_id, zone, lat, lon, **kwargs):
        bin_obj = Bin(bin_id=bin_id, zone=zone, location_lat=lat, location_lon=lon, **kwargs)
        self.session.add(bin_obj)
        self.session.commit()
        return bin_obj

    def add_sensor_reading(self, bin_id, fill_level, **kwargs):
        reading = SensorReading(bin_id=bin_id, fill_level=fill_level, **kwargs)
        self.session.add(reading)
        self.session.commit()
        self._check_alerts(bin_id, fill_level, kwargs.get('battery_level'))
        return reading

    def get_current_status(self):
        subquery = self.session.query(
            SensorReading.bin_id,
            func.max(SensorReading.timestamp).label('max_ts')
        ).group_by(SensorReading.bin_id).subquery()
        
        return self.session.query(SensorReading).join(
            subquery, (SensorReading.bin_id == subquery.c.bin_id) & 
                      (SensorReading.timestamp == subquery.c.max_ts)
        ).all()

    def _check_alerts(self, bin_id, fill_level, battery_level):
        if fill_level >= 85:
            self.create_alert(bin_id, 'critical_full', 'critical', f'Bin {bin_id} is {fill_level}% full')
        if battery_level and battery_level < 20:
            self.create_alert(bin_id, 'low_battery', 'medium', f'Bin {bin_id} battery low')

    def create_alert(self, bin_id, alert_type, severity, message):
        existing = self.session.query(Alert).filter_by(bin_id=bin_id, alert_type=alert_type, resolved=False).first()
        if existing: return existing
        alert = Alert(bin_id=bin_id, alert_type=alert_type, severity=severity, message=message)
        self.session.add(alert)
        self.session.commit()
        return alert

    def get_active_alerts(self):
        return self.session.query(Alert).filter_by(resolved=False).order_by(Alert.timestamp.desc()).all()

    def close(self):
        self.session.close()

if __name__ == "__main__":
    try:
        db = DatabaseHandler()
        test_id = f"BIN_{random.randint(100, 999)}"
        db.add_bin(test_id, "Zone_A", 17.44, 78.39)
        db.add_sensor_reading(test_id, fill_level=88.5, battery_level=15.0)
        alerts = db.get_active_alerts()
        print(f"Active Alerts in DB: {len(alerts)}")
        db.close()
    except Exception as e:
        print(f"Error: {e}")