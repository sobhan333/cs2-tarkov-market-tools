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
# Path to Tesseract (Ensure this matches your installation)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"

# 1. OCR REGION (From your previous code)
#    (Left, Top, Right, Bottom) of the lowest price on the right side
PRICE_REGION = (1340, 140, 1460, 185)

# 2. LIST LOCATION
#    Coordinates of the VERY FIRST item in the list on the left.
#    The bot will click this once to start, then use arrow keys to move down.
FIRST_ITEM_COORDS = (150, 145)  # Estimated based on standard 1080p UI

# 3. SETTINGS
DATA_FOLDER = "Scanned_Items"   # Folder to save screenshots
SCAN_DELAY = 1.0                # Time to wait for the new item to load after scrolling

# =================================================

def ensure_folder_exists():
    if not os.path.exists(DATA_FOLDER):
        os.makedirs(DATA_FOLDER)
        print(f"Created folder: {DATA_FOLDER}")

def process_image_for_ocr(pil_image):
    """
    Applies your specific filters to make the text readable.
    """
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

def scan_current_item():
    """
    Captures the price region, reads it, and saves the evidence.
    """
    try:
        # 1. Grab screenshot of price area
        screenshot = ImageGrab.grab(bbox=PRICE_REGION)
        
        # 2. Process image
        processed_img = process_image_for_ocr(screenshot)
        
        # 3. OCR Read
        custom_config = r'--psm 6 -c tessedit_char_whitelist=0123456789'
        text = pytesseract.image_to_string(processed_img, config=custom_config)
        clean_text = re.sub(r'\D', '', text) # Remove non-digits
        
        timestamp = datetime.datetime.now().strftime("%H-%M-%S")
        
        if clean_text:
            price = int(clean_text)
            print(f"[{timestamp}] Detected: {price} ₽")
            
            # 4. Save Evidence
            # We save the PROCESSED image so you can see exactly what the bot saw
            filename = f"{DATA_FOLDER}/Price_{price}_{timestamp}.png"
            cv2.imwrite(filename, processed_img)
            return price
        else:
            print(f"[{timestamp}] Could not read price.")
            return None
            
    except Exception as e:
        print(f"Error scanning item: {e}")
        return None

def main():
    ensure_folder_exists()
    
    print("=============================================")
    print("   TARKOV LIST SCANNER BOT")
    print("=============================================")
    print("1. Open Flea Market and go to your 'W-List' (Wishlist) or Browse.")
    print("2. Make sure the list is visible on the left.")
    print("3. You have 5 seconds to switch to the game window.")
    print("4. PRESS 'Q' TO STOP THE BOT AT ANY TIME.")
    print("=============================================")
    
    # Countdown
    for i in range(5, 0, -1):
        print(f"Starting in {i}...")
        time.sleep(1)
        
    print(">>> STARTED <<<")

    # 1. Click the first item to give focus and start the chain
    pyautogui.click(FIRST_ITEM_COORDS)
    time.sleep(0.5)

    try:
        while True:
            # Check for kill switch
            if keyboard.is_pressed('q'):
                print("\n>>> STOPPED BY USER (Q Pressed) <<<")
                break

            # A. Scan the data
            scan_current_item()

            # B. Move to next item
            # Using 'down' arrow is safer than clicking coordinates because it handles scrolling for you
            pyautogui.press('down')
            
            # C. Wait for load
            # Give the game network time to fetch the new prices
            time.sleep(SCAN_DELAY)

    except KeyboardInterrupt:
        print("\nStopping...")

if __name__ == "__main__":
    main()