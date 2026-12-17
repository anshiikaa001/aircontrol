import speech_recognition as sr
import os
import webbrowser

def listen_command():
    r = sr.Recognizer()

    with sr.Microphone() as source:
        print("Listening...")
        audio = r.listen(source)

    try:
        command = r.recognize_google(audio).lower()
        print("You said:", command)
        return command
    except:
        return ""

def execute_command(command):
    if "open chrome" in command:
        os.system("start chrome")

    elif "open notepad" in command:
        os.system("notepad")

    elif "open youtube" in command:
        webbrowser.open("https://www.youtube.com")