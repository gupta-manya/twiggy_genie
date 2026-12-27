
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

def load_json(filename):
    with open(DATA_DIR / filename, "r", encoding="utf-8") as f:
        return json.load(f)

restaurants = load_json("restaurants.json")
dishes = load_json("dishes.json")
intents = load_json("intents.json")

print("DATASET VERIFICATION")
print("--------------------")

print("Restaurants:", len(restaurants))
print("Dishes:", len(dishes))
print("Sample intents:", len(intents))

print("\nFirst restaurant:")
print(restaurants[0])

print("\nFirst dish:")
print(dishes[0])

print("\nFirst intent:")
print(intents[0])

# Verify important dataset IDs
assert restaurants[0]["id"] == "R001"
assert dishes[0]["id"] == "D0001"

assert len(restaurants) == 120
assert len(dishes) == 3000
assert len(intents) == 40

print("\nAll dataset checks passed!")
