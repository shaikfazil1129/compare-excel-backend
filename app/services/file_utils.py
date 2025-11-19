import logging
import os
import shutil
import zipfile
from app.config import UPLOADS_DIR, WORKING_DIR, RESULTS_DIR, TARGET_DIR

import hashlib
import logging
import os


def find_files(root_dir, extension):
    """
    Recursively finds all files with a given extension and returns a map of
    {relative_path: full_path}.
    """
    file_map = {}
    for dirpath, _, filenames in os.walk(root_dir):
        # Skip empty directories
        if not filenames:
            continue

        for filename in filenames:
            if filename.lower().endswith(extension):
                full_path = os.path.join(dirpath, filename)
                # This relative_path is the new "key"
                # e.g., "7021\report-1.xlsx"
                relative_path = os.path.relpath(full_path, root_dir)
                file_map[relative_path] = full_path
    return file_map

def extract_batch(filename):
    # match = re.search(r'(\d{3}-\d{3}-\d{2}-\d{3})', filename)
    # if match:
    #     return match.group(1)
    # match = re.search(r'(\d+)', filename)
    # if match:
    #     return match.group(1)
    return os.path.splitext(filename)[0].lower()

def sha256_of_file(filepath):
    """Compute SHA-256 hash of a file."""
    hash_sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_sha256.update(chunk)
    return hash_sha256.hexdigest()

def delete_if_exists(filepath):
    """Delete the file at 'filepath' if it already exists."""
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
            logging.info(f"Existing file deleted: {filepath}")
    except Exception as e:
        logging.error(f"Failed to delete existing file {filepath}: {e}")

def clean_temp_folders():
    """Deletes everything inside temp/uploads, temp/working, temp/results."""
    for folder in [UPLOADS_DIR, WORKING_DIR, RESULTS_DIR]:
        if os.path.exists(folder):
            shutil.rmtree(folder)
        os.makedirs(folder, exist_ok=True)

    # recreate target folder inside working
    os.makedirs(TARGET_DIR, exist_ok=True)

def save_uploaded_zip(file, save_path):
    """Saves uploaded zip file to disk."""
    with open(save_path, "wb") as f:
        f.write(file.file.read())

def extract_zip(zip_path, extract_to):
    """Extracts a ZIP file to specified directory."""
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(extract_to)

def zip_output_folder(output_zip_path):
    base_path = output_zip_path.replace(".zip", "")
    shutil.make_archive(base_path, 'zip', TARGET_DIR)

