import os
from dotenv import load_dotenv

print("Testing API keys...")
load_dotenv()

ida_key = os.getenv("IDANALYZER_API_KEY")
mindee_key = os.getenv("MINDEE_API_KEY")
google_creds = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

print(f"IDAnalyzer key: {'Found' if ida_key else 'Missing'}")
print(f"Mindee key: {'Found' if mindee_key else 'Missing'}")
print(f"Google creds: {'Found' if google_creds else 'Missing'}")

if ida_key and mindee_key and google_creds:
    print("All credentials found. APIs should work.")
else:
    print("Some credentials missing.")