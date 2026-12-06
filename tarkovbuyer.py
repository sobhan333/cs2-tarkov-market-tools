import pyautogui
import time
import pytesseract
import cv2
import numpy as np
from PIL import ImageGrab
import re
import os
import shutil
import keyboard
import datetime

# ================= CONFIGURATION =================
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"

PRICE_REGION = (1340, 140, 1460, 185)
PURCHASE_BTN_COORDS = (1770, 180)

MAX_PRICE = 16000
SUSPICIOUS_HIGH_PRICE = 100000 
# =================================================

def smart_sleep(seconds):
    """Waits for time, but keeps checking for 'L' key press."""
    end_time = time.time() + seconds
    while time.time() < end_time:
        if keyboard.is_pressed('l'):
            save_manual_evidence()
            time.sleep(0.5) 
        time.sleep(0.05)

def save_manual_evidence():
    if os.path.exists("debug_view.png"):
        timestamp = int(time.time())
        filename = f"MANUAL_EVIDENCE_{timestamp}.png"
        shutil.copy("debug_view.png", filename)
        print(f"\n[MANUAL] Saved screenshot to '{filename}'")
    else:
        print("\n[MANUAL] No image available yet!")

def process_image_for_ocr(pil_image):
    img_np = np.array(pil_image)
    gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
    
    # --- STEP 1: DESTROY THE SYMBOL ---
    bright_spots = cv2.inRange(gray, 215, 255)
    dilate_kernel = np.ones((5,5), np.uint8)
    kill_zone = cv2.dilate(bright_spots, dilate_kernel, iterations=2)
    gray[kill_zone > 0] = 0
    
    # --- STEP 2: UPSCALE (4x) ---
    upscaled = cv2.resize(gray, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    
    # --- STEP 3: THRESHOLD ---
    _, thresh = cv2.threshold(upscaled, 80, 255, cv2.THRESH_BINARY)
    
    # --- STEP 4: SMART REPAIR ---
    kernel = np.ones((4,4), np.uint8) 
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
    
    # --- STEP 5: FINAL POLISH ---
    final_image = cv2.bitwise_not(thresh)
    final_image = cv2.copyMakeBorder(final_image, 10, 10, 10, 10, cv2.BORDER_CONSTANT, value=[255, 255, 255])
    
    return final_image

def get_price_from_screen(region):
    try:
        screenshot = ImageGrab.grab(bbox=region)
        processed_img = process_image_for_ocr(screenshot)
        cv2.imwrite("debug_view.png", processed_img)
        
        custom_config = r'--psm 6 -c tessedit_char_whitelist=0123456789'
        text = pytesseract.image_to_string(processed_img, config=custom_config)
        clean_text = re.sub(r'\D', '', text)
        
        if clean_text:
            return int(clean_text)
        return None
    except Exception as e:
        print(f"Read Error: {e}")
        return None

def main():
    print("Script started.")
    print(f"Buying under: {MAX_PRICE}")
    print("Press 'L' to save screenshot.")
    
    smart_sleep(3)
    
    try:
        while True:
            # Refresh Loop (Tab - Tab)
            pyautogui.press('tab')
            smart_sleep(0.3) 
            pyautogui.press('tab')
            smart_sleep(0.75) 
            
            # --- START BUYING LOOP ---
            # We use a loop here so if we buy one, we immediately check for another
            while True:
                # Check Price
                current_price = get_price_from_screen(PRICE_REGION)
                now = datetime.datetime.now().strftime("%H:%M:%S")

                if current_price is None:
                    print(".", end="", flush=True)
                    break # Break inner loop to Refresh

                print(f"[{now}] Price: {current_price}")
                
                # --- CHECK 1: Suspiciously HIGH ---
                if current_price > SUSPICIOUS_HIGH_PRICE:
                    print(f"!!! HIGH PRICE: {current_price} !!!")
                    shutil.copy("debug_view.png", f"HIGH_PRICE_{current_price}.png")
                    break # Break inner loop to Refresh

                # --- CHECK 2: Suspiciously LOW (Error) ---
                if current_price < (MAX_PRICE / 5):
                    print(f"SKIPPING: {current_price} (Too low)")
                    shutil.copy("debug_view.png", f"ERROR_MISREAD_{current_price}.png")
                    break # Break inner loop to Refresh

                # --- CHECK 3: Buy Sequence ---
                if current_price < MAX_PRICE:
                    print(f"!!! BUYING at {current_price} !!!")
                    
                    # 1. Buy Action
                    pyautogui.click(PURCHASE_BTN_COORDS)
                    smart_sleep(0.1)
                    pyautogui.press('y')
                    
                    # 2. Wait for UI update (Important!)
                    # Allow 0.8s for the sold item to vanish and the next item to slide up.
                    # If this is too fast, you'll scan the old price again.
                    print("Checking for another item...")
                    smart_sleep(0.8) 
                    
                    # 3. The loop now repeats immediately (skipping the Refresh tabs)
                    continue 
                
                else:
                    # Price is too high, so we stop the "Buy Loop" and go back to "Refresh Loop"
                    break

    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        if os.path.exists("debug_view.png"):
            os.remove("debug_view.png")

if __name__ == "__main__":
    main()