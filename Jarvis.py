# required modules
# NOTE: This assistant is Windows-focused (uses os.startfile and PyAudio via SpeechRecognition).
import platform
import pyttsx3
import wikipedia
import speech_recognition as sr
import webbrowser
import datetime
import os
import sys
import pyautogui
import json
import shutil





# voice
engine = pyttsx3.init()
voices = engine.getProperty('voices')
engine.setProperty('voices', voices[0].id)


# speak
def speak(audio):
    # avoid repeating long prompts while the engine is still speaking
    try:
        engine.stop()
    except Exception:
        pass
    engine.say(str(audio))
    engine.runAndWait()



class Jarvis:
    def __init__(self):
        base = os.path.dirname(__file__)
        self.notes_path = os.path.join(base, "notes.json")
        self.reminders_path = os.path.join(base, "reminders.json")
        self._ensure_json_files()

    # wish
    def wishMe(self):
        hour = int(datetime.datetime.now().hour)
        if 0 <= hour < 12:
            speak("Good Morning SIR")
        elif 12 <= hour < 18:
            speak("Good Afternoon SIR")
        else:
            speak('Good Evening SIR')

    # command from user
    def takeCommand(self):
        r = sr.Recognizer()
        with sr.Microphone() as source:
            print('Listening...')
            r.pause_threshold = 1
            r.energy_threshold = 494
            r.adjust_for_ambient_noise(source, duration=1.5)
            audio = r.listen(source)

        try:
            print('Recognizing..')
            query = r.recognize_google(audio, language='en-in')
            print(f'User said: {query}\n')
        except Exception:
            print('Say that again please...')
            return 'None'

        return query

    def _ensure_json_files(self):
        if not os.path.exists(self.notes_path):
            with open(self.notes_path, "w", encoding="utf-8") as f:
                json.dump({"notes": []}, f)
        if not os.path.exists(self.reminders_path):
            with open(self.reminders_path, "w", encoding="utf-8") as f:
                json.dump({"reminders": []}, f)

    def _load(self, path, default):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default

    def _save(self, path, data):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ----------------- Advanced features -----------------
    def add_note(self, text):
        data = self._load(self.notes_path, {"notes": []})
        data["notes"].append({
            "text": text,
            "created_at": datetime.datetime.now().isoformat(timespec='seconds')
        })
        self._save(self.notes_path, data)
        speak("Note saved SIR")

    def list_notes(self):
        data = self._load(self.notes_path, {"notes": []})
        notes = data.get("notes", [])
        if not notes:
            speak("No notes found")
            return
        speak(f"You have {len(notes)} notes")
        for n in notes[-3:]:
            speak(n.get("text", ""))

    def set_reminder(self, time_hhmm, message):
        # time_hhmm: HH:MM (24h)
        try:
            hh, mm = time_hhmm.strip().split(":")
            hh = int(hh)
            mm = int(mm)
            if not (0 <= hh <= 23 and 0 <= mm <= 59):
                raise ValueError
        except Exception:
            speak("Invalid time format. Use HH:MM")
            return

        now = datetime.datetime.now()
        target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if target <= now:
            target = target + datetime.timedelta(days=1)

        data = self._load(self.reminders_path, {"reminders": []})
        data["reminders"].append({
            "at": target.isoformat(),
            "message": message,
            "fired": False
        })
        self._save(self.reminders_path, data)
        speak("Reminder set SIR")

    def check_reminders(self):
        data = self._load(self.reminders_path, {"reminders": []})
        changed = False
        now = datetime.datetime.now()
        for r in data.get("reminders", []):
            if r.get("fired"):
                continue
            try:
                at = datetime.datetime.fromisoformat(r["at"])
            except Exception:
                continue
            if at <= now:
                speak(f"Reminder: {r.get('message', '')}")
                r["fired"] = True
                changed = True
        if changed:
            self._save(self.reminders_path, data)

    def clipboard_read(self):
        try:
            text = pyautogui.paste()
            if not text:
                speak("Clipboard is empty")
                return
            speak("Clipboard says")
            speak(text[:300])
        except Exception:
            speak("I could not read clipboard")

    def file_search(self, keyword):
        # searches in current directory (fast)
        root = os.path.abspath(os.path.dirname(__file__))
        matches = []
        try:
            for dirpath, _, filenames in os.walk(root):
                for fn in filenames:
                    if keyword.lower() in fn.lower():
                        matches.append(os.path.join(dirpath, fn))
                    if len(matches) >= 10:
                        break
                if len(matches) >= 10:
                    break
        except Exception:
            matches = []

        if not matches:
            speak("No matching files found")
            return

        speak(f"Found {len(matches)} files")
        for m in matches[:5]:
            speak(os.path.basename(m))

    def open_file(self, filename_part: str):
        root = os.path.abspath(os.path.dirname(__file__))
        try:
            for dirpath, _, filenames in os.walk(root):
                for fn in filenames:
                    if filename_part.lower() in fn.lower():
                        full = os.path.join(dirpath, fn)
                        os.startfile(full)
                        speak("Opening file")
                        return
        except Exception:
            pass
        speak("File not found")

    def system_status(self):
        try:
            os_name = platform.system()
            py_ver = platform.python_version()
            speak(f"System {os_name}. Python {py_ver}")
        except Exception:
            speak("Unable to get system status")

    def disk_space(self):
        try:
            total, free, used = shutil.disk_usage(os.path.abspath(os.sep))
            # Speak in GB
            speak(f"Disk free {free/1024/1024/1024:.1f} gigabytes")
        except Exception:
            speak("Unable to get disk space")




    # ----------------- Router -----------------
    def execute_query(self, query: str):
        q = query.lower().strip()

        # --- advanced reminders/notes/clipboard/files ---
        if q in ("enable command mode", "command mode on"):
            self.command_mode = True
            speak("Command mode enabled")
            return

        if q in ("disable command mode", "command mode off"):
            self.command_mode = False
            speak("Command mode disabled")
            return

        if q.startswith("remind me at "):
            # format: remind me at HH:MM <message>
            rest = q.replace("remind me at ", "", 1).strip()
            parts = rest.split(" ", 1)
            if len(parts) < 2:
                speak("Tell me the message too")
                return
            hhmm = parts[0]
            message = parts[1]
            self.set_reminder(hhmm, message)
            return

        if "show notes" in q or q == "list notes":
            self.list_notes()
            return

        if q.startswith("note that "):
            self.add_note(q.replace("note that ", "", 1))
            return

        if "read clipboard" in q:
            self.clipboard_read()
            return

        if q.startswith("search files "):
            self.file_search(q.replace("search files ", "", 1))
            return

        if "wikipedia" in q:
            speak('Searching Wikipedia....')
            topic = q.replace('wikipedia', '').strip()
            if not topic:
                speak('Tell me what to search on Wikipedia')
                return
            results = wikipedia.summary(topic, sentences=4)
            speak('According to Wikipedia')
            speak(results)
            return

        # --- basic web/app commands (kept from your file) ---
        # Day-to-day quick opens
        if 'open youtube' in q:
            webbrowser.open("youtube.com")
            speak("youtube opened SIR")

        elif 'open amazon' in q:
            webbrowser.open('https://amazon.com')
            speak("amazon opened SIR")

        elif 'open google' in q:
            webbrowser.open('https://google.com')
            speak("google opened SIR")

        elif 'open stackoverflow' in q:
            webbrowser.open('https://stackoverflow.com')
            speak("stackoverflow opened SIR")

        elif 'github' in q:
            webbrowser.open('https://github.com')
            speak("github opened SIR")

        elif 'chatgpt' in q:
            webbrowser.open('https://chatgpt.com/')
            speak("chatgpt opened SIR")

        elif 'the time' in q:
            strTime = datetime.datetime.now().strftime("%H:%M:%S")
            speak(f"Sir, the time is {strTime}")

        elif 'open notepad' in q:
            os.startfile("C:\\Windows\\notepad.exe")
            speak("notepad opened SIR")

        elif 'open whatsapp' in q:
            webbrowser.open('https://web.whatsapp.com')
            speak("whatsapp opened SIR")

        elif 'instagram' in q:
            webbrowser.open('https://instagram.com')
            speak("instagram opened SIR")

        elif 'facebook' in q:
            webbrowser.open('https://facebook.com')
            speak("facebook opened SIR")

        elif 'flipkart' in q:
            webbrowser.open('https://www.flipkart.com/')
            speak("flipkart opened SIR")

        elif 'open code' in q:
            if sys.platform == "win32":
                os.startfile(
                    "C:\\Users\\dhyey\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe")

        elif 'your master' in q:
            speak('Dhyey is my master. He created me couple of days ago')

        elif 'your name' in q:
            speak('My name is JARVIS')

        elif 'who made you' in q:
            speak('I was created by my AI master in 2026')

        elif 'stands for' in q:
            speak('J.A.R.V.I.S stands for JUST A RATHER VERY INTELLIGENT SYSTEM')

        elif 'your friends' in q:
            speak('My friends are Google assistant amazon alexa apple siri')

        elif 'introduction' in q:
            speak("allowed me to introduce my self i am jarvis a virtual artificial intelligence and i'm here to assist you with a variety of tasks as best i can 24 hours a day 7 days a week")

        # --- additional app + website quick opens (hackathon-ready) ---
        elif 'open gmail' in q:
            webbrowser.open('https://mail.google.com')
            speak('Gmail opened SIR')

        elif 'open drive' in q:
            webbrowser.open('https://drive.google.com')
            speak('Google Drive opened SIR')

        elif 'open docs' in q:
            webbrowser.open('https://docs.google.com')
            speak('Google Docs opened SIR')

        elif 'open sheets' in q:
            webbrowser.open('https://sheets.google.com')
            speak('Google Sheets opened SIR')

        elif 'open slides' in q:
            webbrowser.open('https://slides.google.com')
            speak('Google Slides opened SIR')

        elif 'open reddit' in q:
            webbrowser.open('https://reddit.com')
            speak('Reddit opened SIR')

        elif 'open quora' in q:
            webbrowser.open('https://quora.com')
            speak('Quora opened SIR')

        elif 'open imdb' in q:
            webbrowser.open('https://imdb.com')
            speak('IMDb opened SIR')

        elif 'open netflix' in q:
            webbrowser.open('https://netflix.com')
            speak('Netflix opened SIR')

        elif 'open amazon prime' in q or 'open prime video' in q:
            webbrowser.open('https://www.primevideo.com')
            speak('Prime Video opened SIR')

        elif 'open spotify' in q:
            webbrowser.open('https://open.spotify.com')
            speak('Spotify opened SIR')

        elif 'open soundcloud' in q:
            webbrowser.open('https://soundcloud.com')
            speak('SoundCloud opened SIR')

        elif 'open pinterest' in q:
            webbrowser.open('https://pinterest.com')
            speak('Pinterest opened SIR')

        elif 'open twitter' in q or 'open x' in q:
            webbrowser.open('https://twitter.com')
            speak('Twitter opened SIR')

        elif 'open linkedin' in q:
            webbrowser.open('https://linkedin.com')
            speak('LinkedIn opened SIR')

        elif 'open stackexchange' in q:
            webbrowser.open('https://stackexchange.com')
            speak('StackExchange opened SIR')

        elif 'open translate' in q:
            webbrowser.open('https://translate.google.com')
            speak('Translator opened SIR')

        elif 'open maps' in q:
            webbrowser.open('https://google.com/maps')
            speak('Google Maps opened SIR')

        elif 'open weather' in q:
            webbrowser.open('https://www.google.com/search?q=weather')
            speak('Weather opened SIR')

        elif 'open wikipedia' in q:
            webbrowser.open('https://wikipedia.org')
            speak('Wikipedia opened SIR')

        elif 'open youtube studio' in q:
            webbrowser.open('https://studio.youtube.com')
            speak('YouTube Studio opened SIR')

        elif 'open gmail app' in q or 'open email' in q:
            webbrowser.open('https://mail.google.com')
            speak('Email opened SIR')

        elif 'open chess.com' in q:
            webbrowser.open('https://chess.com')
            speak('Chess.com opened SIR')

        elif 'open codepen' in q:
            webbrowser.open('https://codepen.io')
            speak('CodePen opened SIR')

        elif 'open canva' in q:
            webbrowser.open('https://canva.com')
            speak('Canva opened SIR')

        elif 'open figma' in q:
            webbrowser.open('https://figma.com')
            speak('Figma opened SIR')

        elif 'open drive docs' in q:
            webbrowser.open('https://docs.google.com')
            speak('Docs opened SIR')

        # google search
        elif q.startswith('search '):
            search_term = q.replace('search ', '', 1).strip()
            if not search_term:
                speak('What do you want to search for?')
                return
            url = 'https://google.com/search?q=' + search_term
            webbrowser.open(url)
            speak('Here is what I found for ' + search_term)

        elif q == 'search':
            speak('What do you want to search for?')
            search_term = self.takeCommand().lower().strip()
            url = 'https://google.com/search?q=' + search_term
            webbrowser.open(url)
            speak('Here is what I found for ' + search_term)

        elif 'sleep' in q or 'exit jarvis' in q:
            speak('Going to sleep SIR')
            sys.exit()

        else:
            # unknown
            speak("I did not understand that SIR")
        

if __name__ == "__main__":
    bot = Jarvis()
    speak('I am JARVIS. Please tell me how can I help you SIR?')
    bot.wishMe()

    while True:
        bot.check_reminders()
        query = bot.takeCommand()
        if not query:
            continue

        if not query or query == 'None':
            continue
        bot.execute_query(query)

