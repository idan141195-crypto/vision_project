import os
from google.cloud import vision
from dotenv import load_dotenv

# Load env file
load_dotenv()

# Path to credentials
creds = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
print("Using credentials:", creds)

# Init Vision client
client = vision.ImageAnnotatorClient()

# Example: analyze one test image
file_path = "inputs/passport1.jpeg"   # <-- put one test image in 'inputs' folder
with open(file_path, "rb") as img_file:
    content = img_file.read()

image = vision.Image(content=content)
response = client.text_detection(image=image)

print("\nDetected text:")
for annotation in response.text_annotations:
    print(annotation.description)