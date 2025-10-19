import cv2
from pyzbar.pyzbar import decode

def detect_qr_codes(image_path):
    try:
        img = cv2.imread(image_path)
        codes = decode(img)
        if codes:
            for code in codes:
                print(f"[!] QR/Barcode found: {code.data.decode('utf-8')}")
            return True
        return False
    except Exception as e:
        print(f"[!] QR detection failed: {e}")
        return False