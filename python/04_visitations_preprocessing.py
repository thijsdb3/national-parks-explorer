import pandas as pd

df = pd.read_csv("../data/raw/visitations.csv")

# Normalize park codes
df["UnitCode"] = df["UnitCode"].str.strip().str.lower()

# Keep total recreation visits
df = df[df["Statistic"] == "TRV"]

# Keep 2015–2025
df = df[df["Year"].between(2015, 2025)]

# Aggregate monthly visitation into annual totals
annual_visitations = (
    df.groupby(["UnitCode", "Year"], as_index=False)["Value"]
      .sum()
)



annual_visitations = (
    annual_visitations.groupby(["UnitCode", "Year"], as_index=False)["Value"]
    .sum()
)

# Pivot years into columns
annual_visitations = annual_visitations.pivot(
    index="UnitCode",
    columns="Year",
    values="Value"
).reset_index()

# Rename columns
annual_visitations = annual_visitations.rename(columns={
    "UnitCode": "parkCode"
})

annual_visitations.columns = [
    "parkCode" if col == "parkCode" else f"visitors_{int(col)}"
    for col in annual_visitations.columns
]

# Convert visitor counts to nullable integers
visitor_columns = [
    col for col in annual_visitations.columns
    if col.startswith("visitors_")
]

annual_visitations[visitor_columns] = (
    annual_visitations[visitor_columns].astype("Int64")
)

# Keep only parks in the parks dataset
parks = pd.read_csv("../data/processed/national_parks.csv")

annual_visitations = annual_visitations[
    annual_visitations["parkCode"].isin(parks["parkCode"])
]

# Save
annual_visitations.to_csv(
    "../data/processed/annual_visitations.csv",
    index=False
)