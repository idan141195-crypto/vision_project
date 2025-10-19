test_mindee_auth.py
import os
import requests
from pathlib import Path
from dotenv import load_dotenv

print("Testing Mindee authentication methods...")
load_dotenv()

api_key = os.getenv("MINDEE_API_KEY")
print(f"API Key format: {api_key[:5]}...{api_key[-5:]} (Length: {len(api_key)})")

# Try different auth methods
auth_methods = [
    {"Authorization": f"Token {api_key}"},
    {"Authorization": f"Bearer {api_key}"},
    {"X-API-Key": api_key},
]

image_path = Path("inputs/passport1.jpeg")

for i, headers in enumerate(auth_methods, 1):
    print(f"\nMethod {i}: {list(headers.keys())[0]}")
    try:
        with open(image_path, "rb") as f:
            files = {"document": (image_path.name, f, "image/jpeg")}
            response = requests.post(
                "https://api.mindee.net/v1/products/mindee/passport/v1/predict",
                headers=headers,
                files=files,
                timeout=10
            )

        print(f"  Status: {response.status_code}")
        if response.status_code != 401:
            print(f"  Response: {response.text[:100]}")
            if response.status_code == 200:
                print("  SUCCESS! This auth method works")
                break
    except Exception as e:
        print(f"  Error: {e}")