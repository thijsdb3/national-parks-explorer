
import os
import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

NPS_API_KEY = os.getenv("NPS_API_KEY")

if not NPS_API_KEY:
    raise ValueError("NPS_API_KEY not found")

url = "https://developer.nps.gov/api/v1/visitorcenters"

headers = {
    "X-Api-Key": NPS_API_KEY
}

all_centers = []
start = 0
limit = 1000

while True:
    response = requests.get(
        url,
        headers=headers,
        params={
            "limit": limit,
            "start": start
        }
    )

    response.raise_for_status()
    result = response.json()

    centers = result.get("data", [])
    all_centers.extend(centers)

    if len(centers) < limit:
        break

    start += limit

df = pd.json_normalize(all_centers)

print(f"Retrieved {len(df)} visitor centers")
print(df.columns.tolist())
print(df.head().to_string())

# Convert API response to a DataFrame
visitor_centers = pd.json_normalize(all_centers)

# Keep only the columns needed for the routing analysis
visitor_centers = visitor_centers[
    [
        "parkCode",
        "name",
        "latitude",
        "longitude",
        "description"
    ]
].copy()

# Match the visitor centers to the parks in our project
parks = pd.read_csv("../data/processed/national_parks.csv")

visitor_centers["parkCode"] = (
    visitor_centers["parkCode"].str.strip().str.lower()
)

parks["parkCode"] = parks["parkCode"].str.strip().str.lower()

visitor_centers = visitor_centers[
    visitor_centers["parkCode"].isin(parks["parkCode"])
].copy()

# Ensure coordinates are numeric
visitor_centers["latitude"] = pd.to_numeric(
    visitor_centers["latitude"],
    errors="coerce"
)

visitor_centers["longitude"] = pd.to_numeric(
    visitor_centers["longitude"],
    errors="coerce"
)

# Remove records without valid coordinates
visitor_centers = visitor_centers.dropna(
    subset=["latitude", "longitude"]
)

# Save the filtered dataset
visitor_centers.to_csv(
    "../data/processed/visitor_centers.csv",
    index=False
)

# Inspect coverage
print(f"Visitor centers matched to parks: {len(visitor_centers)}")
print(
    visitor_centers.groupby("parkCode")
    .size()
    .describe()
)

print("\nNumber of visitor centers per park:")
print(
    visitor_centers.groupby("parkCode")
    .size()
    .sort_values(ascending=False)
    .to_string()
)

parks_without_centers = set(parks["parkCode"]) - set(
    visitor_centers["parkCode"]
)

print("\nParks without visitor centers:")
print(sorted(parks_without_centers))
