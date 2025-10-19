# analyze_folder.py  — unified: Google Vision + IDAnalyzer
from __future__ import annotations

import os, re, csv, sys, json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

import requests
from dotenv import load_dotenv
from google.cloud import vision

# ---------- config ----------
IN_DIR_DEFAULT  = Path("inputs")
OUT_DIR_DEFAULT = Path("out")
ALLOWED_EXT     = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp", ".bmp"}

# IDAnalyzer REST endpoint
ID_ANALYZER_URLS = [
    "https://api.idanalyzer.com/ocr",
    "https://api.idanalyzer.com/id",
    "https://api.idanalyzer.com/coreapi",
]
ID_FILE_FIELDS = ["image", "file"]
ID_ANALYZER_TIMEOUT = 60

# ---------- small utils ----------
def ts_name(prefix: str, ext: str) -> str:
    return f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{ext}"

def is_image(p: Path) -> bool:
    return p.is_file() and p.suffix.lower() in ALLOWED_EXT

def read_image_bytes(p: Path) -> bytes:
    with p.open("rb") as f:
        return f.read()

def _get(d: Dict[str, Any], *path, default=""):
    cur: Any = d
    for k in path:
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            return default
    return cur


# ---------- environment / clients ----------
def load_google_or_die() -> None:
    load_dotenv()
    creds = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
    if not creds or not Path(creds).exists():
        raise FileNotFoundError(
            f"Google Vision credentials file was not found: {creds!r}\n"
            f"Set GOOGLE_APPLICATION_CREDENTIALS to your vision_key.json path "
            f"(e.g. in .env: GOOGLE_APPLICATION_CREDENTIALS=vision_key.json)"
        )

def get_vision_client() -> vision.ImageAnnotatorClient:
    return vision.ImageAnnotatorClient()

def get_env_bool(name: str) -> bool:
    v = os.getenv(name)
    return bool(v and v.strip())


# ---------- MRZ extraction helpers ----------
def _yyyymmdd_from_yymmdd(yymmdd: str, century: str = "19") -> str:
    if not re.fullmatch(r"\d{6}", yymmdd):
        return ""
    yy, mm, dd = yymmdd[0:2], yymmdd[2:4], yymmdd[4:6]
    return f"{century}{yy}-{mm}-{dd}"

def extract_mrz(text: str) -> Dict[str, str]:
    raw_lines = [l.strip() for l in text.splitlines()]
    lines     = [l for l in raw_lines if len(l) >= 25 and "<" in l]
    mrz_text  = ""

    # TD3 (2x44)
    for i in range(len(lines) - 1):
        if len(lines[i]) == 44 and len(lines[i+1]) == 44:
            mrz_text = lines[i] + "\n" + lines[i+1]
            break

    # TD1 (3x30)
    if not mrz_text:
        for i in range(len(lines) - 2):
            if len(lines[i]) == 30 and len(lines[i+1]) == 30 and len(lines[i+2]) == 30:
                mrz_text = lines[i] + "\n" + lines[i+1] + "\n" + lines[i+2]
                break

    # TD2 (2x36)
    if not mrz_text:
        for i in range(len(lines) - 1):
            if len(lines[i]) == 36 and len(lines[i+1]) == 36:
                mrz_text = lines[i] + "\n" + lines[i+1]
                break

    if not mrz_text:
        return {}

    out: Dict[str, str] = {"mrz": mrz_text}
    parts = mrz_text.splitlines()

    # TD3 passport
    if len(parts) == 2 and len(parts[0]) == 44:
        l1, l2 = parts
        names_blob = l1[5:]
        name_parts = names_blob.split("<<")
        last_name  = name_parts[0].replace("<", "") if name_parts else ""
        first_name = name_parts[1].replace("<", " ") if len(name_parts) > 1 else ""
        passport_number = l2[0:9].replace("<", "")
        dob = l2[13:19]
        exp = l2[21:27]
        out.update({
            "passport_number": passport_number,
            "date_of_birth": _yyyymmdd_from_yymmdd(dob),
            "expiry_date":   _yyyymmdd_from_yymmdd(exp, century="20"),
            "last_name": last_name,
            "first_name": first_name.strip(),
        })
        return out

    # TD1 (3x30)
    if len(parts) == 3 and all(len(p) == 30 for p in parts):
        l1, l2, l3 = parts
        passport_number = l1[5:14].replace("<", "")
        dob = l2[0:6]
        exp = l2[8:14]
        name_parts = l3.split("<<")
        last_name  = name_parts[0].replace("<", "") if name_parts else ""
        first_name = name_parts[1].replace("<", " ") if len(name_parts) > 1 else ""
        out.update({
            "passport_number": passport_number,
            "date_of_birth": _yyyymmdd_from_yymmdd(dob),
            "expiry_date":   _yyyymmdd_from_yymmdd(exp, century="20"),
            "last_name": last_name,
            "first_name": first_name.strip(),
        })
        return out

    # TD2 (2x36)
    if len(parts) == 2 and all(len(p) == 36 for p in parts):
        l1, l2 = parts
        passport_number = l1[5:14].replace("<", "")
        dob = l2[0:6]
        exp = l2[8:14]
        name_blob = l1[0:5]
        name_parts = name_blob.split("<<")
        last_name  = name_parts[0].replace("<", "")
        first_name = name_parts[1].replace("<", " ") if len(name_parts) > 1 else ""
        out.update({
            "passport_number": passport_number,
            "date_of_birth": _yyyymmdd_from_yymmdd(dob),
            "expiry_date":   _yyyymmdd_from_yymmdd(exp, century="20"),
            "last_name": last_name,
            "first_name": first_name.strip(),
        })
        return out

    return out


# ---------- Google Vision OCR ----------
def ocr_with_google(client: vision.ImageAnnotatorClient, p: Path) -> Dict[str, str]:
    content = read_image_bytes(p)
    image   = vision.Image(content=content)
    resp    = client.text_detection(image=image)

    text       = resp.full_text_annotation.text if resp.full_text_annotation and resp.full_text_annotation.text else ""
    has_text   = bool(text.strip())
    char_count = len(text)
    mrz_data   = extract_mrz(text) if has_text else {}

    return {
        "file": p.name,
        "char_count": str(char_count),
        "has_text": "TRUE" if has_text else "FALSE",
        "mrz":              mrz_data.get("mrz", ""),
        "passport_number":  mrz_data.get("passport_number", ""),
        "expiry_date":      mrz_data.get("expiry_date", ""),
        "date_of_birth":    mrz_data.get("date_of_birth", ""),
        "last_name":        mrz_data.get("last_name", ""),
        "first_name":       mrz_data.get("first_name", ""),
    }


# ---------- IDAnalyzer helper (inline) ----------
def idanalyzer_scan(p: Path) -> (Dict[str, str], Optional[str]):
    """
    Call IDAnalyzer /id on a single image file.
    Returns (row_dict, error_message|None).
    """
    api_key = os.getenv("IDANALYZER_API_KEY", "").strip()
    if not api_key:
        return {}, "Missing IDANALYZER_API_KEY in environment (.env)"

    files = {"file": (p.name, p.open("rb"), "application/octet-stream")}
    data  = {
        "api_key": api_key,
        "authenticate": "true",
        "profile": "security",
    }
    try:
        r = requests.post(ID_ANALYZER_URL, data=data, files=files, timeout=ID_ANALYZER_TIMEOUT)
        r.raise_for_status()
        resp = r.json()
    except requests.HTTPError as e:
        return {}, f"HTTP {e.response.status_code}: {e.response.text[:200]}"
    except Exception as e:
        return {}, f"{type(e).__name__}: {str(e)[:200]}"

    # Parse flexible response formats
    error_msg = _get(resp, "error", "message") or _get(resp, "error") or _get(resp, "message")

    doc = _get(resp, "result") or _get(resp, "data") or resp
    dob  = _get(doc, "dob") or _get(doc, "date_of_birth") or _get(doc, "birthdate", "value") or _get(doc, "dob", "value")
    exp  = _get(doc, "expiry") or _get(doc, "date_of_expiry") or _get(doc, "expiry_date", "value") or _get(doc, "expiry", "value")
    fn   = _get(doc, "first_name") or _get(doc, "given_name") or _get(doc, "firstName") or _get(doc, "name", "first")
    ln   = _get(doc, "last_name")  or _get(doc, "surname")    or _get(doc, "lastName")  or _get(doc, "name", "last")
    num  = _get(doc, "passport_number") or _get(doc, "id_number") or _get(doc, "document_number") or _get(doc, "number")
    ctry = _get(doc, "country") or _get(doc, "issuing_country") or _get(doc, "country_code")
    dtype= _get(doc, "type")    or _get(doc, "document_type")   or _get(doc, "doc_type")
    mrz  = _get(doc, "mrz", "raw") or _get(doc, "mrz_text") or _get(doc, "MRZ") or _get(doc, "mrz")

    # auth checks
    def flatten_checks(resp: Dict[str, Any]) -> str:
        checks = _get(resp, "authentication", default=[]) or _get(resp, "result", "authentication", default=[])
        if isinstance(checks, dict):
            return ", ".join([f"{k}:{str(v).upper()}" for k, v in checks.items()])
        if isinstance(checks, list):
            out = []
            for c in checks:
                t = (c.get("type") or c.get("name") or "check").lower()
                s = str(c.get("status") or c.get("result") or "").upper()
                if s:
                    out.append(f"{t}:{s}")
            return ", ".join(out)
        return ""

    score = _get(resp, "authentication", "score") or _get(doc, "authentication_score") or _get(resp, "result", "authentication_score")
    checks = flatten_checks(resp)

    return ({
        "ida_error":           str(error_msg or ""),
        "ida_dob":             str(dob or ""),
        "ida_expiry":          str(exp or ""),
        "ida_first_name":      str(fn or ""),
        "ida_last_name":       str(ln or ""),
        "ida_passport_number": str(num or ""),
        "ida_country":         str(ctry or ""),
        "ida_doc_type":        str(dtype or ""),
        "ida_mrz":             str(mrz or ""),
        "ida_auth_score":      str(score or ""),
        "ida_auth_checks":     checks,
    }, None)


# ---------- pipeline ----------
def run(in_dir: Path = IN_DIR_DEFAULT, out_dir: Path = OUT_DIR_DEFAULT) -> None:
    # env
    load_dotenv()
    load_google_or_die()
    client = get_vision_client()

    out_dir.mkdir(parents=True, exist_ok=True)
    processed_dir = out_dir / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)

    images = sorted([p for p in in_dir.iterdir() if is_image(p)])
    if not images:
        print(f"⚠️ No images found in: {in_dir}")
        return

    report_path = out_dir / ts_name("report", "csv")
    headers = [
        # Google/MRZ
        "mrz","passport_number","expiry_date","date_of_birth","last_name","first_name",
        "char_count","has_text","file",
        # IDAnalyzer
        "ida_error","ida_dob","ida_expiry","ida_first_name","ida_last_name",
        "ida_passport_number","ida_country","ida_doc_type","ida_mrz",
        "ida_auth_score","ida_auth_checks",
    ]

    rows: List[Dict[str, str]] = []

    for p in images:
        try:
            # Google first
            row = ocr_with_google(client, p)

            # Then IDAnalyzer
            ida_row, ida_err = idanalyzer_scan(p)
            if ida_err:
                row["ida_error"] = ida_err
            else:
                row.update(ida_row)

            rows.append(row)

            # move processed
            try:
                p.rename(processed_dir / p.name)
            except Exception:
                pass

        except Exception as e:
            rows.append({
                "mrz":"", "passport_number":"", "expiry_date":"", "date_of_birth":"",
                "last_name":"", "first_name":"", "char_count":"", "has_text":"FALSE",
                "file": f"{p.name} (ERROR: {e})",
                "ida_error": str(e),
                "ida_dob":"", "ida_expiry":"", "ida_first_name":"", "ida_last_name":"",
                "ida_passport_number":"", "ida_country":"", "ida_doc_type":"", "ida_mrz":"",
                "ida_auth_score":"", "ida_auth_checks":"",
            })

    with report_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)

    print(f"✅ CSV saved: {report_path}")
    print(f"📦 Moved {len(images)} image(s) to: {processed_dir}")


# ---------- CLI ----------
if __name__ == "__main__":
    in_dir = IN_DIR_DEFAULT
    out_dir = OUT_DIR_DEFAULT
    argv = sys.argv[1:]
    for i, a in enumerate(argv):
        if a == "--in" and i + 1 < len(argv):
            in_dir = Path(argv[i + 1])
        elif a == "--out" and i + 1 < len(argv):
            out_dir = Path(argv[i + 1])
    run(in_dir, out_dir)