import tkinter as tk
from tkinter import scrolledtext
import sqlite3
import threading
import time

DB_NAME = "health_kbs.db"
def init_database():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS diseases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS symptoms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        disease_id INTEGER,
        symptom TEXT,
        FOREIGN KEY (disease_id) REFERENCES diseases(id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS treatments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        disease_id INTEGER,
        medicine TEXT,
        precaution TEXT,
        FOREIGN KEY (disease_id) REFERENCES diseases(id)
    )
    """)

    conn.commit()
    conn.close()


def insert_sample_data():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("DELETE FROM diseases")
    cursor.execute("DELETE FROM symptoms")
    cursor.execute("DELETE FROM treatments")

    diseases = {
        "Flu": {
            "symptoms": ["fever", "cough", "headache", "fatigue"],
            "medicine": "Panadol (Paracetamol), Brufen (Ibuprofen), Oseltamivir (if prescribed)",
            "precaution": "Rest, warm fluids, mask if contagious, avoid public contact"
        },
        "Common Cold": {
            "symptoms": ["cough", "sneezing", "sore throat"],
            "medicine": "Panadol Cold & Flu, Rigix (Cetirizine), Actifed syrup",
            "precaution": "Steam inhalation, warm saline gargles, rest"
        },
        "Malaria": {
            "symptoms": ["fever", "chills", "sweating", "headache"],
            "medicine": "Artemether/Lumefantrine, Chloroquine (doctor prescribed)",
            "precaution": "Mosquito nets, repellents, avoid stagnant water"
        },
        "Migraine": {
            "symptoms": ["headache", "nausea", "sensitivity"],
            "medicine": "Brufen (Ibuprofen), Sumatriptan (if prescribed)",
            "precaution": "Avoid bright light, stress control, proper sleep"
        }
    }

    for disease, info in diseases.items():
        cursor.execute("INSERT OR IGNORE INTO diseases (name) VALUES (?)", (disease,))
        cursor.execute("SELECT id FROM diseases WHERE name = ?", (disease,))
        disease_id = cursor.fetchone()[0]

        for symptom in info["symptoms"]:
            cursor.execute(
                "INSERT INTO symptoms (disease_id, symptom) VALUES (?, ?)",
                (disease_id, symptom)
            )

        cursor.execute(
            "INSERT INTO treatments (disease_id, medicine, precaution) VALUES (?, ?, ?)",
            (disease_id, info["medicine"], info["precaution"])
        )

    conn.commit()
    conn.close()

def generate_response(user_message):

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    user_message = user_message.lower()

    cursor.execute("SELECT symptom FROM symptoms")
    all_symptoms = {row[0].lower() for row in cursor.fetchall()}
    mentioned = {word for word in user_message.split() if word in all_symptoms}

    if not mentioned:
        conn.close()
        return "Please describe symptoms like fever, cough, headache."

    cursor.execute("SELECT id, name FROM diseases")
    diseases = cursor.fetchall()
    reply = f"I detected symptoms: {', '.join(mentioned)}\n\n"

    found = False

    for disease_id, disease_name in diseases:
        cursor.execute("SELECT symptom FROM symptoms WHERE disease_id = ?", (disease_id,))
        required = {row[0].lower() for row in cursor.fetchall()}

        if mentioned.intersection(required):
            cursor.execute("""
                SELECT medicine, precaution 
                FROM treatments WHERE disease_id = ?
            """, (disease_id,))
            treatment = cursor.fetchone()

            if treatment:
                medicine, precaution = treatment
                reply += f"🔹 Possible Condition: {disease_name}\n"
                reply += f"   💊 Medicine: {medicine}\n"
                reply += f"   🛡 Precaution: {precaution}\n\n"
                found = True

    conn.close()

    if not found:
        return "Symptoms detected but no strong match found."

    reply += "\n⚠ This system is for educational purposes only."
    return reply
class HealthChatbot:

    def __init__(self, root):
        self.root = root
        self.root.title("🩺 Health Knowledge Base Chatbot")
        self.root.geometry("750x600")
        self.root.configure(bg="#1e1e1e")

        header = tk.Label(root, text="Health AI Assistant",
                          bg="#121212", fg="white",
                          font=("Helvetica", 16, "bold"),
                          pady=10)
        header.pack(fill="x")

        self.chat_area = scrolledtext.ScrolledText(
            root, wrap="word",
            bg="#2b2b2b", fg="white",
            font=("Arial", 12),
            insertbackground="white"
        )
        self.chat_area.pack(padx=10, pady=10, fill="both", expand=True)
        self.chat_area.config(state="disabled")

        entry_frame = tk.Frame(root, bg="#1e1e1e")
        entry_frame.pack(fill="x", padx=10, pady=5)

        self.entry = tk.Entry(entry_frame,
                              bg="#3a3a3a", fg="white",
                              font=("Arial", 12),
                              insertbackground="white")
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry.bind("<Return>", lambda event: self.send_message())

        send_btn = tk.Button(entry_frame, text="Send",
                             bg="#4CAF50", fg="white",
                             font=("Arial", 11, "bold"),
                             command=self.send_message)
        send_btn.pack(side="right")

        self.add_message("Bot", "Hello! Describe your symptoms.")

    def add_message(self, sender, message):
        self.chat_area.config(state="normal")
        self.chat_area.insert(tk.END, f"{sender}: {message}\n\n")
        self.chat_area.config(state="disabled")
        self.chat_area.yview(tk.END)

    def send_message(self):
        user_message = self.entry.get().strip()
        if not user_message:
            return

        self.add_message("You", user_message)
        self.entry.delete(0, tk.END)

        threading.Thread(
            target=self.bot_reply,
            args=(user_message,),
            daemon=True
        ).start()

    def bot_reply(self, user_message):
        self.add_message("Bot", "Typing...")
        time.sleep(1)

        response = generate_response(user_message)

        self.chat_area.config(state="normal")
        self.chat_area.delete("end-3l", "end-1l")
        self.chat_area.config(state="disabled")

        self.add_message("Bot", response)



if __name__ == "__main__":
    init_database()
    insert_sample_data()

    root = tk.Tk()
    app = HealthChatbot(root)
    root.mainloop()
