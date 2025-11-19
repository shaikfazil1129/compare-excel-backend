import logging
import os

import openpyxl
import pandas as pd
from openpyxl.styles import PatternFill, Font
from app.services.file_utils import extract_batch, delete_if_exists, find_files, sha256_of_file


def compare_excel_files(src1_dir, src2_dir, target_folder):
    failed_files_count = 0

    # Find all Excel files in both source folders
    files1 = find_files(src1_dir, ".xlsx")
    files2 = find_files(src2_dir, ".xlsx")

    # Find common relative paths
    common_paths = set(files1.keys()) & set(files2.keys())

    # Log missing file cases
    unmatched_src1 = set(files1.keys()) - common_paths
    unmatched_src2 = set(files2.keys()) - common_paths

    for p in unmatched_src1:
        logging.info(f"{src1_dir} - Missing matching file in src2 for: {p}")
        failed_files_count += 1

    for p in unmatched_src2:
        logging.info(f"{src2_dir} - Missing matching file in src1 for: {p}")
        failed_files_count += 1

    # Build file pairs
    file_pairs = []
    for rel_path in common_paths:
        fileA = files1[rel_path]
        fileB = files2[rel_path]
        batch = extract_batch(os.path.basename(rel_path))
        file_pairs.append((fileA, fileB, batch, rel_path))

    # Process each pair
    for fileA, fileB, batch, rel_path in file_pairs:
        logging.info(f"Comparing Excel batch {batch}: {fileA} vs {fileB}")

        shaA = sha256_of_file(fileA)
        shaB = sha256_of_file(fileB)

        if shaA == shaB:
            logging.info(f"Skipping {fileA} and {fileB}: files are identical (SHA-256 match).")
            continue

        # Output file
        output_file = os.path.join(target_folder, f"comparison-{batch}.xlsx")
        delete_if_exists(output_file)

        # Read workbooks
        try:
            xlsA = pd.ExcelFile(fileA)
            xlsB = pd.ExcelFile(fileB)
            dataA_all = {sheet: xlsA.parse(sheet) for sheet in xlsA.sheet_names}
            dataB_all = {sheet: xlsB.parse(sheet) for sheet in xlsB.sheet_names}
        except Exception as e:
            logging.error(f"Error reading Excel: {fileA}, {fileB}, {e}")
            failed_files_count += 1
            continue

        sheetsA = xlsA.sheet_names
        sheetsB = xlsB.sheet_names
        max_sheets = min(len(sheetsA), len(sheetsB))

        sheet_diff_map = {}
        output_data = {}

        # Compare sheets
        for index in range(max_sheets):
            sheetA = sheetsA[index]
            sheetB = sheetsB[index]

            logging.info(f"Comparing sheets: {sheetA} vs {sheetB}")

            dfA = dataA_all[sheetA]
            dfB = dataB_all[sheetB]

            if dfA.empty or dfB.empty:
                logging.warning(f"Sheet {sheetA} or {sheetB} is empty. Skipping.")
                continue

            # Align headers
            for header in dfA.columns:
                if header not in dfB.columns:
                    dfB[header] = pd.NA

            row_count = max(len(dfA), len(dfB))
            output_rows = []
            cell_diffs = {}

            for i in range(row_count):
                rowA = dfA.iloc[i] if i < len(dfA) else pd.Series([None] * len(dfA.columns), index=dfA.columns)
                rowB = dfB.iloc[i] if i < len(dfB) else pd.Series([None] * len(dfA.columns), index=dfA.columns)

                diff_details = []
                diff_cols = []
                row_dict = {}

                for col in dfA.columns:
                    valA = rowA[col]
                    valB = rowB[col]

                    row_dict[col] = valB

                    if (pd.isna(valA) and pd.isna(valB)):
                        continue
                    if pd.isna(valA) or pd.isna(valB) or valA != valB:
                        diff_details.append(f"{col}: A='{valA}', B='{valB}'")
                        diff_cols.append(col)

                if diff_details:
                    cell_diffs[i] = diff_cols

                row_dict["Difference"] = "; ".join(diff_details) if diff_details else None
                output_rows.append(row_dict)

            if output_rows and cell_diffs:
                df_out = pd.DataFrame(output_rows)
                output_data[sheetB] = df_out
                sheet_diff_map[sheetB] = {
                    "CellDifferences": cell_diffs,
                    "Headers": dfA.columns.tolist()
                }

        # Write all sheets
        # if output_data:
        #     with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
        #         for sheet_name, df_out in output_data.items():
        #             df_out.to_excel(writer, sheet_name=sheet_name, index=False)
        #
        # # Highlight differences
        # if output_data:
        #     try:
        #         wb = openpyxl.load_workbook(output_file)
        #         for sheet_name, info in sheet_diff_map.items():
        #             ws = wb[sheet_name]
        #             headers = info["Headers"]
        #             diffs = info["CellDifferences"]
        #             col_map = {h: i + 1 for i, h in enumerate(headers)}
        #
        #             for row_idx, cols in diffs.items():
        #                 for col in cols:
        #                     cell = ws.cell(row=row_idx + 2, column=col_map[col])
        #                     cell.fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
        #                     cell.font = Font(bold=True)
        #
        #         wb.save(output_file)
        #     except Exception as e:
        #         logging.error(f"Error highlighting Excel: {e}")
        #         failed_files_count += 1
        # --- Write all output sheets in one go ---
        if output_data:
            file_exists = os.path.exists(output_file)
            if file_exists:
                try:
                    wb = openpyxl.load_workbook(output_file)
                except Exception:
                    logging.warning(f"{output_file} is not a valid Excel file. Recreating.")
                    os.remove(output_file)
                    file_exists = False
                    wb = None
            else:
                wb = None

            with pd.ExcelWriter(output_file, engine='openpyxl', mode='a' if file_exists else 'w') as writer:
                for sheet_name, df_output in output_data.items():
                    if file_exists and sheet_name in writer.book.sheetnames:
                        std = writer.book[sheet_name]
                        writer.book.remove(std)
                    df_output.to_excel(writer, sheet_name=sheet_name, index=False)
            logging.info(f"Written all differences to {output_file}")

        # --- Apply highlights once per file ---
        if sheet_diff_map:
            try:
                wb = openpyxl.load_workbook(output_file)
            except Exception as e:
                logging.error(f"Could not open output workbook for highlighting: {output_file}. Error: {e}")
                # mark this pair as failed and continue to next file pair
                failed_files_count += 1
            else:
                for sheet_name, sheet_info in sheet_diff_map.items():
                    ws = wb[sheet_name]
                    headers = sheet_info['Headers']
                    cell_differences = sheet_info['CellDifferences']
                    col_map = {header: idx + 1 for idx, header in enumerate(headers)}
                    for row_index, cols_changed in cell_differences.items():
                        for col_name in cols_changed:
                            excel_row = row_index + 2
                            excel_col = col_map[col_name]
                            cell = ws.cell(row=excel_row, column=excel_col)
                            cell.fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
                            cell.font = Font(bold=True)
                try:
                    wb.save(output_file)
                    logging.info(f"Highlighted differences in {output_file}")
                except Exception as e:
                    logging.error(f"Failed to save highlighted workbook {output_file}: {e}")
                    failed_files_count += 1

    return failed_files_count