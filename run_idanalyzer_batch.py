import csv
from pathlib import Path
from idanalyzer_check import idanalyzer_scan

INPUT_DIR = Path("inputs")
OUTPUT_DIR = Path("out/processed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CSV_PATH = OUTPUT_DIR / "idanalyzer_results.csv"

def main():
    image_paths = list(INPUT_DIR.glob("*.*"))
    rows = []

    for image_path in image_paths:
        print(f"Scanning: {image_path.name}")
        row, error = idanalyzer_scan(image_path)
        row["filename"] = image_path.name
        row["error"] = error
        rows.append(row)

        # Move file to processed folder
        dest = OUTPUT_DIR / image_path.name
        image_path.rename(dest)

    # Write to CSV
    if rows:
        with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

if __name__ == "__main__":
    main()