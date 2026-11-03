"""Document loader for PDF, Excel, and CSV files for Zoro RAG pipeline."""

from pathlib import Path
from typing import Any, Dict, List
import pandas as pd
from pypdf import PdfReader


def load_pdf(file_path: Path) -> List[Dict[str, Any]]:
    """Extract text from a PDF file page-by-page, keeping page numbers as metadata."""
    documents: List[Dict[str, Any]] = []
    file_name = file_path.name

    with open(file_path, "rb") as f:
        reader = PdfReader(f)
        for page_idx, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            page_text = page_text.strip()
            if not page_text:
                continue

            documents.append(
                {
                    "text": page_text,
                    "metadata": {
                        "file_name": file_name,
                        "source_type": "pdf",
                        "page": page_idx + 1,
                    },
                }
            )

    return documents


def load_excel(file_path: Path) -> List[Dict[str, Any]]:
    """Read every sheet in an Excel file; convert each row into readable text."""
    documents: List[Dict[str, Any]] = []
    file_name = file_path.name
    with pd.ExcelFile(file_path) as excel_file:
        for sheet_name in excel_file.sheet_names:
            df = pd.read_excel(excel_file, sheet_name=sheet_name)
            # Drop rows where all elements are NaN
            df = df.dropna(how="all")

            for row_idx, row in df.iterrows():
                row_items: List[str] = []
                for col_name, val in row.items():
                    if pd.notna(val):
                        val_str = str(val).strip()
                        if val_str:
                            row_items.append(f"{col_name}: {val_str}")

                if row_items:
                    row_text = f"Sheet [{sheet_name}] Row {int(row_idx) + 1}: " + ", ".join(row_items)
                    documents.append(
                        {
                            "text": row_text,
                            "metadata": {
                                "file_name": file_name,
                                "source_type": "excel",
                                "sheet_name": str(sheet_name),
                                "row": int(row_idx) + 1,
                            },
                        }
                    )

    return documents


def load_csv(file_path: Path) -> List[Dict[str, Any]]:
    """Read CSV file and convert each row into readable text."""
    documents: List[Dict[str, Any]] = []
    file_name = file_path.name
    df = pd.read_csv(file_path)
    df = df.dropna(how="all")

    for row_idx, row in df.iterrows():
        row_items: List[str] = []
        for col_name, val in row.items():
            if pd.notna(val):
                val_str = str(val).strip()
                if val_str:
                    row_items.append(f"{col_name}: {val_str}")

        if row_items:
            row_text = f"Row {int(row_idx) + 1}: " + ", ".join(row_items)
            documents.append(
                {
                    "text": row_text,
                    "metadata": {
                        "file_name": file_name,
                        "source_type": "csv",
                        "row": int(row_idx) + 1,
                    },
                }
            )

    return documents


def load_document(file_path: Path | str) -> List[Dict[str, Any]]:
    """Detect file type and dispatch to appropriate loader."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Document not found at {path}")

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return load_pdf(path)
    elif suffix in (".xlsx", ".xls"):
        return load_excel(path)
    elif suffix == ".csv":
        return load_csv(path)
    else:
        raise ValueError(f"Unsupported file type: '{suffix}'. Zoro only reads PDF, Excel, and CSV scrolls.")
