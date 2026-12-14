"""dataclass로 상태를 표현하고 메서드로 동작을 묶는다."""

from dataclasses import dataclass


@dataclass
class Hotel:
    name: str
    price: int
    rating: float

    def is_recommended(self, budget: int, minimum_rating: float = 4.0) -> bool:
        return self.price <= budget and self.rating >= minimum_rating


hotel = Hotel("Port Hotel", 130_000, 4.6)
print(hotel.is_recommended(150_000))

