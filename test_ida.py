import os
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("IDANALYZER_API_KEY")

print(f"Testing IDAnalyzer connection...")
print(f"API Key exists: {bool(api_key)}")
print(f"API Key length: {len(api_key) if api_key else 0}")

# Try different endpoint
url = "https://api.idanalyzer.com"

try:
    # Test basic connection
    response = requests.get(url, timeout=10)
    print(f"Base URL response: {response.status_code}")
except Exception as e:
    print(f"Connection error: {e}")

# Try the correct endpoint
if api_key:
    try:
        inputs_folder = Path("inputs")
        files = list(inputs_folder.glob("*.jpg"))

        if files:
            test_file = files[0]
            print(f"Testing file: {test_file.name}")

            with open(test_file, "rb") as f:
                data = {
                    "apikey": api_key,  # Try different parameter name
                    "authenticate": 1
                }
                files_dict = {"file": f}

                response = requests.post(
                    "https://api.idanalyzer.com",  # Try without /id
                    data=data,
                    files=files_dict,
                    timeout=30
                )

                print(f"Response: {response.status_code}")
                print(f"Response text: {response.text[:200]}")

    except Exception as e:
        print(f"Error: {e}")