import pygame
import random
import time
import threading
import math
import wave
import io
import json
from datetime import datetime
import os
import glob

class Metronome:
    def __init__(self):
        pygame.mixer.init()
        
        # Metronome state
        self.current_bpm = 60
        self.next_bpm = 80
        self.is_running = False
        self.last_beat_time = 0
        self.beat_interval = 60 / self.current_bpm
        self.beat_count = 0
        
        # Beat sounds
        self.beat_sound = self.generate_beep(440, 0.05)
        self.accent_sound = self.generate_beep(880, 0.05)
        
        # Random change settings
        self.time_until_change = 0
        self.change_interval = 0
        self.warning_active = False
        self.warning_start_time = 0
        self.last_change_time = 0
        
        # Visualization
        self.visual_beat = False
        self.visual_beat_radius = 0
        self.max_visual_radius = 100
        
        # Configuration
        self.min_interval = 10
        self.max_interval = 30
        self.warning_time = 3
        
        # Recording
        self.start_time = None
        self.end_time = None
        self.bpm_history = []
        self.session_id = None
        
    def generate_beep(self, frequency, duration):
        # Generate a simple beep sound
        sample_rate = 44100
        n_samples = int(round(duration * sample_rate))
        
        # Try to use numpy if available for better performance
        try:
            import numpy
            buf = numpy.zeros((n_samples, 2), dtype=numpy.int16)
            max_sample = 2**(16 - 1) - 1
            
            for s in range(n_samples):
                t = float(s) / sample_rate
                buf[s][0] = int(max_sample * math.sin(2 * math.pi * frequency * t))
                buf[s][1] = int(max_sample * math.sin(2 * math.pi * frequency * t))
                
            return pygame.sndarray.make_sound(buf)
        except ImportError:
            # Fallback method without numpy
            with io.BytesIO() as f:
                with wave.open(f, 'wb') as wav_file:
                    wav_file.setnchannels(1)
                    wav_file.setsampwidth(2)
                    wav_file.setframerate(sample_rate)
                    
                    # Generate simple sine wave
                    for i in range(n_samples):
                        value = int(32767 * math.sin(2 * math.pi * frequency * i / sample_rate))
                        wav_file.writeframesraw(value.to_bytes(2, 'little', signed=True))
                
                f.seek(0)
                return pygame.mixer.Sound(f)
    
    def start(self, initial_bpm):
        # Ensure BPM is a multiple of 10 between 60 and 180
        initial_bpm = self.round_to_step(initial_bpm)
        self.current_bpm = initial_bpm
        self.beat_interval = 60 / self.current_bpm
        self.is_running = True
        self.last_beat_time = time.time()
        self.last_change_time = time.time()
        
        # Start recording
        self.start_time = time.time()
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.bpm_history = [{
            "bpm": self.current_bpm,
            "timestamp": self.start_time,
            "elapsed": 0
        }]
        
        self.schedule_next_change()
        self.metronome_thread = threading.Thread(target=self.metronome_loop)
        self.metronome_thread.daemon = True
        self.metronome_thread.start()
    
    def round_to_step(self, bpm):
        """Round BPM to the nearest multiple of 10 between 60 and 180"""
        bpm = max(60, min(180, int(bpm)))
        return round(bpm / 10) * 10
    
    def stop(self):
        if self.is_running:
            self.end_time = time.time()
            # Record the final BPM
            self.record_bpm_change()
        self.is_running = False
        self.warning_active = False
    
    def record_bpm_change(self):
        """Record a BPM change in history"""
        if self.is_running:
            current_time = time.time()
            elapsed = current_time - self.start_time
            self.bpm_history.append({
                "bpm": self.current_bpm,
                "timestamp": current_time,
                "elapsed": elapsed
            })
    
    def schedule_next_change(self):
        # Randomly generate next change time (seconds)
        self.change_interval = random.randint(self.min_interval, self.max_interval)
        self.time_until_change = self.change_interval
        
        # Generate next BPM (multiple of 10 between 60 and 180)
        # Create a list of possible BPM values excluding the current one
        possible_bpms = [bpm for bpm in range(60, 181, 10) if bpm != self.current_bpm]
        self.next_bpm = random.choice(possible_bpms)
    
    def metronome_loop(self):
        while self.is_running:
            current_time = time.time()
            
            # Update change countdown based on actual elapsed time since last change
            elapsed_since_change = current_time - self.last_change_time
            self.time_until_change = max(0, self.change_interval - elapsed_since_change)
            
            # Check if warning should be activated
            if self.time_until_change <= self.warning_time and not self.warning_active:
                self.warning_active = True
            
            # Check if it's time to change BPM
            if elapsed_since_change >= self.change_interval:
                # Record the current BPM before changing
                self.record_bpm_change()
                
                self.current_bpm = self.next_bpm
                self.beat_interval = 60 / self.current_bpm
                self.last_change_time = current_time
                self.schedule_next_change()
                self.warning_active = False
            
            # Check if it's time to play a beat
            elapsed_since_beat = current_time - self.last_beat_time
            if elapsed_since_beat >= self.beat_interval:
                self.last_beat_time = current_time
                self.beat_count += 1
                
                # Play sound
                if self.beat_count % 4 == 1:
                    self.accent_sound.play()
                else:
                    self.beat_sound.play()
                
                # Start visual effect
                self.visual_beat = True
                self.visual_beat_radius = 0
            
            time.sleep(0.01)  # Short sleep to avoid high CPU usage
    
    def update_visual_beat(self):
        if self.visual_beat:
            self.visual_beat_radius += 2
            if self.visual_beat_radius > self.max_visual_radius:
                self.visual_beat = False
                self.visual_beat_radius = 0
    
    def set_min_interval(self, value):
        try:
            self.min_interval = max(1, min(120, int(value)))
        except ValueError:
            pass
    
    def set_max_interval(self, value):
        try:
            self.max_interval = max(self.min_interval, min(300, int(value)))
        except ValueError:
            pass
    
    def set_warning_time(self, value):
        try:
            self.warning_time = max(1, min(10, int(value)))
        except ValueError:
            pass
    
    def get_session_duration(self):
        """Get the total duration of the session in seconds"""
        if self.start_time is None:
            return 0
        end_time = self.end_time if self.end_time is not None else time.time()
        return end_time - self.start_time
    
    def get_session_summary(self):
        """Get a summary of the session"""
        if not self.bpm_history:
            return None
        
        duration = self.get_session_duration()
        start_datetime = datetime.fromtimestamp(self.start_time)
        
        # Count unique BPM values
        unique_bpms = set(entry["bpm"] for entry in self.bpm_history)
        
        return {
            "session_id": self.session_id,
            "date": start_datetime.strftime("%Y-%m-%d"),
            "start_time": start_datetime.strftime("%H:%M:%S"),
            "duration_seconds": int(duration),
            "duration_formatted": f"{int(duration // 60)}m {int(duration % 60)}s",
            "bpm_sequence": [entry["bpm"] for entry in self.bpm_history],
            "bpm_changes": len(self.bpm_history) - 1,  # Subtract 1 for the initial BPM
            "unique_bpms": sorted(list(unique_bpms)),
            "bpm_history": self.bpm_history
        }
    
    def save_session(self):
        """Save the session data to a JSON file"""
        summary = self.get_session_summary()
        if summary is None:
            return False
        
        filename = f"metronome_session_{self.session_id}.json"
        try:
            with open(filename, 'w') as f:
                json.dump(summary, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving session: {e}")
            return False
    
    @staticmethod
    def load_latest_session():
        """Load the most recent session file"""
        session_files = glob.glob("metronome_session_*.json")
        if not session_files:
            return None
        
        # Sort files by modification time (newest first)
        session_files.sort(key=os.path.getmtime, reverse=True)
        
        try:
            with open(session_files[0], 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading session: {e}")
            return None