import tkinter as tk
from tkinter import ttk, messagebox
import requests
import json
import threading
import webbrowser

# ================= USER CONFIGURATION =================
MAX_BUDGET = 250000 
MIN_PROFIT = 10.0    # Minimum Profit %
MAX_PROFIT = 1000.0  # Maximum Profit %
# ======================================================

USER_JSON_DATA = """
{
  "flea_market_unlocks_level_23": {
    "weapons": [
      "Simonov SKS 7.62x39 semi-automatic carbine",
      "Mosin 7.62x54R bolt-action rifle (Infantry)",
      "Mosin 7.62x54R bolt-action rifle (Sniper)",
      "SV-98 7.62x54R bolt-action sniper rifle",
      "Remington Model 700 7.62x51 bolt-action sniper rifle",
      "VPO-215 Gornostay .366 TKM bolt-action rifle",
      "SVT-40 7.62x54R semi-automatic rifle",
      "AK-74N 5.45x39 assault rifle",
      "AK-74M 5.45x39 assault rifle",
      "AK-105 5.45x39 assault rifle",
      "AKM 7.62x39 assault rifle",
      "AKMS 7.62x39 assault rifle",
      "Colt M4A1 5.56x45 assault rifle",
      "ADAR 2-15 5.56x45 carbine",
      "HK G36 5.56x45 assault rifle",
      "HK UMP .45 ACP submachine gun",
      "HK MP5 9x19 submachine gun (Navy 3-round burst)",
      "PP-19-01 Vityaz-SN 9x19 submachine gun",
      "MP-153 12ga semi-automatic shotgun",
      "MP-155 12ga semi-automatic shotgun",
      "Saiga-12ga ver. 10 12/70 shotgun"
    ],
    "ammunition_and_boxes": [
      "5.45x39mm PS gs",
      "5.45x39mm PP gs",
      "5.56x45mm M855",
      "5.56x45mm SOST",
      "7.62x39mm PS gzh",
      "7.62x51mm BCP FMJ",
      "7.62x54R Lps gzh",
      "9x19mm Pst gzh",
      ".45 ACP Match FMJ",
      "12/70 8.5mm Magnum Buckshot",
      "12/70 FTX Custom Lite slug",
      "5.45x39mm BP gs ammo pack (30 pcs)",
      "5.56x45mm M856A1 ammo pack (30 pcs)",
      "7.62x39mm BP gzh ammo pack (20 pcs)"
    ],
    "armor_and_headwear": [
      "Highcom Trooper TFO armor (Multicam)",
      "6B13 assault armor (Digital Flora)",
      "6B23-1 armor (Digital Flora)",
      "6B23-2 armor (Mountain Flora)",
      "BNTI Kirasa-N armor",
      "MF-UNTAR body armor",
      "6B47 Ratnik-BSh helmet (Digital Flora)",
      "MSA ACH TC2000 High Cut helmet",
      "MSA ACH TC2001 MICH Series helmet",
      "Highcom Striker ACHHC IIIA helmet (Black)",
      "Highcom Striker ACHHC IIIA helmet (Olive Drab)",
      "SSSh-95 Sfera-S helmet"
    ],
    "rigs_and_headsets": [
      "Eagle Industries MMAC plate carrier (Ranger Green)",
      "6B2 scout sniper rig",
      "Wartech TV-109 + TV-106 rig",
      "Ana Tactical M2 armored rig",
      "BlackRock chest rig",
      "Triton M43-A chest rig",
      "Walker's Razor Digital headset",
      "MSA Sordin Supreme Pro-X/L Active headset",
      "Peltor ComTac 2 headset"
    ],
    "weapon_mods_and_optics": [
      "EOTech XPS3-0 holographic sight",
      "EOTech 553 holographic sight",
      "Vortex UH-1 Gen II holographic sight",
      "Aimpoint Micro T-1 red dot sight",
      "Trijicon RMR reflex sight",
      "Zenit Perst-3 tactical laser projection unit",
      "SureFire XC1 tactical flashlight",
      "Zenit RK-3 AK pistol grip",
      "Zenit RK-1 foregrip",
      "Magpul RVG foregrip (Black)",
      "Magpul CTR carbine stock",
      "KAC NT-4 5.56x45 sound suppressor",
      "SilencerCo Hybrid 46 multi-caliber sound suppressor"
    ],
    "medical_and_injectors": [
      "Salewa first aid kit",
      "IFAK individual first aid kit",
      "AFAK personal first aid kit",
      "CMS surgery kit",
      "Propital regenerative stimulant injector",
      "Morphine injector",
      "Adrenaline injector",
      "Golden Star balm",
      "Vaseline",
      "Ibuprofen painkillers"
    ],
    "barter_and_hideout": [
      "Bolt",
      "Screw nuts",
      "Pack of screws",
      "Corrugated hose",
      "Metal spare parts",
      "Electric motor",
      "Pressure gauge",
      "Car battery",
      "Water filter",
      "Energy-saving lamp",
      "Light bulb",
      "Bundle of wires",
      "Printed circuit board",
      "CPU fan"
    ],
    "containers": [
      "Lucky Scav Junk box",
      "Ammo case",
      "Magazine case",
      "Grenade case",
      "Documents case",
      "Keytool",
      "Wallet"
    ]
  }
}
"""

class TarkovScannerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Tarkov Market Flip Scanner")
        self.root.geometry("900x600")
        
        # Configure style
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview", rowheight=25, font=('Segoe UI', 10))
        style.configure("Treeview.Heading", font=('Segoe UI', 10, 'bold'))

        # Top Frame for Controls
        top_frame = ttk.Frame(root, padding="10")
        top_frame.pack(fill=tk.X)

        self.scan_btn = ttk.Button(top_frame, text="SCAN MARKET", command=self.start_scan_thread)
        self.scan_btn.pack(side=tk.LEFT, padx=5)

        self.status_label = ttk.Label(top_frame, text="Ready", foreground="gray")
        self.status_label.pack(side=tk.LEFT, padx=10)

        # Main Table (Treeview)
        columns = ("name", "buy", "sell", "margin", "profit")
        self.tree = ttk.Treeview(root, columns=columns, show='headings')
        
        self.tree.heading("name", text="Item Name")
        self.tree.heading("buy", text="Buy (Low)")
        self.tree.heading("sell", text="Sell (High)")
        self.tree.heading("margin", text="Margin %")
        self.tree.heading("profit", text="Profit (Rub)")

        self.tree.column("name", width=300)
        self.tree.column("buy", width=100)
        self.tree.column("sell", width=100)
        self.tree.column("margin", width=80)
        self.tree.column("profit", width=100)

        # Scrollbar
        scrollbar = ttk.Scrollbar(root, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=10)

        # Store URLs for rows
        self.url_map = {}

        # Bind Double Click
        self.tree.bind("<Double-1>", self.on_item_double_click)
        
        # Bind Right Click (Context Menu)
        self.context_menu = tk.Menu(root, tearoff=0)
        self.context_menu.add_command(label="Open in Browser", command=self.open_selected_url)
        self.tree.bind("<Button-3>", self.show_context_menu)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def get_allowed_names(self):
        try:
            data = json.loads(USER_JSON_DATA)
            allowed = set()
            root_data = data.get("flea_market_unlocks_level_23", {})
            for category, item_list in root_data.items():
                for name in item_list:
                    allowed.add(name)
            return allowed
        except Exception as e:
            print(f"[!] JSON Error: {e}")
            return set()

    def run_query(self, query, variables=None):
        headers = {"Content-Type": "application/json"}
        try:
            response = requests.post('https://api.tarkov.dev/graphql', headers=headers, json={'query': query, 'variables': variables})
            if response.status_code == 200:
                return response.json()
            return None
        except Exception:
            return None

    def start_scan_thread(self):
        self.scan_btn.config(state="disabled")
        self.status_label.config(text="Fetching data from API...", foreground="blue")
        # clear tree
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.url_map = {}
        
        thread = threading.Thread(target=self.perform_scan)
        thread.daemon = True
        thread.start()

    def perform_scan(self):
        allowed_names = self.get_allowed_names()
        
        query = """
        {
            items(lang: en) {
                id
                name
                avg24hPrice
                low24hPrice
                high24hPrice
                sellFor {
                    source
                }
            }
        }
        """
        
        data = self.run_query(query)
        
        results = []
        if data and 'data' in data:
            all_items = data['data']['items']
            
            for item in all_items:
                if item['name'] not in allowed_names: continue
                    
                low = item.get('low24hPrice')
                high = item.get('high24hPrice')
                if not low or not high or low == 0: continue

                sell_sources = [x['source'] for x in item.get('sellFor', [])]
                if 'fleaMarket' not in sell_sources: continue

                if low > MAX_BUDGET: continue

                diff = high - low
                margin = (diff / low) * 100
                
                if margin < MIN_PROFIT: continue
                if margin > MAX_PROFIT: continue

                results.append({
                    'id': item['id'],
                    'name': item['name'],
                    'buy': low,
                    'sell': high,
                    'margin': margin,
                    'profit': diff
                })

            results.sort(key=lambda x: x['margin'], reverse=True)
            top_results = results[:25] # Show top 25
        else:
            top_results = None

        # Update GUI on main thread
        self.root.after(0, self.update_gui, top_results)

    def update_gui(self, results):
        if results is None:
            messagebox.showerror("Error", "Failed to connect to API")
            self.status_label.config(text="Error", foreground="red")
        elif not results:
            self.status_label.config(text="No profitable items found.", foreground="orange")
        else:
            for item in results:
                # Insert row
                row_id = self.tree.insert("", "end", values=(
                    item['name'],
                    f"₽ {item['buy']:,}",
                    f"₽ {item['sell']:,}",
                    f"{int(item['margin'])}%",
                    f"₽ {item['profit']:,}"
                ))
                # Map row ID to Tarkov Dev URL
                self.url_map[row_id] = f"https://tarkov.dev/item/{item['id']}"
            
            self.status_label.config(text=f"Found {len(results)} items. Double-click to open website.", foreground="green")
        
        self.scan_btn.config(state="normal")

    def on_item_double_click(self, event):
        self.open_selected_url()

    def show_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)

    def open_selected_url(self):
        selected_item = self.tree.selection()
        if selected_item:
            row_id = selected_item[0]
            url = self.url_map.get(row_id)
            if url:
                print(f"Opening: {url}")
                webbrowser.open(url)

    def on_close(self):
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = TarkovScannerApp(root)
    root.mainloop()