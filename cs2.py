import math
from typing import List, Dict, Any, Tuple

# --- Configuration and Mock Data ---
# NOTE: In a real-world application, this data must be dynamically fetched
# from a CS2 skin price API (e.g., CSFloat, Skinport, BUFF) along with the
# min/max float values for every skin in the game.

# 1. Rarity Tiers (For reference)
RARITIES = {
    'Mil-Spec': 3,        # Blue
    'Restricted': 4,      # Purple
    'Classified': 5,      # Pink (Input for Red)
    'Covert': 6,          # Red (Output from Pink, Input for Gold)
    'Extraordinary': 7    # Gold (Knives/Gloves - Output from Red)
}

# 2. Mock Collection Data (Real data would be hundreds of collections and skins)
# We are simulating a 'Classified -> Covert' trade-up.
# The input skins come from Collection A and Collection B.
# The potential output skins are the Covert skins from Collection A and B.
COLLECTION_DATA = {
    # --- Input Collections (Classified Tier) ---
    "Collection A (Input)": {
        "output_rarity": "Covert",
        "output_skins": [
            {"name": "AWP | High Value Skin", "price_fn": 1200.00, "price_ft": 300.00, "min_float": 0.00, "max_float": 0.35},
            {"name": "AK-47 | Low Value Skin", "price_fn": 200.00, "price_ft": 50.00, "min_float": 0.00, "max_float": 0.50},
        ]
    },
    "Collection B (Input)": {
        "output_rarity": "Covert",
        "output_skins": [
            {"name": "M4A4 | Medium Value Skin", "price_fn": 400.00, "price_ft": 150.00, "min_float": 0.07, "max_float": 0.40},
            {"name": "P90 | Trash Value Skin", "price_fn": 50.00, "price_ft": 10.00, "min_float": 0.15, "max_float": 1.00},
        ]
    }
}

# --- Core Functions ---

def calculate_output_float(input_floats: List[float], output_min_float: float, output_max_float: float) -> float:
    """
    Calculates the resulting skin's float value based on the average input float
    and the specific float range of the target output skin.

    Formula: Output Float = Avg Input Float * (Max - Min Float of Output) + Min Float of Output
    """
    if not input_floats or len(input_floats) != 10:
        return 0.0

    avg_input_float = sum(input_floats) / 10
    float_range_diff = output_max_float - output_min_float
    # Use the input average float as the position within the output skin's range
    output_float = (avg_input_float * float_range_diff) + output_min_float

    # Clamp the result to ensure it stays within the defined range
    return max(output_min_float, min(output_max_float, output_float))


def determine_wear_condition(skin_float: float) -> str:
    """Maps a float value to a wear condition name."""
    if skin_float <= 0.07: return "Factory New (FN)"
    if skin_float <= 0.15: return "Minimal Wear (MW)"
    if skin_float <= 0.38: return "Field-Tested (FT)"
    if skin_float <= 0.45: return "Well-Worn (WW)"
    return "Battle-Scarred (BS)"


def get_price_for_float(skin_float: float, skin: Dict[str, Any]) -> float:
    """
    Simulates getting a price. In a real scenario, you'd use a market API
    to get the exact price for that specific skin/float/condition.
    Here, we use a simple linear interpolation between FN and FT prices.
    """
    condition = determine_wear_condition(skin_float)

    # Simplified pricing logic for demonstration
    if condition.startswith("Factory New"):
        return skin['price_fn']
    elif condition.startswith("Minimal Wear"):
        # Very rough estimate between FN and FT
        return skin['price_fn'] * 0.75 + skin['price_ft'] * 0.25
    elif condition.startswith("Field-Tested"):
        return skin['price_ft']
    elif condition.startswith("Well-Worn"):
        return skin['price_ft'] * 0.5
    else: # Battle-Scarred
        return skin['price_ft'] * 0.3


def calculate_expected_value(
    input_skins: List[Tuple[str, float, float]],  # (Collection Name, Input Price, Input Float)
    output_collections: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Calculates the Expected Value (EV) of the trade-up contract.
    EV = Sum(Probability of Skin * Expected Value of Skin) - Total Cost of Input

    The 'Expected Value of Skin' here is the price of the output skin at the
    predicted float.
    """
    if len(input_skins) != 10:
        return {"error": "A trade-up contract requires exactly 10 input skins."}

    total_input_cost = sum(price for _, price, _ in input_skins)
    total_expected_return = 0.0
    detailed_outcomes = []

    # 1. Calculate Average Input Float (Needed for all output skins)
    input_floats = [f for _, _, f in input_skins]
    avg_input_float = sum(input_floats) / 10

    # 2. Determine Collection Weights and Probabilities
    collection_counts = {}
    for collection, _, _ in input_skins:
        collection_counts[collection] = collection_counts.get(collection, 0) + 1

    # 3. Calculate EV
    for collection_name, count in collection_counts.items():
        if collection_name not in output_collections:
             # Should not happen if data is correctly structured
            continue

        collection_data = output_collections[collection_name]
        collection_probability = count / 10.0 # e.g., 6/10 = 0.6 (60%)
        num_output_skins = len(collection_data["output_skins"])
        probability_per_skin = collection_probability / num_output_skins # e.g., 0.6 / 4 = 0.15 (15%)

        for skin in collection_data["output_skins"]:
            # a. Predict Output Float
            predicted_float = calculate_output_float(
                input_floats,
                skin["min_float"],
                skin["max_float"]
            )
            # b. Get Price at Predicted Float
            predicted_price = get_price_for_float(predicted_float, skin)

            # c. Calculate Skin's contribution to EV
            skin_ev_contribution = predicted_price * probability_per_skin
            total_expected_return += skin_ev_contribution

            detailed_outcomes.append({
                "skin_name": skin["name"],
                "collection": collection_name,
                "chance": f"{probability_per_skin * 100:.2f}%",
                "predicted_float": f"{predicted_float:.5f}",
                "predicted_wear": determine_wear_condition(predicted_float),
                "predicted_price": f"${predicted_price:.2f}",
                "ev_contribution": f"${skin_ev_contribution:.2f}"
            })

    # 4. Final Calculation
    profit = total_expected_return - total_input_cost
    roi = (profit / total_input_cost) * 100 if total_input_cost > 0 else 0

    return {
        "summary": {
            "total_input_cost": f"${total_input_cost:.2f}",
            "total_expected_return": f"${total_expected_return:.2f}",
            "profit": f"${profit:.2f}",
            "roi": f"{roi:.2f}%",
            "average_input_float": f"{avg_input_float:.5f}"
        },
        "details": detailed_outcomes
    }


# --- Example Trade-Up Scenario (Classified -> Covert) ---
if __name__ == "__main__":
    print("--- CS2 Trade-Up Contract Analysis ---")
    print("Goal: Upgrade from Classified (Pink) to Covert (Red)\n")

    # A profitable trade-up often uses high-float/low-price skins from a collection
    # that has one very high-value output skin, and low-float input skins to secure a good float.

    # Scenario: 7 skins from Collection A (High-Value Output) and 3 skins from Collection B (Low-Value Output)
    # Total input cost is $7 * $35 + $3 * $15 = $290
    # Average input float should be low to target Factory New (e.g., aiming for < 0.07)
    INPUT_SKINS = [
        # 7 skins from Collection A (Cost $35 each, float 0.05)
        ("Collection A (Input)", 35.00, 0.05),
        ("Collection A (Input)", 35.00, 0.06),
        ("Collection A (Input)", 35.00, 0.07),
        ("Collection A (Input)", 35.00, 0.06),
        ("Collection A (Input)", 35.00, 0.05),
        ("Collection A (Input)", 35.00, 0.06),
        ("Collection A (Input)", 35.00, 0.07),

        # 3 skins from Collection B (Cost $15 each, float 0.06)
        ("Collection B (Input)", 15.00, 0.06),
        ("Collection B (Input)", 15.00, 0.05),
        ("Collection B (Input)", 15.00, 0.07),
    ]

    result = calculate_expected_value(INPUT_SKINS, COLLECTION_DATA)

    if "error" in result:
        print(f"Error: {result['error']}")
    else:
        print(f"Input Rarity: Classified (Pink)")
        print(f"Output Rarity: Covert (Red)")
        print(f"Average Input Float: {result['summary']['average_input_float']}")
        print("-" * 40)
        print("Trade Up Summary:")
        print(f"Total Input Cost: {result['summary']['total_input_cost']}")
        print(f"Total Expected Return: {result['summary']['total_expected_return']}")
        print(f"--- Profit: {result['summary']['profit']} ---")
        print(f"--- ROI: {result['summary']['roi']} ---")
        print("-" * 40)
        print("Detailed Outcome Probabilities:")
        for detail in result["details"]:
            print(f"  > {detail['skin_name']} ({detail['collection']})")
            print(f"    Chance: {detail['chance']}, Predicted Wear: {detail['predicted_wear']}")
            print(f"    Predicted Price: {detail['predicted_price']}, EV Contrib: {detail['ev_contribution']}\n")


    # --- Example Trade-Up Scenario 2 (Covert -> Extraordinary/Knives/Gloves) ---
    print("\n\n--- Scenario 2: Covert (Red) -> Extraordinary (Gold/Knives) ---")
    print("Goal: Upgrade from Covert (Red) to Extraordinary (Gold/Knives)")

    # Define a new mock collection pool for Covert inputs -> Extraordinary outputs
    KNIFE_GLOVE_COLLECTION_DATA = {
        "Case A (Input)": {
            "output_rarity": "Extraordinary",
            "output_skins": [
                {"name": "★ High Value Knife (FN)", "price_fn": 4000.00, "price_ft": 900.00, "min_float": 0.00, "max_float": 0.08},
                {"name": "★ Low Value Glove (FT)", "price_fn": 300.00, "price_ft": 100.00, "min_float": 0.15, "max_float": 0.80},
            ]
        },
        "Case B (Input)": {
            "output_rarity": "Extraordinary",
            "output_skins": [
                {"name": "★ Mediocre Glove (WW)", "price_fn": 150.00, "price_ft": 80.00, "min_float": 0.38, "max_float": 0.70},
            ]
        }
    }

    # Scenario: 9 skins from Case A, 1 skin from Case B (cost $150 each)
    # Total input cost is 10 * $150 = $1500
    INPUT_SKINS_2 = [("Case A (Input)", 150.00, 0.05)] * 9 + [("Case B (Input)", 150.00, 0.05)] * 1

    result_2 = calculate_expected_value(INPUT_SKINS_2, KNIFE_GLOVE_COLLECTION_DATA)

    if "error" in result_2:
        print(f"Error: {result_2['error']}")
    else:
        print(f"Input Rarity: Covert (Red)")
        print(f"Output Rarity: Extraordinary (Gold/Knives)")
        print(f"Average Input Float: {result_2['summary']['average_input_float']}")
        print("-" * 40)
        print("Trade Up Summary:")
        print(f"Total Input Cost: {result_2['summary']['total_input_cost']}")
        print(f"Total Expected Return: {result_2['summary']['total_expected_return']}")
        print(f"--- Profit: {result_2['summary']['profit']} ---")
        print(f"--- ROI: {result_2['summary']['roi']} ---")
        print("-" * 40)

        # Print the key success factor
        knife_chance = next(
            (
                float(d['chance'].replace('%', ''))
                for d in result_2['details']
                if 'Knife' in d['skin_name']
            ),
            0.0
        )
        print(f"Key Success Factor: {knife_chance:.2f}% chance for a High Value Knife.")
