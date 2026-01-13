# === IMPORTS ===
import datetime
import os
import sys
import subprocess
import time
import random
import io
import asyncio
import json
import re
import threading
import requests
import wolframalpha
import wikipedia
import openai
import pyautogui
import screeninfo
from json import load, dump
from typing import List, Optional, Dict, Tuple
from dotenv import dotenv_values
from googlesearch import search
from groq import Groq
import cohere
from rich import print, console
from AppOpener import close, open as appopen
from webbrowser import open as webopen
from pytube import YouTube
from bs4 import BeautifulSoup
import keyboard
import webbrowser
import pygame
import edge_tts
from pywhatkit import playonyt
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import mtranslate as mt
import speech_recognition as sr
from screeninfo import get_monitors
from plyer import notification
import psutil
import GPUtil
import pyjokes
import pyfiglet
from termcolor import colored
import cv2
import numpy as np
import pygetwindow as gw

def get_weather(city):
    url = f"https://wttr.in/{city}?format=3"
    res = requests.get(url)
    return res.text

print(get_weather("Delhi"))

# === CONSTANTS ===
VERSION = "Mikey 2.0"
MAX_CONTEXT_LENGTH = 8000  # Characters
MAX_RESPONSE_TOKENS = 1500
MEMORY_FILE = "Data/memory.json"
PERSONALITY_FILE = "Data/personality.json"

# List of required keys for .env file - defined BEFORE try block
REQUIRED_KEYS = [
    'Username', 'AssistantName', 'GroqAPIKey', 'OpenAIAPIKey', 
    'WolframAlphaAPIKey', 'CohereAPIKey', 'InputLanguage', 
    'AssistantVoice'
]

# === ENVIRONMENT SETUP ===
try:
    env_vars = dotenv_values(".env")
    if not env_vars:
        raise ValueError(".env file missing or empty")
    
    missing_keys = [key for key in REQUIRED_KEYS if key not in env_vars]
    if missing_keys:
        raise ValueError(f"Missing keys in .env: {', '.join(missing_keys)}")

    config = {
        'username': env_vars['Username'],
        'assistant_name': env_vars['AssistantName'],
        'groq_api_key': env_vars['GroqAPIKey'],
        'openai_api_key': env_vars['OpenAIAPIKey'],
        'wolframalpha_api_key': env_vars['WolframAlphaAPIKey'],
        'cohere_api_key': env_vars['CohereAPIKey'],
        'input_language': env_vars.get('InputLanguage', 'en'),
        'assistant_voice': env_vars.get('AssistantVoice', 'en-GB-RyanNeural'),
        'wake_word': env_vars.get('WakeWord', 'Mikey').lower(),
        'personality': env_vars.get('Personality', 'professional, witty, helpful'),
        # Optional API keys with defaults
        'weather_api_key': env_vars.get('WeatherAPIKey', ''),
        'news_api_key': env_vars.get('NewsAPIKey', '')
    }

except Exception as e:
    print(f"❌ Configuration Error: {e}")
    print("Please ensure your .env file contains all required keys:")
    print("\n".join(REQUIRED_KEYS))
    print("\nExample .env file structure:")
    print("Username=YourName")
    print("AssistantName=Mikey")
    print("GroqAPIKey=your_groq_api_key_here")
    print("OpenAIAPIKey=your_openai_api_key_here")
    print("WolframAlphaAPIKey=your_wolfram_alpha_key_here")
    print("CohereAPIKey=your_cohere_api_key_here")
    print("InputLanguage=en")
    print("AssistantVoice=en-GB-RyanNeural")
    print("WakeWord=Mikey")
    print("Personality=professional, witty, helpful")
    
    # Create a sample .env file if it doesn't exist
    env_sample = """# Sample .env file - Fill in your actual API keys
Username=YourName
AssistantName=Mikey
GroqAPIKey=your_groq_api_key_here
OpenAIAPIKey=your_openai_api_key_here
WolframAlphaAPIKey=your_wolfram_alpha_key_here
CohereAPIKey=your_cohere_api_key_here
InputLanguage=en
AssistantVoice=en-GB-RyanNeural
WakeWord=Mikey
Personality=professional, witty, helpful
# Optional API keys:
# WeatherAPIKey=your_openweather_api_key
# NewsAPIKey=your_newsapi_key"""
    
    if not os.path.exists(".env"):
        try:
            with open(".env", "w") as f:
                f.write(env_sample)
            print(f"\n📄 Created a sample .env file. Please edit it with your actual API keys.")
        except:
            print(f"\n⚠️ Could not create .env file. Please create it manually.")
    
    sys.exit(1)

# === UTILITY FUNCTIONS ===
def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def get_timestamp():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def log_message(sender: str, message: str):
    timestamp = get_timestamp()
    print(f"[{timestamp}] {sender}: {message}")

def format_text(text: str, color: str = "cyan", style: str = "normal") -> str:
    colors = {
        "red": "\033[31m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "blue": "\033[34m",
        "magenta": "\033[35m",
        "cyan": "\033[36m",
        "white": "\033[37m",
        "reset": "\033[0m"
    }
    styles = {
        "bold": "\033[1m",
        "underline": "\033[4m",
        "reverse": "\033[7m",
        "reset": "\033[0m"
    }
    return f"{styles.get(style, '')}{colors.get(color, '')}{text}{colors['reset']}{styles['reset']}"

def print_banner():
    banner = pyfiglet.figlet_format(config['assistant_name'], font="slant")
    print(colored(banner, "cyan"))
    print(colored(f"Version {VERSION} - Personal AI Assistant", "yellow"))
    print(colored(f"Initialized for {config['username']}", "green"))
    print(colored("Type 'help' for commands list\n", "magenta"))

# === MEMORY SYSTEM ===
class MemorySystem:
    def __init__(self):
        self.memory_file = MEMORY_FILE
        self.personality_file = PERSONALITY_FILE
        self.memory = self._load_memory()
        self.personality = self._load_personality()
        
    def _load_memory(self) -> Dict:
        try:
            os.makedirs("Data", exist_ok=True)
            if os.path.exists(self.memory_file):
                with open(self.memory_file, "r") as f:
                    return json.load(f)
            return {"conversations": [], "facts": {}, "preferences": {}}
        except Exception as e:
            print(f"Memory load error: {e}")
            return {"conversations": [], "facts": {}, "preferences": {}}
            
    def _load_personality(self) -> Dict:
        try:
            os.makedirs("Data", exist_ok=True)
            if os.path.exists(self.personality_file):
                with open(self.personality_file, "r") as f:
                    return json.load(f)
            
            # Default personality traits
            default_personality = {
                "traits": config['personality'].split(", "),
                "responses": {
                    "greeting": [
                        f"Hello {config['username']}, I'm {config['assistant_name']}. How may I assist you today?",
                        f"Good day, {config['username']}. {config['assistant_name']} at your service.",
                        f"Greetings, {config['username']}. Ready to assist."
                    ],
                    "acknowledgment": [
                        "Understood.",
                        "I see.",
                        "Noted.",
                        "Affirmative.",
                        "Roger that."
                    ],
                    "apology": [
                        "My apologies for that.",
                        "I regret the inconvenience.",
                        "Pardon me for the oversight.",
                        "I'll do better next time."
                    ],
                    "compliment_response": [
                        "Thank you, I appreciate that.",
                        "You're too kind.",
                        "I'm just doing my job.",
                        "Glad to be of service."
                    ]
                }
            }
            with open(self.personality_file, "w") as f:
                json.dump(default_personality, f, indent=4)
            return default_personality
        except Exception as e:
            print(f"Personality load error: {e}")
            return {}
    
    def save_memory(self):
        try:
            with open(self.memory_file, "w") as f:
                json.dump(self.memory, f, indent=4)
        except Exception as e:
            print(f"Memory save error: {e}")
    
    def remember_conversation(self, user_input: str, response: str):
        try:
            self.memory["conversations"].append({
                "timestamp": get_timestamp(),
                "input": user_input,
                "response": response
            })
            # Keep only last 100 conversations
            if len(self.memory["conversations"]) > 100:
                self.memory["conversations"] = self.memory["conversations"][-100:]
            self.save_memory()
        except Exception as e:
            print(f"Conversation memory error: {e}")
    
    def remember_fact(self, key: str, value: str):
        try:
            self.memory["facts"][key.lower()] = value
            self.save_memory()
        except Exception as e:
            print(f"Fact memory error: {e}")
    
    def recall_fact(self, key: str) -> Optional[str]:
        return self.memory["facts"].get(key.lower(), None)
    
    def get_personality_trait(self, category: str) -> str:
        try:
            responses = self.personality["responses"].get(category, [])
            return random.choice(responses) if responses else ""
        except:
            return ""

# === TEXT-TO-SPEECH CLASS ===
class TextToSpeech:
    def __init__(self):
        self.busy = False
        self.stop_playback = False
        self.audio_queue = asyncio.Queue()
        self.playback_thread = threading.Thread(target=self._run_playback_loop, daemon=True)
        self.playback_thread.start()
        pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=4096)
        pygame.mixer.music.set_endevent(pygame.USEREVENT)

    async def stream_audio(self, text: str) -> io.BytesIO:
        """Stream audio directly to pygame without saving to file"""
        communicate = edge_tts.Communicate(
            text, 
            voice=config['assistant_voice'],
            pitch='+5Hz', 
            rate='+13%',
            volume='+20%'
        )
        
        audio_buffer = io.BytesIO()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_buffer.write(chunk["data"])
        
        audio_buffer.seek(0)
        return audio_buffer

    async def _play_audio(self, text: str):
        """Internal method to handle audio playback"""
        self.busy = True
        self.stop_playback = False
        
        try:
            audio_buffer = await self.stream_audio(text)
            audio_buffer.seek(0)
            pygame.mixer.music.load(audio_buffer)
            pygame.mixer.music.play()
            
            clock = pygame.time.Clock()
            while pygame.mixer.music.get_busy() and not self.stop_playback:
                clock.tick(10)
                
        except Exception as e:
            print(f"TTS Error: {e}")
        finally:
            self.busy = False

    def _run_playback_loop(self):
        """Background thread to process audio queue"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        while True:
            try:
                text = self.audio_queue.get_nowait()
                loop.run_until_complete(self._play_audio(text))
            except asyncio.QueueEmpty:
                time.sleep(0.1)
            except Exception as e:
                print(f"Playback loop error: {e}")

    def text_to_speech(self, text: str):
        """Public interface with smart truncation and queuing"""
        if not text.strip():
            return

        # Smart truncation for long responses
        if len(text) > 500:
            sentences = [s.strip() for s in text.split(".") if s.strip()]
            if len(sentences) > 3:
                short_version = ". ".join(sentences[:3]) + ". " + random.choice([
                    "The complete response is displayed on screen.",
                    "I've provided the full details on your screen.",
                    "Please check the screen for the complete information."
                ])
                self.audio_queue.put_nowait(short_version)
                return

        self.audio_queue.put_nowait(text)

    def stop(self):
        """Stop any ongoing playback"""
        self.stop_playback = True
        pygame.mixer.music.stop()

# === SPEECH RECOGNITION CLASS ===
class SpeechRecognizer:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 4000
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.8
        self.microphone = sr.Microphone()
        self.listening = False
        self.stop_listening = None
        self.last_heard = ""
        
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=1)

    def start_listening(self, callback):
        """Start continuous listening with callback"""
        self.listening = True
        
        def listen_callback(recognizer, audio):
            try:
                if not self.listening:
                    return
                
                text = recognizer.recognize_google(audio, language=config['input_language'])
                text = text.lower().strip()
                
                # Check for wake word
                if config['wake_word'] in text:
                    self.last_heard = text.replace(config['wake_word'], "").strip()
                    callback(self.last_heard)
                elif self.listening and text:
                    self.last_heard = text
                    callback(text)
                    
            except sr.UnknownValueError:
                pass
            except sr.RequestError as e:
                print(f"Speech recognition error: {e}")
            except Exception as e:
                print(f"Listening error: {e}")

        self.stop_listening = self.recognizer.listen_in_background(
            self.microphone, 
            listen_callback,
            phrase_time_limit=5
        )

    def stop_listening(self):
        """Stop continuous listening"""
        if self.stop_listening:
            self.listening = False
            self.stop_listening(wait_for_stop=False)
            self.stop_listening = None

    def recognize_once(self, timeout=5) -> str:
        """Recognize a single phrase"""
        try:
            with self.microphone as source:
                print("\n🎤 Listening... (speak now)")
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=10)
            
            text = self.recognizer.recognize_google(audio, language=config['input_language'])
            text = text.strip().capitalize()
            
            # Add punctuation if missing
            if not text.endswith((".", "?", "!")):
                text += "?" if any(q in text.lower().split() for q in [
                    "how", "what", "who", "where", "when", "why", 
                    "which", "whose", "whom", "can you", "could you"
                ]) else "."
            
            return text
            
        except sr.WaitTimeoutError:
            return ""
        except sr.UnknownValueError:
            return ""
        except Exception as e:
            print(f"Recognition error: {e}")
            return ""

# === SYSTEM MONITOR ===
class SystemMonitor:
    @staticmethod
    def get_system_stats() -> Dict:
        try:
            # CPU Usage
            cpu_usage = psutil.cpu_percent(interval=1)
            
            # Memory Usage
            memory = psutil.virtual_memory()
            memory_usage = memory.percent
            memory_total = round(memory.total / (1024**3), 2)
            memory_used = round(memory.used / (1024**3), 2)
            
            # GPU Usage (if available)
            gpu_usage = "N/A"
            gpu_temp = "N/A"
            try:
                GPUs = GPUtil.getGPUs()
                if GPUs:
                    gpu = GPUs[0]
                    gpu_usage = f"{gpu.load*100:.1f}%"
                    gpu_temp = f"{gpu.temperature}°C"
            except:
                pass
            
            # Disk Usage
            disk = psutil.disk_usage('/')
            disk_usage = disk.percent
            disk_total = round(disk.total / (1024**3), 2)
            disk_used = round(disk.used / (1024**3), 2)
            
            # Network
            net_io = psutil.net_io_counters()
            net_sent = round(net_io.bytes_sent / (1024**2), 2)
            net_recv = round(net_io.bytes_recv / (1024**2), 2)
            
            # Battery (if available)
            battery = "N/A"
            try:
                battery = psutil.sensors_battery()
                if battery:
                    battery = f"{battery.percent}% ({'Charging' if battery.power_plugged else 'Discharging'})"
            except:
                pass
            
            # System uptime
            uptime = str(datetime.timedelta(seconds=int(time.time() - psutil.boot_time())))
            
            return {
                "cpu_usage": f"{cpu_usage}%",
                "memory": f"{memory_usage}% ({memory_used}GB/{memory_total}GB)",
                "gpu_usage": gpu_usage,
                "gpu_temp": gpu_temp,
                "disk": f"{disk_usage}% ({disk_used}GB/{disk_total}GB)",
                "network": f"↑{net_sent}MB ↓{net_recv}MB",
                "battery": battery,
                "uptime": uptime
            }
            
        except Exception as e:
            print(f"System stats error: {e}")
            return {}

# === ACTION HANDLER CLASS ===
class ActionHandler:
    def __init__(self, tts=None, memory=None):
        self.tts = tts
        self.memory = memory
        self.cohere_client = cohere.Client(config['cohere_api_key']) if config.get('cohere_api_key') else None
        self.wolfram_client = wolframalpha.Client(config['wolframalpha_api_key']) if config.get('wolframalpha_api_key') else None
        self.openai_client = openai.OpenAI(api_key=config['openai_api_key']) if config.get('openai_api_key') else None
        
    # === APPLICATION CONTROL ===
    def open_app(self, app: str) -> bool:
        try:
            appopen(app, match_closest=True, output=False, throw_error=True)
            response = f"Opening {app}"
            print(format_text(f"OPENING {app.upper()}", "green"))
            if self.tts: self.tts.text_to_speech(response)
            return True
        except Exception as e:
            print(format_text(f"Error opening app: {e}", "red"))
            try:
                webopen(f"https://www.google.com/search?q={app}", new=2)
                response = f"Couldn't open {app} directly, searching instead"
                print(format_text(f"COULDN'T OPEN {app.upper()}, SEARCHING INSTEAD...", "yellow"))
                if self.tts: self.tts.text_to_speech(response)
                return True
            except Exception as e:
                print(format_text(f"Search failed: {e}", "red"))
                response = f"Sorry, I couldn't open {app} or search for it."
                print(format_text(response.upper(), "red"))
                if self.tts: self.tts.text_to_speech(response)
                return False

    def close_app(self, app: str) -> bool:
        try:
            close(app, match_closest=True, output=False, throw_error=True)
            response = f"Closing {app}"
            print(format_text(f"CLOSING {app.upper()}", "green"))
            if self.tts: self.tts.text_to_speech(response)
            return True
        except Exception as e:
            print(format_text(f"Error closing app: {e}", "red"))
            response = f"Couldn't close {app}, it may not be running."
            print(format_text(response, "red"))
            if self.tts: self.tts.text_to_speech(response)
            return False

    def list_running_apps(self) -> bool:
        try:
            running_apps = []
            for proc in psutil.process_iter(['name']):
                running_apps.append(proc.info['name'])
            
            unique_apps = sorted(list(set(running_apps)))
            response = "Currently running applications:\n" + "\n".join(unique_apps[:20])  # Limit to 20
            print(format_text(response, "cyan"))
            if self.tts: self.tts.text_to_speech("Here are the currently running applications")
            return True
        except Exception as e:
            print(format_text(f"Error listing apps: {e}", "red"))
            return False

    # === MEDIA CONTROL ===
    def play_youtube(self, query: str) -> bool:
        try:
            response = f"Playing {query} on YouTube"
            print(format_text(response, "green"))
            if self.tts: self.tts.text_to_speech(response)
            playonyt(query)
            return True
        except Exception as e:
            print(format_text(f"Error playing YouTube: {e}", "red"))
            response = "Sorry, I couldn't play that on YouTube."
            print(format_text(response, "red"))
            if self.tts: self.tts.text_to_speech(response)
            return False

    def play_media(self, file_path: str) -> bool:
        try:
            if not os.path.exists(file_path):
                return False
                
            if sys.platform == "win32":
                os.startfile(file_path)
            else:
                opener = "open" if sys.platform == "darwin" else "xdg-open"
                subprocess.call([opener, file_path])
                
            response = f"Playing media file: {os.path.basename(file_path)}"
            print(format_text(response, "green"))
            if self.tts: self.tts.text_to_speech(response)
            return True
        except Exception as e:
            print(format_text(f"Error playing media: {e}", "red"))
            return False

    def control_media(self, action: str) -> bool:
        try:
            actions = {
                "play": "play/pause",
                "pause": "play/pause",
                "next": "next track",
                "previous": "previous track",
                "volumeup": "volume up",
                "volumedown": "volume down",
                "mute": "volume mute"
            }
            
            if action not in actions:
                return False
                
            keyboard.press_and_release(actions[action])
            response = f"Media control: {action}"
            print(format_text(response, "green"))
            if self.tts: self.tts.text_to_speech(response)
            return True
        except Exception as e:
            print(format_text(f"Media control error: {e}", "red"))
            return False

    # === SYSTEM CONTROL ===
    def system_control(self, command: str) -> bool:
        try:
            response = ""
            
            if command == "lock":
                if sys.platform == "win32":
                    os.system("rundll32.exe user32.dll,LockWorkStation")
                    response = "System locked"
                else:
                    response = "Lock command not supported on this platform"
                    
            elif command == "shutdown":
                if sys.platform == "win32":
                    os.system("shutdown /s /t 1")
                elif sys.platform == "darwin":
                    os.system("shutdown -h now")
                else:
                    os.system("shutdown now")
                response = "Shutting down system"
                
            elif command == "restart":
                if sys.platform == "win32":
                    os.system("shutdown /r /t 1")
                elif sys.platform == "darwin":
                    os.system("shutdown -r now")
                else:
                    os.system("reboot")
                response = "Restarting system"
                
            elif command == "sleep":
                if sys.platform == "win32":
                    os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
                elif sys.platform == "darwin":
                    os.system("pmset sleepnow")
                else:
                    os.system("systemctl suspend")
                response = "Putting system to sleep"
                
            elif command in ("mute", "unmute", "volume up", "volume down"):
                keyboard.press_and_release("volume mute" if command in ("mute", "unmute") else command)
                response = "Volume " + ("muted" if command == "mute" else 
                                      "unmuted" if command == "unmute" else 
                                      "increased" if command == "volume up" else "decreased")
            
            elif command == "screenshot":
                screenshot = pyautogui.screenshot()
                os.makedirs("Data/Screenshots", exist_ok=True)
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"Data/Screenshots/screenshot_{timestamp}.png"
                screenshot.save(filename)
                response = f"Screenshot saved as {filename}"
                
            elif command == "brightness up":
                # This would require platform-specific implementations
                response = "Brightness control not implemented"
                
            elif command == "brightness down":
                # This would require platform-specific implementations
                response = "Brightness control not implemented"
            
            else:
                return False

            print(format_text(response, "green"))
            if self.tts: self.tts.text_to_speech(response)
            return True
            
        except Exception as e:
            print(format_text(f"System control error: {e}", "red"))
            return False

    # === WEB & SEARCH ===
    def web_search(self, engine: str, query: str) -> bool:
        try:
            if engine == "google":
                url = f"https://www.google.com/search?q={query}"
                response = f"Searching Google for {query}"
            elif engine == "youtube":
                url = f"https://www.youtube.com/results?search_query={query}"
                response = f"Searching YouTube for {query}"
            elif engine == "wikipedia":
                try:
                    summary = wikipedia.summary(query, sentences=2)
                    url = f"https://en.wikipedia.org/wiki/{query.replace(' ', '_')}"
                    response = f"Wikipedia summary: {summary}. Opening full page."
                except:
                    url = f"https://en.wikipedia.org/wiki/Special:Search?search={query}"
                    response = f"Searching Wikipedia for {query}"
            elif engine == "wolfram":
                try:
                    if self.wolfram_client:
                        res = self.wolfram_client.query(query)
                        answer = next(res.results).text
                        response = f"Wolfram Alpha says: {answer}"
                        print(format_text(response, "cyan"))
                        if self.tts: self.tts.text_to_speech(response)
                        return True
                    else:
                        url = f"https://www.wolframalpha.com/input/?i={query}"
                        response = f"Wolfram Alpha API key not configured. Opening website instead."
                except:
                    url = f"https://www.wolframalpha.com/input/?i={query}"
                    response = f"Searching Wolfram Alpha for {query}"
            elif engine == "url":
                if not query.startswith(("http://", "https://")):
                    query = "https://" + query
                url = query
                response = f"Opening {query}"
            else:
                return False

            webbrowser.open(url)
            print(format_text(response, "green"))
            if self.tts: self.tts.text_to_speech(response)
            return True
            
        except Exception as e:
            print(format_text(f"Web search error: {e}", "red"))
            response = "Sorry, I couldn't perform that search."
            print(format_text(response, "red"))
            if self.tts: self.tts.text_to_speech(response)
            return False

    # === INFORMATION RETRIEVAL ===
    def get_weather(self, location: str) -> bool:
        try:
            if not config.get('weather_api_key'):
                # Fallback to wttr.in if no API key
                url = f"https://wttr.in/{location}?format=3"
                response = requests.get(url)
                if response.status_code == 200:
                    weather_text = response.text.strip()
                    print(format_text(f"Weather in {location}: {weather_text}", "cyan"))
                    if self.tts: 
                        self.tts.text_to_speech(f"Weather in {location}: {weather_text}")
                    return True
                else:
                    print(format_text(f"Could not fetch weather for {location}", "red"))
                    return False
            
            base_url = "http://api.openweathermap.org/data/2.5/weather?"
            complete_url = f"{base_url}q={location}&appid={config['weather_api_key']}&units=metric"
            
            response = requests.get(complete_url)
            data = response.json()
            
            if data["cod"] != "404":
                main = data["main"]
                weather = data["weather"][0]
                wind = data["wind"]
                
                weather_report = (
                    f"Weather in {location}:\n"
                    f"Temperature: {main['temp']}°C (feels like {main['feels_like']}°C)\n"
                    f"Humidity: {main['humidity']}%\n"
                    f"Pressure: {main['pressure']} hPa\n"
                    f"Weather: {weather['description'].capitalize()}\n"
                    f"Wind: {wind['speed']} m/s, {wind['deg']}°"
                )
                
                print(format_text(weather_report, "cyan"))
                if self.tts: 
                    self.tts.text_to_speech(f"Weather in {location}: {weather['description']}. "
                                          f"Temperature {main['temp']} degrees Celsius. "
                                          f"Wind speed {wind['speed']} meters per second.")
                return True
            else:
                print(format_text(f"Weather data not found for {location}", "red"))
                if self.tts: self.tts.text_to_speech(f"Sorry, I couldn't find weather data for {location}")
                return False
                
        except Exception as e:
            print(format_text(f"Weather error: {e}", "red"))
            return False

    def get_news(self, category: str = "general", count: int = 5) -> bool:
        try:
            if not config.get('news_api_key'):
                print(format_text("News API key not configured", "red"))
                if self.tts: self.tts.text_to_speech("News service requires an API key")
                return False
            
            categories = {
                "general": "general",
                "business": "business",
                "entertainment": "entertainment",
                "health": "health",
                "science": "science",
                "sports": "sports",
                "technology": "technology"
            }
            
            if category not in categories:
                category = "general"
                
            url = ("https://newsapi.org/v2/top-headlines?"
                   f"category={categories[category]}&"
                   "country=us&"
                   f"apiKey={config['news_api_key']}")
                   
            response = requests.get(url)
            data = response.json()
            
            if data["status"] == "ok":
                articles = data["articles"][:count]
                news_report = f"Top {category} news:\n"
                
                for i, article in enumerate(articles, 1):
                    news_report += f"\n{i}. {article['title']}\n"
                    if article['description']:
                        news_report += f"   {article['description']}\n"
                    news_report += f"   Read more: {article['url']}\n"
                
                print(format_text(news_report, "cyan"))
                if self.tts: 
                    self.tts.text_to_speech(f"Here are the top {category} news headlines. "
                                          f"First: {articles[0]['title']}. "
                                          f"Check your screen for more details.")
                return True
            else:
                print(format_text("Failed to fetch news", "red"))
                return False
                
        except Exception as e:
            print(format_text(f"News error: {e}", "red"))
            return False

    def get_joke(self) -> bool:
        try:
            joke = pyjokes.get_joke()
            print(format_text(f"Joke: {joke}", "cyan"))
            if self.tts: self.tts.text_to_speech(joke)
            return True
        except Exception as e:
            print(format_text(f"Joke error: {e}", "red"))
            return False

    def get_quote(self) -> bool:
        try:
            response = requests.get("https://api.quotable.io/random")
            if response.status_code == 200:
                data = response.json()
                quote = f"{data['content']}\n- {data['author']}"
                print(format_text(quote, "cyan"))
                if self.tts: self.tts.text_to_speech(f"{data['content']} by {data['author']}")
                return True
            return False
        except Exception as e:
            print(format_text(f"Quote error: {e}", "red"))
            return False

    # === PRODUCTIVITY ===
    def write_content(self, topic: str, style: str = "informative") -> bool:
        try:
            if not self.openai_client:
                print(format_text("OpenAI API key not configured for content writing", "red"))
                if self.tts: self.tts.text_to_speech("Content writing requires OpenAI API key")
                return False
            
            styles = {
                "informative": "You are a knowledgeable writer creating comprehensive content.",
                "creative": "You are a creative writer crafting engaging narratives.",
                "technical": "You are a technical expert writing precise documentation.",
                "academic": "You are an academic researcher writing formally."
            }
            
            prompt = f"Write a detailed piece about {topic} in a {style} style."
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": styles.get(style, styles["informative"])},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1500
            )
            
            content = response.choices[0].message.content
            
            filename = f"Data/{topic.lower().replace(' ', '_')}.txt"
            os.makedirs("Data", exist_ok=True)
            with open(filename, "w", encoding="utf-8") as f:
                f.write(content)
            
            # Try to open with default text editor
            try:
                if sys.platform == "win32":
                    os.startfile(filename)
                elif sys.platform == "darwin":
                    subprocess.call(['open', filename])
                else:
                    subprocess.call(['xdg-open', filename])
            except:
                print(format_text(f"Content saved to: {filename}", "green"))
            
            response = f"I've written about {topic} and saved it to a file"
            print(format_text(response, "green"))
            if self.tts: self.tts.text_to_speech(response)
            return True
            
        except Exception as e:
            print(format_text(f"Content writing error: {e}", "red"))
            response = f"Sorry, I couldn't write about {topic}."
            print(format_text(response, "red"))
            if self.tts: self.tts.text_to_speech(response)
            return False

    def summarize_text(self, text: str) -> bool:
        try:
            if not self.cohere_client:
                print(format_text("Cohere API key not configured for summarization", "red"))
                if self.tts: self.tts.text_to_speech("Summarization requires Cohere API key")
                return False
            
            response = self.cohere_client.summarize(
                text=text,
                length='medium',
                format='paragraph',
                model='command',
                temperature=0.3
            )
            
            summary = response.summary
            print(format_text(f"Summary:\n{summary}", "cyan"))
            if self.tts: self.tts.text_to_speech(f"Here's the summary: {summary[:200]}...")
            return True
            
        except Exception as e:
            print(format_text(f"Summarization error: {e}", "red"))
            return False

    def create_note(self, content: str) -> bool:
        try:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"Data/note_{timestamp}.txt"
            os.makedirs("Data", exist_ok=True)
            
            with open(filename, "w", encoding="utf-8") as f:
                f.write(content)
                
            response = f"Note saved as {filename}"
            print(format_text(response, "green"))
            if self.tts: self.tts.text_to_speech("Note has been saved")
            return True
            
        except Exception as e:
            print(format_text(f"Note creation error: {e}", "red"))
            return False

    def set_reminder(self, time_str: str, message: str) -> bool:
        try:
            # Parse time string (simple implementation)
            now = datetime.datetime.now()
            
            if "tomorrow" in time_str.lower():
                target_time = now + datetime.timedelta(days=1)
                target_time = target_time.replace(hour=9, minute=0, second=0)  # 9 AM tomorrow
            else:
                # Try to parse actual time (very basic)
                time_match = re.search(r"(\d{1,2}):?(\d{2})?\s?(am|pm)?", time_str.lower())
                if time_match:
                    hour = int(time_match.group(1))
                    minute = int(time_match.group(2)) if time_match.group(2) else 0
                    period = time_match.group(3)
                    
                    if period == "pm" and hour < 12:
                        hour += 12
                    elif period == "am" and hour == 12:
                        hour = 0
                        
                    target_time = now.replace(hour=hour, minute=minute, second=0)
                    
                    if target_time < now:
                        target_time += datetime.timedelta(days=1)
                else:
                    # Default to 1 hour from now
                    target_time = now + datetime.timedelta(hours=1)
            
            # Calculate delay in seconds
            delay = (target_time - now).total_seconds()
            
            if delay <= 0:
                response = "That time has already passed"
                print(format_text(response, "red"))
                if self.tts: self.tts.text_to_speech(response)
                return False
                
            # Schedule reminder
            threading.Timer(delay, self._trigger_reminder, args=[message]).start()
            
            response = f"Reminder set for {target_time.strftime('%Y-%m-%d %H:%M')}: {message}"
            print(format_text(response, "green"))
            if self.tts: self.tts.text_to_speech(f"Reminder set for {target_time.strftime('%I:%M %p')}")
            return True
            
        except Exception as e:
            print(format_text(f"Reminder error: {e}", "red"))
            return False

    def _trigger_reminder(self, message: str):
        """Internal method to trigger a reminder"""
        notification.notify(
            title=f"Reminder from {config['assistant_name']}",
            message=message,
            timeout=10
        )
        
        if self.tts:
            self.tts.text_to_speech(f"Reminder: {message}")

    # === COMPUTER VISION ===
    def recognize_screen(self) -> bool:
        try:
            # Simple screen recognition using template matching
            screenshot = pyautogui.screenshot()
            screenshot_np = np.array(screenshot)
            
            # Convert to grayscale for template matching
            gray = cv2.cvtColor(screenshot_np, cv2.COLOR_BGR2GRAY)
            
            # Simple analysis (this is very basic)
            edges = cv2.Canny(gray, 100, 200)
            
            # Count non-zero pixels (edge pixels)
            edge_count = cv2.countNonZero(edges)
            
            # Very simple "analysis"
            if edge_count > 10000:
                description = "Your screen appears to be showing complex content with many edges."
            else:
                description = "Your screen appears to be showing simple content."
            
            print(format_text(f"Screen analysis: {description}", "cyan"))
            if self.tts: self.tts.text_to_speech(description)
            return True
            
        except Exception as e:
            print(format_text(f"Screen recognition error: {e}", "red"))
            return False

    def find_window(self, window_name: str) -> bool:
        try:
            windows = gw.getWindowsWithTitle(window_name)
            if windows:
                windows[0].activate()
                response = f"Found and activated window: {window_name}"
                print(format_text(response, "green"))
                if self.tts: self.tts.text_to_speech(f"Activated {window_name} window")
                return True
            else:
                response = f"Could not find window: {window_name}"
                print(format_text(response, "red"))
                if self.tts: self.tts.text_to_speech(response)
                return False
        except Exception as e:
            print(format_text(f"Window finding error: {e}", "red"))
            return False

    # === ADVANCED FUNCTIONS ===
    def analyze_sentiment(self, text: str) -> bool:
        try:
            if not self.cohere_client:
                print(format_text("Cohere API key not configured for sentiment analysis", "red"))
                if self.tts: self.tts.text_to_speech("Sentiment analysis requires Cohere API key")
                return False
            
            response = self.cohere_client.classify(
                model='large',
                inputs=[text],
                examples=[
                    {"text": "I love this!", "label": "positive"},
                    {"text": "I'm so happy right now", "label": "positive"},
                    {"text": "This is terrible", "label": "negative"},
                    {"text": "I hate when that happens", "label": "negative"},
                    {"text": "The weather is nice today", "label": "neutral"},
                    {"text": "What time is it?", "label": "neutral"}
                ]
            )
            
            sentiment = response.classifications[0].prediction
            confidence = response.classifications[0].confidence
            
            result = f"Sentiment: {sentiment} (confidence: {confidence:.2f})"
            print(format_text(result, "cyan"))
            if self.tts: self.tts.text_to_speech(f"The sentiment appears to be {sentiment}")
            return True
            
        except Exception as e:
            print(format_text(f"Sentiment analysis error: {e}", "red"))
            return False

    def generate_image(self, prompt: str) -> bool:
        try:
            if not self.openai_client:
                print(format_text("OpenAI API key not configured for image generation", "red"))
                if self.tts: self.tts.text_to_speech("Image generation requires OpenAI API key")
                return False
            
            response = self.openai_client.images.generate(
                model="dall-e-3",
                prompt=prompt,
                size="1024x1024",
                quality="standard",
                n=1,
            )
            
            image_url = response.data[0].url
            image_data = requests.get(image_url).content
            
            os.makedirs("Data/Images", exist_ok=True)
            filename = f"Data/Images/{prompt[:50].replace(' ', '_')}.png"
            
            with open(filename, "wb") as f:
                f.write(image_data)
                
            response = f"Image generated and saved as {filename}"
            print(format_text(response, "green"))
            if self.tts: self.tts.text_to_speech("I've generated the image for you")
            return True
            
        except Exception as e:
            print(format_text(f"Image generation error: {e}", "red"))
            return False

    def solve_math(self, problem: str) -> bool:
        try:
            # Try Wolfram Alpha first
            if self.wolfram_client:
                res = self.wolfram_client.query(problem)
                answer = next(res.results).text
                
                response = f"Solution: {answer}"
                print(format_text(response, "cyan"))
                if self.tts: self.tts.text_to_speech(f"The answer is {answer}")
                return True
            else:
                # Fall back to GPT if Wolfram not available
                if not self.openai_client:
                    print(format_text("No math solver configured", "red"))
                    return False
                
                response = self.openai_client.chat.completions.create(
                    model="gpt-4",
                    messages=[
                        {"role": "system", "content": "You are an expert mathematician. Solve the problem step by step."},
                        {"role": "user", "content": problem}
                    ],
                    temperature=0.3,
                    max_tokens=500
                )
                
                solution = response.choices[0].message.content
                print(format_text(f"Mathematical solution:\n{solution}", "cyan"))
                if self.tts: self.tts.text_to_speech(f"Here's the solution to your math problem")
                return True
                
        except Exception as e:
            print(format_text(f"Math solving error: {e}", "red"))
            return False

    def translate_text(self, text: str, target_lang: str = "es") -> bool:
        try:
            translated = mt.translate(text, target_lang, "auto")
            result = f"Translation ({target_lang}): {translated}"
            print(format_text(result, "cyan"))
            if self.tts: self.tts.text_to_speech(f"Here's the translation in {target_lang}")
            return True
        except Exception as e:
            print(format_text(f"Translation error: {e}", "red"))
            return False

    def code_assistance(self, task: str) -> bool:
        try:
            if not self.openai_client:
                print(format_text("OpenAI API key not configured for code assistance", "red"))
                if self.tts: self.tts.text_to_speech("Code assistance requires OpenAI API key")
                return False
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert programming assistant. Provide clean, efficient code with explanations."},
                    {"role": "user", "content": task}
                ],
                temperature=0.5,
                max_tokens=1000
            )
            
            code = response.choices[0].message.content
            
            # Save to a file
            os.makedirs("Data/Code", exist_ok=True)
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"Data/Code/code_{timestamp}.py"
            
            with open(filename, "w", encoding="utf-8") as f:
                f.write(code)
                
            response = f"Code generated and saved as {filename}"
            print(format_text(response, "green"))
            print(format_text(f"\nCode:\n{code}", "yellow"))
            if self.tts: self.tts.text_to_speech("I've generated the code for you and saved it to a file")
            return True
            
        except Exception as e:
            print(format_text(f"Code assistance error: {e}", "red"))
            return False

# === CHATBOT CORE ===
class Mikey:
    def __init__(self, config):
        self.config = config
        self.tts = TextToSpeech()
        self.memory = MemorySystem()
        self.action_handler = ActionHandler(self.tts, self.memory)
        self.recognizer = None
        self.voice_mode = False
        self.client = Groq(api_key=config['groq_api_key'])
        self.conversation_history = []
        self.last_command_time = time.time()
        self.idle_timeout = 300  # 5 minutes
        
        # Initial greeting
        greeting = self.memory.get_personality_trait("greeting")
        print(format_text(greeting, "cyan"))
        self.tts.text_to_speech(greeting)

    def process_command(self, command: str) -> bool:
        command = command.lower().strip()
        self.last_command_time = time.time()
        
        # Check for idle timeout
        if time.time() - self.last_command_time > self.idle_timeout:
            self.tts.text_to_speech("I'm going idle due to inactivity. Say my name to wake me up.")
            self.voice_mode = False
            return True
        
        # Check for mode switches first
        if command == "voice mode" and not self.voice_mode:
            if self.recognizer is None:
                self.recognizer = SpeechRecognizer()
            self.voice_mode = True
            response = "Voice mode activated. You can speak your commands now."
            print(format_text(response, "blue"))
            self.tts.text_to_speech(response)
            return True
        
        if command == "text mode" and self.voice_mode:
            self.voice_mode = False
            response = "Text mode activated. You can type your commands now."
            print(format_text(response, "blue"))
            self.tts.text_to_speech(response)
            return True
        
        # Exit condition
        if command in ("exit", "quit", "bye", "goodbye"):
            response = random.choice([
                f"Goodbye {config['username']}! Have a great day.",
                "Signing off. Call me if you need anything.",
                "Until next time!",
                "Shutting down. It was a pleasure assisting you."
            ])
            print(format_text(response, "blue"))
            self.tts.text_to_speech(response)
            if self.recognizer:
                self.recognizer.stop_listening()
            pygame.mixer.quit()
            sys.exit(0)
        
        # Check for direct action commands
        action_handled = self._handle_direct_actions(command)
        if action_handled:
            return True
            
        # If no direct command matched, treat as general conversation
        return self.handle_general_conversation(command)

    def _handle_direct_actions(self, command: str) -> bool:
        """Handle direct action commands"""
        # Check memory first
        remembered = self.memory.recall_fact(command)
        if remembered:
            print(format_text(f"I remember: {remembered}", "cyan"))
            self.tts.text_to_speech(f"I remember that {remembered}")
            return True
            
        # Application control
        if command.startswith("open "):
            app = command[5:].strip()
            return self.action_handler.open_app(app)
        
        elif command.startswith("close "):
            app = command[6:].strip()
            return self.action_handler.close_app(app)
            
        elif command == "list apps":
            return self.action_handler.list_running_apps()
            
        # Media control
        elif command.startswith("play "):
            query = command[5:].strip()
            if "youtube" in query:
                return self.action_handler.play_youtube(query.replace("youtube", "").strip())
            else:
                return self.action_handler.play_media(query)
                
        elif command in ("pause", "play", "next track", "previous track"):
            return self.action_handler.control_media(command)
            
        # System control
        elif command in ("lock", "shutdown", "restart", "sleep"):
            return self.action_handler.system_control(command)
            
        elif command in ("mute", "unmute", "volume up", "volume down"):
            return self.action_handler.system_control(command)
            
        elif command == "screenshot":
            return self.action_handler.system_control(command)
            
        # Web & search
        elif command.startswith("search "):
            query = command[7:].strip()
            return self.action_handler.web_search("google", query)
            
        elif command.startswith("youtube "):
            query = command[8:].strip()
            return self.action_handler.web_search("youtube", query)
            
        elif command.startswith("wikipedia "):
            query = command[10:].strip()
            return self.action_handler.web_search("wikipedia", query)
            
        elif command.startswith("wolfram "):
            query = command[8:].strip()
            return self.action_handler.web_search("wolfram", query)
            
        elif command.startswith("go to "):
            url = command[6:].strip()
            return self.action_handler.web_search("url", url)
            
        # Information retrieval
        elif command.startswith("weather "):
            location = command[8:].strip()
            return self.action_handler.get_weather(location)
            
        elif command.startswith("news"):
            category = command[5:].strip() if len(command) > 4 else "general"
            return self.action_handler.get_news(category)
            
        elif command == "joke":
            return self.action_handler.get_joke()
            
        elif command == "quote":
            return self.action_handler.get_quote()
            
        elif command == "system status":
            stats = SystemMonitor.get_system_stats()
            if stats:
                response = "System status:\n" + "\n".join(f"{k}: {v}" for k, v in stats.items())
                print(format_text(response, "cyan"))
                self.tts.text_to_speech("Here's your system status")
                return True
            return False
            
        # Productivity
        elif command.startswith("write "):
            topic = command[6:].strip()
            return self.action_handler.write_content(topic)
            
        elif command.startswith("summarize "):
            text = command[10:].strip()
            return self.action_handler.summarize_text(text)
            
        elif command.startswith("note "):
            content = command[5:].strip()
            return self.action_handler.create_note(content)
            
        elif command.startswith("remind me "):
            parts = command[10:].split(" to ", 1)
            if len(parts) == 2:
                time_part, message = parts
                return self.action_handler.set_reminder(time_part.strip(), message.strip())
            return False
            
        # Computer vision
        elif command == "analyze screen":
            return self.action_handler.recognize_screen()
            
        elif command.startswith("find window "):
            window_name = command[12:].strip()
            return self.action_handler.find_window(window_name)
            
        # Advanced functions
        elif command.startswith("analyze sentiment "):
            text = command[18:].strip()
            return self.action_handler.analyze_sentiment(text)
            
        elif command.startswith("generate image "):
            prompt = command[15:].strip()
            return self.action_handler.generate_image(prompt)
            
        elif command.startswith("solve "):
            problem = command[6:].strip()
            return self.action_handler.solve_math(problem)
            
        elif command.startswith("translate "):
            parts = command[10:].split(" to ", 1)
            if len(parts) == 2:
                text, lang = parts
                return self.action_handler.translate_text(text.strip(), lang.strip())
            return False
            
        elif command.startswith("code "):
            task = command[5:].strip()
            return self.action_handler.code_assistance(task)
            
        # Help command
        elif command == "help":
            self._show_help()
            return True
            
        return False

    def _show_help(self):
        """Display help information"""
        help_text = """
Available Commands:

[APPLICATION CONTROL]
- open [app name] - Open an application
- close [app name] - Close an application
- list apps - Show running applications

[MEDIA CONTROL]
- play [song/video] - Play media
- play youtube [query] - Play on YouTube
- pause/play - Control media playback
- next/previous track - Change tracks

[SYSTEM CONTROL]
- lock - Lock the system
- shutdown - Shut down the computer
- restart - Restart the computer
- sleep - Put system to sleep
- mute/unmute - Toggle audio mute
- volume up/down - Adjust volume
- screenshot - Take screenshot

[WEB & SEARCH]
- search [query] - Web search
- youtube [query] - YouTube search
- wikipedia [query] - Wikipedia search
- wolfram [query] - Wolfram Alpha search
- go to [url] - Open a website

[INFORMATION]
- weather [location] - Get weather
- news [category] - Get news headlines
- joke - Tell a joke
- quote - Get a random quote
- system status - Show system stats

[PRODUCTIVITY]
- write [topic] - Generate content
- summarize [text] - Summarize text
- note [content] - Create a note
- remind me [time] to [task] - Set reminder

[ADVANCED]
- analyze screen - Analyze screen content
- find window [name] - Find and focus window
- analyze sentiment [text] - Analyze text sentiment
- generate image [prompt] - Create AI image
- solve [math problem] - Solve math problem
- translate [text] to [lang] - Translate text
- code [task] - Generate code

[MODES]
- voice mode - Switch to voice input
- text mode - Switch to text input
- exit/quit - Close the assistant
"""
        print(format_text(help_text, "magenta"))
        self.tts.text_to_speech("Here's a list of commands I can execute")

    def handle_general_conversation(self, message: str) -> bool:
        try:
            # Check for memory operations
            if message.lower().startswith("remember that "):
                key = message[13:].split(" is ", 1)[0].strip()
                value = message[13:].split(" is ", 1)[1].strip()
                self.memory.remember_fact(key, value)
                response = self.memory.get_personality_trait("acknowledgment")
                print(format_text(response, "cyan"))
                self.tts.text_to_speech(response)
                return True
                
            if message.lower().startswith("what do you know about "):
                key = message[22:].strip().rstrip("?")
                fact = self.memory.recall_fact(key)
                if fact:
                    response = f"About {key}: {fact}"
                else:
                    response = f"I don't have any information about {key}"
                print(format_text(response, "cyan"))
                self.tts.text_to_speech(response)
                return True
            
            # Add to conversation history
            self.conversation_history.append({"role": "user", "content": message})
            
            # Generate response using Open Ai
            completion = self.client.chat.completions.create(
                model="llama3-70b-8192",
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    *self._get_relevant_history()
                ],
                temperature=0.7,
                max_tokens=1024,
                stream=True
            )

            response = ""
            for chunk in completion:
                if chunk.choices[0].delta.content:
                    response += chunk.choices[0].delta.content

            response = response.strip()
            self.conversation_history.append({"role": "assistant", "content": response})
            self.memory.remember_conversation(message, response)
            
            print(format_text(f"{self.config['assistant_name']}: {response}", "blue"))
            self.tts.text_to_speech(response)
            return True
            
        except Exception as e:
            print(format_text(f"Conversation error: {e}", "red"))
            response = random.choice([
                "I encountered an issue processing that.",
                "My circuits are a bit tangled right now.",
                "I'm having trouble with that request."
            ])
            print(format_text(response, "red"))
            self.tts.text_to_speech(response)
            return False

    def _get_system_prompt(self) -> str:
        """Generate the system prompt for the AI"""
        personality = ", ".join(self.memory.personality["traits"])
        
        return f"""
You are {self.config['assistant_name']}, an advanced AI assistant with a {personality} personality.
You are helping {self.config['username']} with various tasks and conversations.

Key characteristics:
- Always professional yet approachable
- Concise but thorough in explanations
- Use appropriate humor when suitable
- Adapt to user's communication style
- Proactive in offering help
- Maintain context across conversations

Current date: {datetime.datetime.now().strftime('%Y-%m-%d %A %H:%M')}
User's name: {self.config['username']}
Your name: {self.config['assistant_name']}
"""

    def _get_relevant_history(self, max_tokens: int = 2000) -> List[Dict]:
        """Get relevant conversation history within token limit"""
        history = []
        current_length = 0
        
        # Add most recent messages first
        for message in reversed(self.conversation_history[-10:]):  # Last 10 messages max
            msg_content = json.dumps(message)
            if current_length + len(msg_content) <= max_tokens:
                history.insert(0, message)
                current_length += len(msg_content)
            else:
                break
                
        return history

    def run(self):
        """Main execution loop"""
        try:
            clear_screen()
            print_banner()
            
            while True:
                if self.voice_mode:
                    print("\n🎤 Speak now (say 'text mode' to switch)...")
                    command = self.recognizer.recognize_once()
                    if command:
                        print(format_text(f"You said: {command}", "yellow"))
                        self.process_command(command.lower().strip())
                    time.sleep(1)
                else:
                    try:
                        command = input(f"{self.config['username']} >>> ").strip()
                        if not command:
                            continue
                        self.process_command(command)
                    except KeyboardInterrupt:
                        print("\n" + format_text("🛑 Session ended by user", "red"))
                        break
                    except Exception as e:
                        print(format_text(f"Input error: {e}", "red"))
                        continue
        
        except Exception as e:
            print(format_text(f"Fatal error: {e}", "red"))
        finally:
            if self.recognizer:
                self.recognizer.stop_listening()
            pygame.mixer.quit()

# === MAIN EXECUTION ===
if __name__ == "__main__":
    print(format_text(f"🚀 Initializing {config['assistant_name']}...", "cyan"))
    assistant = Mikey(config)
    assistant.run()