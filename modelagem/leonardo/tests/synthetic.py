"""Dados sinteticos com o mesmo esquema de listings_aggregated.csv (so as colunas usadas).

Servem para testar o pipeline de modelagem sem os dados reais. Os numeros NAO representam Sao
Paulo: so respeitam as relacoes mecanicas do arquivo (ocupacao = min(255, 2 x avaliacoes x
max(3, minimum_nights)), receita = preco x ocupacao, colunas de distrito constantes).
"""

import json

import numpy as np
import pandas as pd

ROOM_TYPES = ["Entire home/apt", "Private room", "Shared room", "Hotel room"]
PROPERTY_TYPES = ["Entire rental unit", "Entire home", "Private room in home", "Room in hotel"]
AMENITIES = ["Wifi", "Kitchen", "Air conditioning", "Pool", "Parking", "Washer", "TV", "Gym"]


def make_listings(n=1500, n_distritos=16, seed=0):
    rng = np.random.default_rng(seed)
    side = int(np.ceil(np.sqrt(n_distritos)))
    names = [f"DISTRITO {i:02d}" for i in range(n_distritos)]
    cx = np.array([i % side for i in range(n_distritos)], dtype=float)
    cy = np.array([i // side for i in range(n_distritos)], dtype=float)

    weights = rng.dirichlet(np.ones(n_distritos) * 0.8)
    dist_idx = rng.choice(n_distritos, size=n, p=weights)
    lat = -23.55 + (cy[dist_idx] + rng.uniform(0, 1, n)) * 0.02
    lon = -46.63 + (cx[dist_idx] + rng.uniform(0, 1, n)) * 0.02

    centrality = 1 - np.hypot(cx - cx.mean(), cy - cy.mean()) / np.hypot(side, side)
    iptu = 40 + 120 * centrality + rng.normal(0, 5, n_distritos)
    poi = np.maximum(0, 30 * centrality**2 + rng.normal(0, 2, n_distritos))
    crime = np.maximum(100, 2500 * (0.4 + centrality) + rng.normal(0, 200, n_distritos))
    pop = rng.integers(40_000, 300_000, n_distritos)
    area = rng.uniform(3, 40, n_distritos)
    source = np.where(np.arange(n_distritos) % 5 == 4, "nearest-imputed", "dp-direct")
    poi[0] = 0.0  # um distrito sem POI (caso dos 6 distritos zerados do OSM)
    poi_total = np.round(poi * area).astype(int)

    room = rng.choice(ROOM_TYPES, size=n, p=[0.72, 0.2, 0.03, 0.05])
    ptype = np.where(
        room == "Entire home/apt",
        rng.choice(PROPERTY_TYPES[:2], size=n, p=[0.8, 0.2]),
        np.where(room == "Hotel room", PROPERTY_TYPES[3], PROPERTY_TYPES[2]),
    )
    acc = np.where(room == "Entire home/apt", rng.integers(1, 9, n), rng.integers(1, 4, n))
    bedrooms = np.where(room == "Entire home/apt", np.clip(acc // 2, 1, 4), 1).astype(float)
    bedrooms[rng.random(n) < 0.15] = np.nan
    beds = np.clip(acc // 2 + 1, 1, 6).astype(float)
    baths = np.clip(acc // 3 + 1, 1, 3).astype(float)
    btext = np.where(rng.random(n) < 0.2, "1 shared bath", "1 private bath")

    # hosts: alguns grandes (varios anuncios no mesmo predio)
    host = rng.integers(0, n // 3, n)
    big = rng.random(n) < 0.15
    host[big] = rng.integers(0, 8, big.sum())

    am_lists = [
        json.dumps(list(rng.choice(AMENITIES, size=rng.integers(2, len(AMENITIES)), replace=False)))
        for _ in range(n)
    ]

    log_price = (
        4.3
        + 0.12 * acc
        + 0.5 * centrality[dist_idx]
        + (room != "Entire home/apt") * -0.5
        + rng.normal(0, 0.35, n)
    )
    price = np.exp(log_price)
    price[rng.random(n) < 0.08] = np.nan

    base_rate = 0.05 + 0.5 * centrality[dist_idx] + 0.02 * (room == "Entire home/apt")
    reviews_ltm = rng.poisson(np.clip(base_rate * 3, 0, None))
    min_nights = rng.choice([1, 2, 3, 5, 30], size=n, p=[0.5, 0.2, 0.15, 0.1, 0.05])
    occupancy = np.minimum(255, 2 * reviews_ltm * np.maximum(3, min_nights)).astype(float)
    revenue = price * occupancy

    df = pd.DataFrame(
        {
            "id": np.arange(1, n + 1),
            "host_id": host,
            "latitude": lat,
            "longitude": lon,
            "distrito": [names[i] for i in dist_idx],
            "room_type": room,
            "property_type": ptype,
            "accommodates": acc,
            "bedrooms": bedrooms,
            "beds": beds,
            "bathrooms": baths,
            "bathrooms_text": btext,
            "amenities": am_lists,
            "minimum_nights": min_nights,
            "price_num": price,
            "number_of_reviews_ltm": reviews_ltm,
            "estimated_occupancy_l365d": occupancy,
            "estimated_revenue_l365d": revenue,
        }
    )
    dist = pd.DataFrame(
        {
            "distrito": names,
            "regiao5": np.where(cy < side / 2, "Norte", "Sul"),
            "iptu_venal_m2_median": iptu,
            "iptu_idade_median": rng.uniform(10, 40, n_distritos),
            "iptu_share_apto": rng.uniform(0.1, 0.9, n_distritos),
            "poidens_total": poi,
            "poi_total": poi_total,
            "poidens_tourism_attraction": poi * 0.3,
            "poidens_amenity_bar": poi * 0.7,
            "crime_total_100k": crime,
            "crime_patrimonial_100k": crime * 0.85,
            "crime_violento_100k": crime * 0.3,
            "populacao_2022": pop,
            "area_km2": area,
            "crime_source": source,
        }
    )
    return df.merge(dist, on="distrito", how="left")
