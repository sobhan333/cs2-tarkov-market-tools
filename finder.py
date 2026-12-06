import pyautogui
import time
from PIL import ImageGrab
import keyboard  # Requires: pip install keyboard
import csv
import os

# Name of the file to save data to
CSV_FILE = "pixel_data.csv"

def save_to_csv(x, y, rgb, brightness):
    """Appends the captured pixel data to a CSV file."""
    file_exists = os.path.exists(CSV_FILE)
    
    try:
        with open(CSV_FILE, mode='a', newline='') as file:
            writer = csv.writer(file)
            
            # Write header if this is a new file
            if not file_exists:
                writer.writerow(["X", "Y", "R", "G", "B", "Brightness", "Timestamp"])
            
            # Write the data
            writer.writerow([x, y, rgb[0], rgb[1], rgb[2], brightness, time.ctime()])
            print(f"\n[SAVED] Coords: {x},{y} | Brightness: {brightness} saved to {CSV_FILE}\n")
            
    except PermissionError:
        print("\n[ERROR] Could not save! Close the CSV file if it is open in Excel.\n")

def main():
    print("=== PIXEL INSPECTOR + LOGGER ===")
    print("1. Hover your mouse over any pixel.")
    print("2. Press 'L' to save that pixel's data to CSV.")
    print("3. Press 'Ctrl+C' to stop.")
    print("-" * 40)

    try:
        while True:
            # Get mouse position
            x, y = pyautogui.position()
            
            # Grab 1 pixel under mouse
            # We use a 1x1 bbox to be efficient
            pixel_color = ImageGrab.grab(bbox=(x, y, x+1, y+1)).getpixel((0,0))
            
            # Calculate Brightness (Standard Formula)
            brightness = int(0.299*pixel_color[0] + 0.587*pixel_color[1] + 0.114*pixel_color[2])
            
            # Create a live status string
            status = f"Pos: {x},{y} | RGB: {pixel_color} | Brightness: {brightness}   "
            
            # Print status on the same line (overwrite)
            print(status, end="\r")
            
            # Check for 'L' press
            if keyboard.is_pressed('l'):
                save_to_csv(x, y, pixel_color, brightness)
                # Small delay so we don't save 50 times for one press
                time.sleep(0.5)
                
            time.sleep(0.05)
            
    except KeyboardInterrupt:
        print("\n\nStopped.")

if __name__ == "__main__":
    main()