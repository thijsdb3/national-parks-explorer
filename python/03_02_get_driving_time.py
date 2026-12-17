
import os

import openrouteservice
import pandas as pd
from dotenv import load_dotenv

from methods import LA_LAT, LA_LON

load_dotenv()

ORS_API_KEY = os.getenv("ORS_API_KEY")

if not ORS_API_KEY:
    raise ValueError("ORS_API_KEY not found in .env")

client = openrouteservice.Client(
    key=ORS_API_KEY,
    base_url="https://api.heigit.org/openrouteservice"
)
# Load park and visitor-center data
parks = pd.read_csv("../data/processed/national_parks.csv")
visitor_centers = pd.read_csv(
    "../data/processed/visitor_centers.csv"
)

# Normalize park codes
parks["parkCode"] = parks["parkCode"].str.strip().str.lower()
visitor_centers["parkCode"] = (
    visitor_centers["parkCode"].str.strip().str.lower()
)

# Keep only visitor centers with valid coordinates
visitor_centers = visitor_centers.dropna(
    subset=["latitude", "longitude"]
).copy()

# Rename fields to distinguish visitor-center coordinates
visitor_centers = visitor_centers.rename(columns={
    "name": "visitor_center",
    "latitude": "vc_latitude",
    "longitude": "vc_longitude"
})

# Create coordinates: LA first, followed by every visitor center
coordinates = [(LA_LON, LA_LAT)]

coordinates.extend(
    zip(
        visitor_centers["vc_longitude"],
        visitor_centers["vc_latitude"]
    )
)

# Request driving distances and durations
matrix = client.distance_matrix(
    locations=coordinates,
    profile="driving-car",
    metrics=["distance", "duration"],
    sources=[0],
    destinations=list(range(1, len(coordinates))),
    units="m"
)

distances = matrix["distances"][0]
durations = matrix["durations"][0]

# Add routing results to visitor-center data
visitor_centers["driving_distance_miles"] = [
    round(d / 1609.344, 1) if d is not None else None
    for d in distances
]

visitor_centers["driving_time_hours"] = [
    round(t / 3600, 2) if t is not None else None
    for t in durations
]

visitor_centers["driving_route_found"] = [
    d is not None and t is not None
    for d, t in zip(distances, durations)
]

# Keep only successful routes
successful_routes = visitor_centers[
    visitor_centers["driving_route_found"]
].copy()

# Select the fastest visitor-center route for each park
best_routes = (
    successful_routes
    .sort_values("driving_time_hours")
    .drop_duplicates(subset="parkCode")
)

# Keep the relevant columns
best_routes = best_routes[
    [
        "parkCode",
        "visitor_center",
        "vc_latitude",
        "vc_longitude",
        "driving_distance_miles",
        "driving_time_hours",
        "driving_route_found"
    ]
]

# Merge results into parks
parks = parks.merge(
    best_routes,
    on="parkCode",
    how="left"
)

# Rename old park-coordinate routing fields for comparison
parks = parks.rename(columns={
    "driving_distance_from_la_miles":
        "driving_distance_park_point_miles",
    "driving_time_from_la_hours":
        "driving_time_park_point_hours",
    "driving_route_found":
        "park_point_route_found"
})

# Save updated park dataset
parks.to_csv(
    "../data/processed/national_parks.csv",
    index=False
)

# Save individual visitor-center routes for inspection
visitor_centers.to_csv(
    "../data/processed/visitor_center_routes.csv",
    index=False
)

# Report coverage
print(
    f"Visitor-center routes found: "
    f"{visitor_centers['driving_route_found'].sum()} "
    f"/ {len(visitor_centers)}"
)

print(
    f"Parks with a visitor-center route: "
    f"{parks['driving_time_hours'].notna().sum()} "
    f"/ {len(parks)}"
)

print("\nParks without a successful visitor-center route:")

print(
    parks.loc[
        parks["driving_time_hours"].isna(),
        "Park Name"
    ].to_string(index=False)
)

print("\nBest visitor-center routes:")

print(
    parks[
        [
            "Park Name",
            "visitor_center",
            "driving_distance_miles",
            "driving_time_hours"
        ]
    ]
    .sort_values("driving_time_hours")
    .to_string(index=False)
)

