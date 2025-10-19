import os
from PIL import Image

# Define folders
input_folder = os.path.join(os.path.dirname(__file__), "inputs")

def clean_exif(image_path, save_path):
    try:
        with Image.open(image_path) as img:
            img = img.convert("RGB")  # Force RGB to prevent mode issues (e.g., PNG with alpha)
            data = list(img.getdata())
            clean_img = Image.new(img.mode, img.size)
            clean_img.putdata(data)
            clean_img.save(save_path, format="JPEG", quality=85, optimize=True)
        print(f"[✓] Cleaned metadata: {os.path.basename(image_path)}")
    except Exception as e:
        print(f"[!] Failed to clean {image_path}: {e}")

def process_all_images():
    for filename in os.listdir(input_folder):
        if filename.lower().endswith((".jpg", ".jpeg", ".png")):
            full_path = os.path.join(input_folder, filename)

            # Handle output file extension: convert PNG to JPG
            if filename.lower().endswith(".png"):
                output_filename = os.path.splitext(filename)[0] + ".jpg"
                save_path = os.path.join(input_folder, output_filename)
            else:
                save_path = full_path

            clean_exif(full_path, save_path)

if __name__ == "__main__":
    process_all_images()