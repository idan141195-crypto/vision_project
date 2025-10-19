api_test.py - Test
each
API
individually
import os
from pathlib import Path
from dotenv import load_dotenv
import requests


def test_idanalyzer():
    print("Testing IDAnalyzer...")
    load_dotenv()
    api_key = os.getenv("IDANALYZER_API_KEY")

    if not api_key:
        print("  ERROR: No IDAnalyzer API key found")
        return False

    image_path = Path("inputs/passport1.jpeg")
    if not image_path.exists():
        print(f"  ERROR: Test image not found: {image_path}")
        return False

    try:
        with open(image_path, "rb") as f:
            files = {"file": (image_path.name, f, "application/octet-stream")}
            data = {"api_key": api_key, "authenticate": "true"}

            response = requests.post(
                "https://api.idanalyzer.com/id",
                data=data,
                files=files,
                timeout=30
            )

        print(f"  Status Code: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print("  SUCCESS: IDAnalyzer working")

            # Show some extracted data
            doc = result.get("result", result.get("data", result))
            passport_num = doc.get("passport_number") or doc.get("id_number") or doc.get("document_number")
            first_name = doc.get("first_name") or doc.get("given_name")

            if passport_num:
                print(f"  Found passport number: {passport_num}")
            if first_name:
                print(f"  Found first name: {first_name}")

            return True
        else:
            print(f"  ERROR: {response.status_code} - {response.text[:200]}")
            return False

    except Exception as e:
        print(f"  ERROR: {e}")
        return False


def test_mindee():
    print("\nTesting Mindee...")
    load_dotenv()
    api_key = os.getenv("MINDEE_API_KEY")

    if not api_key:
        print("  ERROR: No Mindee API key found")
        return False

    image_path = Path("inputs/passport1.jpeg")
    if not image_path.exists():
        print(f"  ERROR: Test image not found: {image_path}")
        return False

    try:
        with open(image_path, "rb") as f:
            files = {"document": (image_path.name, f, "application/octet-stream")}
            headers = {"Authorization": f"Token {api_key}"}

            response = requests.post(
                "https://api.mindee.net/v1/products/mindee/passport/v1/predict",
                headers=headers,
                files=files,
                timeout=30
            )

        print(f"  Status Code: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print("  SUCCESS: Mindee working")

            # Show some extracted data
            api_status = result.get("api_request", {}).get("status")
            print(f"  API Status: {api_status}")

            if api_status == "success":
                doc = result.get("document", {}).get("inference", {}).get("pages", [{}])[0].get("prediction", {})

                surname = doc.get("surname", {}).get("value") if isinstance(doc.get("surname"), dict) else doc.get(
                    "surname")
                passport_num = doc.get("id_number", {}).get("value") if isinstance(doc.get("id_number"),
                                                                                   dict) else doc.get("id_number")

                if surname:
                    print(f"  Found surname: {surname}")
                if passport_num:
                    print(f"  Found passport number: {passport_num}")

            return True
        else:
            print(f"  ERROR: {response.status_code} - {response.text[:200]}")
            return False

    except Exception as e:
        print(f"  ERROR: {e}")
        return False


def test_google_vision():
    print("\nTesting Google Vision...")
    load_dotenv()

    creds_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if not creds_path or not Path(creds_path).exists():
        print(f"  ERROR: Google credentials not found: {creds_path}")
        return False

    try:
        from google.cloud import vision
        client = vision.ImageAnnotatorClient()

        image_path = Path("inputs/passport1.jpeg")
        if not image_path.exists():
            print(f"  ERROR: Test image not found: {image_path}")
            return False

        with open(image_path, "rb") as f:
            content = f.read()

        image = vision.Image(content=content)
        response = client.text_detection(image=image)

        if response.error.message:
            print(f"  ERROR: {response.error.message}")
            return False

        text = response.full_text_annotation.text if response.full_text_annotation else ""

        if text:
            print("  SUCCESS: Google Vision working")
            print(f"  Extracted {len(text)} characters of text")

            # Look for passport number pattern
            import re
            passport_matches = re.findall(r'[A-Z0-9]{6,12}', text)
            if passport_matches:
                print(f"  Found possible passport numbers: {passport_matches[:3]}")

            return True
        else:
            print("  WARNING: No text detected")
            return False

    except Exception as e:
        print(f"  ERROR: {e}")
        return False


if __name__ == "__main__":
    print("=== VerifyChain API Testing ===")

    # Test each API
    google_works = test_google_vision()
    ida_works = test_idanalyzer()
    mindee_works = test_mindee()

    print("\n" + "=" * 40)
    print("RESULTS:")
    print(f"Google Vision: {'WORKING' if google_works else 'NOT WORKING'}")
    print(f"IDAnalyzer: {'WORKING' if ida_works else 'NOT WORKING'}")
    print(f"Mindee: {'WORKING' if mindee_works else 'NOT WORKING'}")

    working_count = sum([google_works, ida_works, mindee_works])
    print(f"\nTotal working APIs: {working_count}/3")

    if working_count == 0:
        print("\nNO APIs are working. Check your credentials and image files.")
    elif working_count < 3:
        print(f"\nOnly {working_count} APIs working. We can build with what works.")
    else:
        print("\nAll APIs working! Ready to build the decision engine.")