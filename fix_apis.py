import os, requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
image_path = Path("inputs/passport1.jpeg")

# Try IDAnalyzer with different endpoint
print("Testing IDAnalyzer with /scan endpoint...")
api_key = os.getenv("IDANALYZER_API_KEY")
try:
    with open(image_path, "rb") as f:
        files = {"file": f}
        data = {"apikey": api_key, "type": "1"}  # Different parameter format
        response = requests.post("https://api.idanalyzer.com/scan", data=data, files=files)

    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:200]}")
except Exception as e:
    print(f"Error: {e}")import os, requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
image_path = Path("inputs/passport1.jpeg")

# Try IDAnalyzer with different endpoint
print("Testing IDAnalyzer with /scan endpoint...")
api_key = os.getenv("IDANALYZER_API_KEY")
try:
    with open(image_path, "rb") as f:
        files = {"file": f}
        data = {"apikey": api_key, "type": "1"}  # Different parameter format
        response = requests.post("https://api.idanalyzer.com/scan", data=data, files=files)

    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:200]}")
except Exception as e:
    print(f"Error: {e}")