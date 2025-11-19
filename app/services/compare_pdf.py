import os
import logging
import hashlib
import fitz

from app.services.compare_excel import find_files, extract_batch, sha256_of_file
from app.services.file_utils import delete_if_exists


def compare_pdf_files(src1_dir, src2_dir, target_folder):
    failed_files = 0

    # Find PDF files
    files1 = find_files(src1_dir, ".pdf")
    files2 = find_files(src2_dir, ".pdf")

    common_paths = set(files1.keys()) & set(files2.keys())

    missing1 = set(files1.keys()) - common_paths
    missing2 = set(files2.keys()) - common_paths

    for p in missing1:
        logging.info(f"Missing in src2: {p}")
        failed_files += 1
    for p in missing2:
        logging.info(f"Missing in src1: {p}")
        failed_files += 1

    # Compare pairs
    for rel_path in common_paths:
        fileA = files1[rel_path]
        fileB = files2[rel_path]
        batch = extract_batch(os.path.basename(rel_path))

        logging.info(f"Comparing PDFs {fileA} vs {fileB}")

        shaA = sha256_of_file(fileA)
        shaB = sha256_of_file(fileB)

        if shaA == shaB:
            continue

        try:
            docA = fitz.open(fileA)
            docB = fitz.open(fileB)
        except Exception as e:
            logging.error(f"Cannot open PDF: {e}")
            failed_files += 1
            continue

        mismatches = []

        for page_num in range(len(docB)):
            try:
                pageA = docA[page_num] if page_num < len(docA) else None
                pageB = docB[page_num]

                wordsA = pageA.get_text("words") if pageA else []
                wordsB = pageB.get_text("words") or []

                min_words = min(len(wordsA), len(wordsB))

                for i in range(min_words):
                    try:
                        wordA = wordsA[i][4]
                        wordB = wordsB[i][4]
                    except:
                        continue

                    if wordA != wordB:
                        x0, y0, x1, y1 = wordsB[i][:4]
                        rect = fitz.Rect(x0, y0, x1, y1)
                        pageB.add_highlight_annot(rect)
                        mismatches.append(f"Page {page_num+1}, Word {i+1}: A={wordA} | B={wordB}")

                # extra words in B
                for i in range(min_words, len(wordsB)):
                    x0, y0, x1, y1 = wordsB[i][:4]
                    rect = fitz.Rect(x0, y0, x1, y1)
                    pageB.add_highlight_annot(rect)
                    text = wordsB[i][4] if len(wordsB[i]) > 4 else ""
                    mismatches.append(f"Page {page_num+1}, Word {i+1}: A=<none> | B={text}")

            except Exception as e:
                logging.error(f"PDF page error: {e}")
                continue

        # Add summary page
        if mismatches:
            summary = "Summary of Mismatches:\n\n" + "\n".join(mismatches)
            try:
                page = docB.new_page(-1)
                page.insert_text((72, 72), summary, fontsize=10)
            except Exception as e:
                logging.error(f"Cannot add summary page: {e}")

        output_file = os.path.join(target_folder, f"comparison-{batch}.pdf")
        delete_if_exists(output_file)

        try:
            docB.save(output_file)
        except Exception as e:
            logging.error(f"Cannot save PDF: {e}")
            failed_files += 1

        docA.close()
        docB.close()

    return failed_files
