import os
import shutil

# Image cleaning (optional)
from clean_exif import clean_exif
from security_nsfw import is_nsfw
from security_stegano import detect_steganography
from security_qr import detect_qr_codes

# Paths
usb_folder = "/Volumes/ESD-USB/secure_photos"
project_folder = os.path.dirname(__file__)
inputs_folder = os.path.join(project_folder, "inputs")

# Image extensions to accept
image_extensions = (".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tiff")

def copy_images_to_inputs():
    if not os.path.exists(usb_folder):
        print(f"[!] USB folder not found: {usb_folder}")
        return

    for filename in os.listdir(usb_folder):
        if filename.lower().endswith(image_extensions):
            src = os.path.join(usb_folder, filename)
            dst = os.path.join(inputs_folder, filename)
            try:
                shutil.copy2(src, dst)
                print(f"[✓] Copied {filename} to inputs")
            except Exception as e:
                print(f"[✗] Failed to copy {filename}: {e}")

def clean_images_from_inputs():
    for filename in os.listdir(inputs_folder):
        if filename.lower().endswith(image_extensions):
            full_path = os.path.join(inputs_folder, filename)

            # Optional filters (keep or remove these if needed)
            if is_nsfw(full_path):
                print(f"[!] Skipping {filename} due to NSFW content")
                continue

            if detect_steganography(full_path):
                print(f"[!] Skipping {filename} due to hidden message")
                continue

            if detect_qr_codes(full_path):
                print(f"[!] Skipping {filename} due to QR/barcode")
                continue

            try:
                clean_exif(full_path, full_path)
                print(f"[✓] Cleaned {filename}")
            except Exception as e:
                print(f"[✗] Failed to clean {filename}: {e}")

if __name__ == "__main__":
    copy_images_to_inputs()
    clean_images_from_inputs()