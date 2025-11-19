import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

TEMP_DIR = os.path.join(BASE_DIR, "temp")
UPLOADS_DIR = os.path.join(TEMP_DIR, "uploads")
WORKING_DIR = os.path.join(TEMP_DIR, "working")
RESULTS_DIR = os.path.join(TEMP_DIR, "results")
TARGET_DIR = os.path.join(WORKING_DIR, "target")

# Ensure folders exist
for path in [UPLOADS_DIR, WORKING_DIR, RESULTS_DIR, TARGET_DIR]:
    os.makedirs(path, exist_ok=True)
