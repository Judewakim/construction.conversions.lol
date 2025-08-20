import csv
import pdfplumber
from typing import Dict, Any, List
import json


def extract_pdf_text(file_path: str, max_pages: int = 5) -> Dict[str, Any]:
    """Extract text from PDF using pdfplumber"""
    raw_text = ""
    
    with pdfplumber.open(file_path) as pdf:
        pages_to_process = min(len(pdf.pages), max_pages)
        
        for i in range(pages_to_process):
            page = pdf.pages[i]
            text = page.extract_text()
            if text:
                raw_text += text + "\n"
    
    return {
        "vendor": None,
        "date": None,
        "total": None,
        "lineItems": [],
        "rawText": raw_text.strip()
    }


def extract_csv_data(file_path: str) -> Dict[str, Any]:
    """Parse CSV file and extract data"""
    line_items = []
    raw_text = ""
    
    with open(file_path, 'r', encoding='utf-8') as csvfile:
        # Try to detect delimiter
        sample = csvfile.read(1024)
        csvfile.seek(0)
        sniffer = csv.Sniffer()
        delimiter = sniffer.sniff(sample).delimiter
        
        reader = csv.DictReader(csvfile, delimiter=delimiter)
        
        for row in reader:
            line_items.append(dict(row))
            raw_text += ", ".join(row.values()) + "\n"
    
    return {
        "vendor": None,
        "date": None,
        "total": None,
        "lineItems": line_items,
        "rawText": raw_text.strip()
    }


def process_document(file_path: str, content_type: str) -> Dict[str, Any]:
    """Process document based on content type"""
    if content_type == 'application/pdf':
        return extract_pdf_text(file_path)
    elif content_type == 'text/csv':
        return extract_csv_data(file_path)
    else:
        return {
            "vendor": None,
            "date": None,
            "total": None,
            "lineItems": [],
            "rawText": "Unsupported file type"
        }