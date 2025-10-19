import os
import requests
from pathlib import Path
from typing import Dict, Tuple, Any
from dotenv import load_dotenv

# Constants
ID_ANALYZER_URL = "https://api.idanalyzer.com/id"
ID_ANALYZER_TIMEOUT = 60  # seconds

# Utility functions
def _get(d: Any, *path, default=""):
    cur = d
    for k in path:
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            return default
    return cur

def _flatten_checks(resp: Dict[str, Any]) -> str:
    checks = _get(resp, "authentication", default=[]) or _get(resp, "result", "authentication", default=[])
    if isinstance(checks, dict):
        return ", ".join(f"{k}:{str(v).upper()}" for k, v in checks.items())
    elif isinstance(checks, list):
        parts = []
        for c in checks:
            t = (c.get("type") or c.get("name") or "check").lower()
            s = str(c.get("status") or c.get("result") or "").upper()
            if s:
                parts.append(f"{t}:{s}")
        return ", ".join(parts)
    return ""

# Main scanning function
def idanalyzer_scan(image_path: Path) -> Tuple[Dict[str, str], str]:
    """
    Perform IDAnalyzer scan on an image file and return extracted fields and error (if any).
    Returns: (row_dict, error_message). If error_message is "", the scan was successful.
    """
    load_dotenv()
    api_key = (os.getenv("IDANALYZER_API_KEY") or "").strip()
    if not api_key:
        return {}, "Missing IDANALYZER_API_KEY in .env"

    try:
        with image_path.open("rb") as f:
            files = {"file": (image_path.name, f, "application/octet-stream")}
            data = {
                "api_key": api_key,
                "authenticate": "true"
            }

            r = requests.post(ID_ANALYZER_URL, data=data, files=files, timeout=ID_ANALYZER_TIMEOUT)
            r.raise_for_status()
            resp = r.json()

    except Exception as e:
        return {}, f"HTTP error: {e}"

    # Normalize and extract relevant fields
    doc = _get(resp, "result") or _get(resp, "data") or resp

    row = {
        "filename":            image_path.name,
        "ida_passport_number": str(_get(doc, "passport_number") or _get(doc, "document_number") or _get(doc, "id_number") or _get(doc, "number") or ""),
        "ida_first_name":      str(_get(doc, "first_name") or _get(doc, "given_name") or _get(doc, "name", "first") or ""),
        "ida_last_name":       str(_get(doc, "last_name") or _get(doc, "surname") or _get(doc, "name", "last") or ""),
        "ida_full_name":       str(_get(doc, "full_name") or f"{_get(doc, 'name', 'first', default='')} {_get(doc, 'name', 'last', default='')}"),
        "ida_gender":          str(_get(doc, "sex") or _get(doc, "gender") or ""),
        "ida_dob":             str(_get(doc, "dob") or _get(doc, "date_of_birth") or _get(doc, "birthdate", "value") or ""),
        "ida_expiry":          str(_get(doc, "expiry") or _get(doc, "date_of_expiry") or _get(doc, "expiry_date", "value") or ""),
        "ida_issue_date":      str(_get(doc, "issue_date") or _get(doc, "date_of_issue") or ""),
        "ida_country":         str(_get(doc, "country") or _get(doc, "issuing_country") or _get(doc, "country_code") or ""),
        "ida_doc_type":        str(_get(doc, "type") or _get(doc, "document_type") or _get(doc, "doc_type") or ""),
        "ida_nationality":     str(_get(doc, "nationality") or ""),
        "ida_address":         str(_get(doc, "address", "full") or _get(doc, "address") or ""),
        "ida_mrz":             str(_get(doc, "mrz", "raw") or _get(doc, "mrz_text") or _get(doc, "mrz") or ""),
        "ida_auth_score":      str(_get(resp, "authentication", "score") or _get(doc, "authentication_score") or _get(resp, "result", "authentication_score") or ""),
        "ida_auth_checks":     _flatten_checks(resp),
        "ida_message":         str(_get(resp, "message") or _get(resp, "error", "message") or ""),
        "ida_txn_id":          str(_get(resp, "transactionId") or _get(resp, "transaction_id") or ""),
        "ida_confidence":      str(_get(resp, "result", "confidence") or _get(resp, "confidence") or ""),
    }

    # Catch error inside response object
    if _get(resp, "error") and not row["ida_message"]:
        row["ida_message"] = str(_get(resp, "error"))

    return row, ""