"""SYNTHETIC data generators. Output is for pipeline testing and app demos ONLY.
Never present metrics from these files as real-world performance."""
import numpy as np
import pandas as pd

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def synthetic_bookings(seed=42, start="2015-07-01", end="2017-08-31"):
    """Same column layout as the public Hotel Booking Demand CSV (subset of columns)."""
    rng = np.random.default_rng(seed)
    rows = []
    for day in pd.date_range(start, end, freq="D"):
        season = 1 + 0.35 * np.sin(2 * np.pi * (day.dayofyear - 100) / 365)
        weekend = 1.25 if day.dayofweek in (4, 5) else 1.0
        n = rng.poisson(35 * season * weekend)
        for _ in range(n):
            weekend_nights = int(rng.choice([0, 1, 2], p=[0.45, 0.4, 0.15]))
            week_nights = int(rng.choice([0, 1, 2, 3, 4, 5], p=[0.1, 0.3, 0.25, 0.2, 0.1, 0.05]))
            if weekend_nights + week_nights == 0:
                week_nights = 1
            rows.append({
                "hotel": "City Hotel", "is_canceled": int(rng.random() < 0.3),
                "arrival_date_year": day.year, "arrival_date_month": MONTHS[day.month - 1],
                "arrival_date_day_of_month": day.day,
                "stays_in_weekend_nights": weekend_nights, "stays_in_week_nights": week_nights,
                "adr": round(max(20.0, rng.normal(80 * season, 15)), 2),
            })
    return pd.DataFrame(rows)


POS = ["The room was very clean", "Staff were friendly and helpful", "Great location close to everything",
       "Breakfast was delicious", "Comfortable bed and a quiet room", "Excellent value for money",
       "Check-in was quick and smooth", "I loved the view from the room"]
NEG = ["The room was dirty", "Staff were rude", "Very noisy at night", "The air conditioning did not work",
       "Check-in took far too long", "Overpriced for what we got", "The bathroom smelled bad",
       "Wi-Fi kept disconnecting"]
NEU = ["The stay was okay", "Service was average", "The room was fine, nothing special",
       "It was an acceptable hotel", "Neither good nor bad", "Average breakfast and an average room",
       "The location is fine but nothing stood out"]
OPEN = ["", "", "Overall, ", "To be honest, ", "During our stay, "]
CLOSE = ["", ".", " during our visit.", " this time."]


def synthetic_reviews(n=900, seed=42):
    rng = np.random.default_rng(seed)
    pools = {"POSITIVE": (POS, NEG), "NEGATIVE": (NEG, POS), "NEUTRAL": (NEU, POS + NEG)}
    out = []
    for i in range(n):
        label = ["POSITIVE", "NEGATIVE", "NEUTRAL"][i % 3]
        main, other = pools[label]
        parts = [str(rng.choice(OPEN)) + str(rng.choice(main))]
        if rng.random() < 0.35:
            parts.append(str(rng.choice(main)))
        if rng.random() < 0.08:  # a little contradictory noise
            parts.append(str(rng.choice(other)))
        text = ". ".join(parts) + str(rng.choice(CLOSE))
        out.append({"text": text, "label": label})
    return pd.DataFrame(out).sample(frac=1, random_state=seed).reset_index(drop=True)
