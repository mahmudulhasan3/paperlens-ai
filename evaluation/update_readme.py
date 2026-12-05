from pathlib import Path

REPORT_FILE = Path(__file__).resolve().parent / "results.md"


def main():
    # Read the evaluation report
    with open(REPORT_FILE, encoding="utf-8") as f:
        report = f.read()

    # Adjust heading levels
    lines = []

    for line in report.split("\n"):
        if line.startswith("# "):
            continue

        if line.startswith("## "):
            line = "#" + line

        lines.append(line)

    updated_report = "\n".join(lines).strip() + "\n"

    # Save the updated report
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(updated_report)

    print("Evaluation report updated:", REPORT_FILE)


if __name__ == "__main__":
    main()
