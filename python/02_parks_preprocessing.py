import pandas as pd
from python.methods import calculate_distance_from_la

np_data = pd.read_csv("../data/raw/parks_raw.csv")

#filtering to only National Parks instead of National Historic , National Recreation,....
# some manual checking was unfortunately required for this step
np_data = np_data[
    np_data["designation"].isin([
        "National Park",
        "National Park & Preserve",
        "National Parks"
    ])
    | np_data["parkCode"].isin(["redw","npsa"])
]

np_data = np_data.drop_duplicates("parkCode")

# Split Sequoia & Kings Canyon into two separate records
seki = np_data[np_data["parkCode"] == "seki"].copy()

if not seki.empty:
    sequoia = seki.copy()
    sequoia["parkCode"] = "seki"
    sequoia["name"] = "Sequoia National Park"

    kings_canyon = seki.copy()
    kings_canyon["parkCode"] = "kica"
    kings_canyon["name"] = "Kings Canyon National Park"

    # Replace combined record with the two individual records
    np_data = np_data[np_data["parkCode"] != "seki"]

    np_data = pd.concat(
        [np_data, sequoia, kings_canyon],
        ignore_index=True
    )

# Keep one record per park
np_data = np_data.drop_duplicates("parkCode")
print(np_data.shape)

np_data["state"] = np_data["states"].str.strip()
park_states = np_data.drop(columns="states")
np_data.rename(columns={"name": "Park Name"}, inplace=True)
keep_columns = [
    "parkCode",
    "Park Name",
    "latitude",
    "longitude",
    "state"
]
np_data["latitude"] = pd.to_numeric(np_data["latitude"])
np_data["longitude"] = pd.to_numeric(np_data["longitude"])

np_data = np_data[keep_columns]

np_data["distance_from_la_miles"] = calculate_distance_from_la(np_data)


# Save processed data
np_data.to_csv("../data/processed/national_parks.csv", index=False)

