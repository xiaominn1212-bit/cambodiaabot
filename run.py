import os
import subprocess
import sys
import threading

def run_bot():
    subprocess.run([sys.executable, "bot.py"])

def run_admin():
    subprocess.run([sys.executable, "admin.py"])

if __name__ == "__main__":
    t1 = threading.Thread(target=run_bot, daemon=True)
    t2 = threading.Thread(target=run_admin, daemon=True)
    t1.start()
    t2.start()
    t1.join()
    t2.join()
