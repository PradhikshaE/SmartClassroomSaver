import time
import random
import threading
from datetime import datetime
import database

class IoTClassroomSimulator(threading.Thread):
    def __init__(self):
        super().__init__()
        self.daemon = True
        self.running = False
        
        # State variables
        self.motion_detected = False
        self.temperature = 24.0
        self.humidity = 55.0
        self.light_status = False
        self.fan_status = False
        
        # Configuration
        self.motion_timeout = 10  # Seconds of no motion before turning off devices
        self.temp_threshold = 25.0  # Temperature above which fan turns ON
        
        # Simulation parameters
        self.last_motion_time = time.time() - 30  # Start with no recent motion
        self.auto_mode = True  # If true, randomly simulates students walking in/out
        self.manual_override_until = 0 # Epoch time until manual override expires
        
        # Power ratings in kW
        self.light_power = 0.16  # 4 x 40W bulbs = 160W = 0.16 kW
        self.fan_power = 0.15    # 2 x 75W fans = 150W = 0.15 kW
        
    def run(self):
        self.running = True
        print("[Simulator] IoT Simulator Thread Started.")
        
        # Initialize database tables
        database.init_db()
        
        last_log_time = 0
        last_energy_calc_time = time.time()
        
        while self.running:
            current_time = time.time()
            dt = current_time - last_energy_calc_time
            last_energy_calc_time = current_time
            
            # 1. Update environments automatically if auto_mode and override is inactive
            if self.auto_mode and current_time > self.manual_override_until:
                # Random occupancy simulation (e.g. 10% chance to toggle motion state)
                # When motion is detected, we keep it active for a short block of time.
                if self.motion_detected:
                    if random.random() < 0.05:  # 5% chance of class ending
                        self.motion_detected = False
                else:
                    if random.random() < 0.08:  # 8% chance of student entering
                        self.motion_detected = True
                        self.last_motion_time = current_time
                
                # Temperature fluctuations
                temp_change = random.uniform(-0.1, 0.1)
                self.temperature = max(20.0, min(35.0, self.temperature + temp_change))
                
                # Humidity fluctuations
                hum_change = random.uniform(-0.5, 0.5)
                self.humidity = max(40.0, min(80.0, self.humidity + hum_change))
            
            # If motion is detected, update the last seen timestamp
            if self.motion_detected:
                # When manual mode overrides motion=True, keep updating last_motion_time
                if current_time <= self.manual_override_until and not self.auto_mode:
                    self.last_motion_time = current_time
                elif self.auto_mode:
                    self.last_motion_time = current_time
            
            # 2. Control Logic
            # Light control: turns ON if motion is detected, OFF if timeout reached
            time_since_motion = current_time - self.last_motion_time
            if time_since_motion <= self.motion_timeout:
                new_light_status = True
            else:
                new_light_status = False
                
            # Fan control: turns ON if motion is detected AND temperature is above threshold
            if time_since_motion <= self.motion_timeout and self.temperature >= self.temp_threshold:
                new_fan_status = True
            else:
                new_fan_status = False
                
            state_changed = (new_light_status != self.light_status) or (new_fan_status != self.fan_status)
            self.light_status = new_light_status
            self.fan_status = new_fan_status
            
            # 3. Calculate Energy Savings
            # Baseline: Traditional classroom where lights and fans are always ON.
            # (In traditional classroom, baseline = light_power + fan_power)
            baseline_power = self.light_power + self.fan_power # 0.31 kW
            
            # Actual: Only consumed by active appliances
            actual_power = 0.0
            if self.light_status:
                actual_power += self.light_power
            if self.fan_status:
                actual_power += self.fan_power
                
            # Energy delta in kWh
            energy_consumed_delta = (actual_power * dt) / 3600.0
            energy_saved_delta = ((baseline_power - actual_power) * dt) / 3600.0
            motion_seconds_delta = int(dt) if self.motion_detected else 0
            
            # Update running stats in the database
            database.update_daily_energy(energy_consumed_delta, energy_saved_delta, motion_seconds_delta)
            
            # 4. Logging
            # Log to DB if state changed, or every 3 seconds (to show live ticker data)
            if state_changed or (current_time - last_log_time >= 3.0):
                database.log_sensor_data(
                    round(self.temperature, 2),
                    round(self.humidity, 1),
                    1 if self.motion_detected else 0,
                    1 if self.light_status else 0,
                    1 if self.fan_status else 0
                )
                last_log_time = current_time
                
            time.sleep(1)
            
    def trigger_motion(self, duration_seconds=15):
        """Manually trigger human detection for a specified duration."""
        self.motion_detected = True
        self.last_motion_time = time.time()
        self.manual_override_until = time.time() + duration_seconds
        # Automatically toggle off auto_mode temp override, but keep thread running
        print(f"[Simulator] Manual motion triggered for {duration_seconds}s.")
        
    def adjust_temperature(self, target_temp):
        """Manually adjust temperature."""
        self.temperature = float(target_temp)
        self.manual_override_until = time.time() + 30 # override auto-mode for 30s
        print(f"[Simulator] Temperature manually set to {target_temp}°C.")

    def set_timeout(self, seconds):
        """Set the motion delay timeout."""
        self.motion_timeout = int(seconds)
        print(f"[Simulator] Timeout updated to {seconds}s.")
        
    def stop(self):
        self.running = False
