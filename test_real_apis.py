import os
import requests
from pathlib import Path
from dotenv import load_dotenv

print("Testing actual API responses...")
load_dotenv()

# Test image
image_path = Path("inputs/passport1.jpeg")
if not image_path.exists():
    print("ERROR: passport1.jpeg not found in inputs folder")
    exit(1)

print(f"Using image: {image_path}")

# Test IDAnalyzer
print("\n1. IDAnalyzer...")
try:
    api_key = os.getenv("IDANALYZER_API_KEY")
    with open(image_path, "rb") as f:
        files = {"file": (image_path.name, f, "application/octet-stream")}
        data = {"api_key": api_key, "authenticate": "true"}
        response = requests.post("https://api.idanalyzer.com/id", data=data, files=files, timeout=30)

    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print("SUCCESS - IDAnalyzer working")
        # Try to extract some data
        doc = result.get("result", result.get("data", result))
        passport_num = doc.get("passport_number") or doc.get("id_number")
        if passport_num:
            print(f"Found passport number: {passport_num}")
    else:
        print(f"FAILED: {response.text[:100]}")
except Exception as e:
    print(f"ERROR: {e}")

# Test Mindee
print("\n2. Mindee...")
try:
    api_key = os.getenv("MINDEE_API_KEY")
    with open(image_path, "rb") as f:
        files = {"document": (image_path.name, f, "application/octet-stream")}
        headers = {"Authorization": f"Token {api_key}"}
        response = requests.post("https://api.mindee.net/v1/products/mindee/passport/v1/predict", headers=headers,
                                 files=files, timeout=30)

    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print("SUCCESS - Mindee working")
        api_status = result.get("api_request", {}).get("status")
        print(f"API Status: {api_status}")
    else:
        print(f"FAILED: {response.text[:100]}")
except Exception as e:
    print(f"ERROR: {e}")

print("\nAPI testing complete!")