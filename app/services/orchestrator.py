import os
import logging
from datetime import datetime

from app.config import UPLOADS_DIR, WORKING_DIR, RESULTS_DIR, TARGET_DIR
from app.services.file_utils import (
    clean_temp_folders, save_uploaded_zip, extract_zip, zip_output_folder
)
from app.services.compare_excel import compare_excel_files
from app.services.compare_pdf import compare_pdf_files


def run_comparison(src1_file, src2_file):
    # 1. Clean temp
    clean_temp_folders()

    # Add logging
    log_path = os.path.join(TARGET_DIR, "comparison.log")
    logging.basicConfig(
        filename=log_path,
        filemode="w",
        level=logging.INFO,
        format="%(asctime)s — %(levelname)s — %(message)s"
    )

    logging.info("===== NEW COMPARISON STARTED =====")

    # 2. Save uploads
    src1_zip = os.path.join(UPLOADS_DIR, "src1.zip")
    src2_zip = os.path.join(UPLOADS_DIR, "src2.zip")
    save_uploaded_zip(src1_file, src1_zip)
    save_uploaded_zip(src2_file, src2_zip)

    logging.info("Uploaded ZIP files saved.")

    # 3. Extract
    src1_dir = os.path.join(WORKING_DIR, "src1")
    src2_dir = os.path.join(WORKING_DIR, "src2")
    os.makedirs(src1_dir, exist_ok=True)
    os.makedirs(src2_dir, exist_ok=True)

    extract_zip(src1_zip, src1_dir)
    extract_zip(src2_zip, src2_dir)

    logging.info("ZIP files extracted.")

    # 4. Run comparisons
    logging.info("Starting Excel comparison...")
    failed_excel = compare_excel_files(src1_dir, src2_dir, TARGET_DIR)

    logging.info("Starting PDF comparison...")
    failed_pdf = compare_pdf_files(src1_dir, src2_dir, TARGET_DIR)

    total_failures = failed_excel + failed_pdf

    logging.info(f"Comparison completed. Total failures: {total_failures}")

    # 5. Zip output
    result_zip_path = os.path.join(RESULTS_DIR, "comparison_result.zip")
    zip_output_folder(result_zip_path)

    logging.info("Output ZIP created.")

    return result_zip_path, total_failures
