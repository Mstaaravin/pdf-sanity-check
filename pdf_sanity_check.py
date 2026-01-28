#!/usr/bin/env python3
import subprocess
import sys
import re
from pathlib import Path

PDFID_CMD = ["python3", "tools/pdfid.py"]

PDFID_KEYS = [
    "JavaScript",
    "JS",
    "Launch",
    "OpenAction",
    "AA",
    "EmbeddedFile"
]

def run(cmd):
    try:
        return subprocess.check_output(cmd, stderr=subprocess.DEVNULL, text=True)
    except subprocess.CalledProcessError:
        return ""

def is_pdf(path):
    out = run(["file", path])
    return "PDF document" in out

def get_metadata(path):
    out = run(["exiftool", path])
    meta = {}
    for line in out.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta

def get_pdfid(pdf_path):
    """
    Run pdfid.py against a PDF file and return a dict with relevant indicators.
    Designed for vendored pdfid.py (Didier Stevens Suite).

    Returns example:
    {
        'PDFHeader': '%PDF-1.6',
        'JavaScript': 0,
        'JS': 0,
        'OpenAction': 0,
        'AA': 0,
        'Launch': 0,
        'EmbeddedFile': 0,
        'XFA': 0,
        'AcroForm': 0,
        'error': None
    }
    """

    result = {
        "PDFHeader": None,
        "JavaScript": 0,
        "JS": 0,
        "OpenAction": 0,
        "AA": 0,
        "Launch": 0,
        "EmbeddedFile": 0,
        "XFA": 0,
        "AcroForm": 0,
        "error": None,
    }

    try:
        proc = subprocess.run(
            PDFID_CMD + [pdf_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
    except Exception as e:
        result["error"] = f"execution failed: {e}"
        return result

    if proc.returncode != 0:
        result["error"] = proc.stderr.strip() or "pdfid execution error"
        return result

    for line in proc.stdout.splitlines():
        line = line.strip()

        # Example: PDF Header: %PDF-1.6
        if line.startswith("PDF Header:"):
            result["PDFHeader"] = line.split(":", 1)[1].strip()
            continue

        # Example: /JavaScript          0
        m = re.match(r"^/(\w+)\s+(\d+)", line)
        if not m:
            continue

        key, value = m.group(1), int(m.group(2))
        if key in result:
            result[key] = value

    return result



def risk_level(pdfid):
    for key in PDFID_KEYS:
        try:
            if int(pdfid.get(key, 0)) > 0:
                return "HIGH"
        except (TypeError, ValueError):
            continue
    return "LOW"



def print_summary(path, meta, pdfid, risk):
    print("\nPDF SECURITY SUMMARY")
    print("=" * 60)
    print(f"File              : {path}")
    print(f"Creator Tool      : {meta.get('Creator Tool', 'Unknown')}")
    print(f"Producer          : {meta.get('Producer', 'Unknown')}")
    print(f"Creation Date     : {meta.get('Create Date', 'Unknown')}")
    print("-" * 60)

    print("Active Content Indicators:")
    for k in PDFID_KEYS:
        print(f"  {k:<15}: {pdfid.get(k, 0)}")

    print("-" * 60)
    print(f"Overall Risk Level: {risk}")
    print("=" * 60)

def main():
    if len(sys.argv) != 2:
        print("Usage: pdf_risk_summary.py <file.pdf>")
        sys.exit(1)

    pdf = sys.argv[1]

    if not Path(pdf).exists():
        print("File not found")
        sys.exit(1)

    if not is_pdf(pdf):
        print("Not a valid PDF file")
        sys.exit(1)

    meta = get_metadata(pdf)
    pdfid = get_pdfid(pdf)
    risk = risk_level(pdfid)

    print_summary(pdf, meta, pdfid, risk)

if __name__ == "__main__":
    main()
