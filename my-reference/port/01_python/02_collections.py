"""리스트와 딕셔너리의 조회·필터·변환을 한 흐름으로 확인한다."""

hotels = [
    {"name": "A 호텔", "price": 120_000, "rating": 4.2},
    {"name": "B 호텔", "price": 180_000, "rating": 4.8},
    {"name": "C 호텔", "price": 90_000, "rating": 3.9},
]

recommended = [
    hotel["name"]
    for hotel in hotels
    if hotel["price"] <= 150_000 and hotel["rating"] >= 4.0
]

print(recommended)

