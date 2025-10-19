from stegano import lsb

def detect_steganography(image_path):
    try:
        message = lsb.reveal(image_path)
        if message:
            print(f"[!] Hidden message found in {image_path}: {message}")
            return True
        return False
    except Exception as e:
        print(f"[!] Steganography check failed: {e}")
        return False