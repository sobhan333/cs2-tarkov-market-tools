import json
import time
import requests
import sys
from datetime import datetime, timezone

# --- CONFIGURATION ---
# The API caches data for ~5 minutes. Checking faster than 60s is usually redundant.
CHECK_INTERVAL_SECONDS = 60  

# "Stale Data" Protection:
# Ignore items that haven't been updated in the last X minutes.
# This prevents false alarms from old listings.
MAX_DATA_AGE_MINUTES = 15

# Profit Triggers
MIN_PROFIT_RUB = 15000       # Minimum profit in Roubles to alert
MIN_ROI_PERCENT = 20.0       # Minimum Return on Investment %

# Your provided list (Assuming it's saved in a variable or file)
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

def get_flat_item_list(json_data):
    try:
        data = json.loads(json_data)
        flat_list = []
        categories = data.get("flea_market_unlocks_level_23", {})
        for _, items in categories.items():
            flat_list.extend(items)
        return flat_list
    except Exception as e:
        print(f"Error parsing JSON: {e}")
        return []

def run_tarkov_query(item_names):
    url = 'https://api.tarkov.dev/graphql'
    
    # We fetch 'updated' to filter out stale data
    # We fetch 'traderPrices' to see if we can instant-flip to a trader
    query = """
    query GetPrices($names: [String!]!) {
        items(names: $names, lang: en) {
            name
            avg24hPrice
            avg7daysPrice
            updated
            sellFor {
                price
                source
            }
        }
    }
    """
    
    try:
        response = requests.post(
            url, 
            headers={'Content-Type': 'application/json', 'Accept': 'application/json'}, 
            json={'query': query, 'variables': {'names': item_names}},
            timeout=10
        )
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        print(f"Connection Error: {e}")
        return None

def parse_time_difference(updated_str):
    """Calculates how many minutes ago the data was updated."""
    try:
        # Tarkov.dev returns UTC ISO strings e.g., "2023-10-27T10:00:00.000Z"
        if not updated_str: return 9999
        
        # Handle formats with or without fractional seconds
        updated_str = updated_str.replace('Z', '+00:00')
        updated_dt = datetime.fromisoformat(updated_str)
        current_dt = datetime.now(timezone.utc)
        
        diff = current_dt - updated_dt
        return diff.total_seconds() / 60
    except Exception as e:
        return 9999

def analyze_market(items_data):
    alerts = []
    if not items_data or 'data' not in items_data:
        return alerts

    for item in items_data['data']['items']:
        name = item.get('name', 'Unknown')
        avg_24h = item.get('avg24hPrice') or 0
        avg_7d = item.get('avg7daysPrice') or 0
        updated_str = item.get('updated')
        
        # 1. Freshness Check
        mins_ago = parse_time_difference(updated_str)
        if mins_ago > MAX_DATA_AGE_MINUTES:
            # Data is too old, skipping to avoid false snipes
            continue

        # 2. Get Prices
        sell_options = item.get('sellFor', [])
        flea_listings = [x for x in sell_options if x['source'] == 'fleaMarket']
        trader_listings = [x for x in sell_options if x['source'] != 'fleaMarket']
        
        if not flea_listings: continue
        
        # Current lowest flea price
        curr_flea_price = min(l['price'] for l in flea_listings)
        
        # Best trader sell price (for instant profit calculation)
        best_trader_price = max((l['price'] for l in trader_listings), default=0)

        # 3. Strategy: Market Flip (Buy Flea -> Resell Flea)
        # We look for a 25% drop from the 24h average, but only if the market isn't crashing (7d check)
        
        potential_profit = 0
        roi = 0
        reason = ""
        is_deal = False

        # Scenario A: Trader Arbitrage (Buy on Flea, Sell to Trader immediately)
        # This is rare but 100% safe.
        if best_trader_price > curr_flea_price:
            profit = best_trader_price - curr_flea_price
            if profit > MIN_PROFIT_RUB:
                is_deal = True
                reason = f"ARBITRAGE: Buy Flea ({curr_flea_price}) -> Sell Trader ({best_trader_price})"
                potential_profit = profit
                roi = (profit / curr_flea_price) * 100

        # Scenario B: Market Snipe (Buy Low, Hold/Resell)
        # Price is < 75% of 24h average, AND 24h avg is healthy compared to 7d avg
        elif avg_24h > 0:
            market_stability = avg_24h / avg_7d if avg_7d > 0 else 0
            if curr_flea_price < (avg_24h * 0.75) and market_stability > 0.85:
                profit = avg_24h - curr_flea_price
                # Calculate ROI
                calc_roi = (profit / curr_flea_price) * 100
                
                if profit > MIN_PROFIT_RUB and calc_roi > MIN_ROI_PERCENT:
                    is_deal = True
                    reason = f"SNIPE: {int(mins_ago)}m old data. 25%+ below avg."
                    potential_profit = profit
                    roi = calc_roi

        if is_deal:
            alerts.append({
                "name": name,
                "buy_at": curr_flea_price,
                "sell_target": avg_24h if "SNIPE" in reason else best_trader_price,
                "profit": potential_profit,
                "roi": roi,
                "reason": reason,
                "age": f"{int(mins_ago)}m ago"
            })

    # Sort alerts by highest profit
    return sorted(alerts, key=lambda x: x['profit'], reverse=True)

def main():
    items = get_flat_item_list(USER_JSON_DATA)
    print(f"--- Advanced Market Monitor (Freshness Filter Active) ---")
    print(f"Tracking {len(items)} items.")
    print(f"Ignoring data older than {MAX_DATA_AGE_MINUTES} minutes.")
    
    while True:
        try:
            # print(".", end="", flush=True) # Heartbeat
            data = run_tarkov_query(items)
            deals = analyze_market(data)
            
            if deals:
                print(f"\n\n[{datetime.now().strftime('%H:%M:%S')}] FOUND {len(deals)} DEALS:")
                print(f"{'ITEM':<30} | {'BUY':<10} | {'PROFIT':<10} | {'AGE':<10} | {'TYPE'}")
                print("-" * 85)
                for d in deals:
                    print(f"{d['name'][:28]:<30} | {d['buy_at']:<10,} | {d['profit']:<10,} | {d['age']:<10} | {d['reason']}")
                
                # Windows Beep
                try:
                    import winsound
                    winsound.Beep(1500, 200)
                except:
                    pass
            
            time.sleep(CHECK_INTERVAL_SECONDS)
            
        except KeyboardInterrupt:
            sys.exit()
        except Exception as e:
            print(f"Error in loop: {e}")
            time.sleep(CHECK_INTERVAL_SECONDS)

if __name__ == "__main__":
    main()