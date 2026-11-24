"""Deterministic synthetic orders and validated, nonoverlapping pagination."""

from dataclasses import asdict, dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Order:
    id: int
    customer: str
    total_cents: int
    status: str

    @property
    def total(self) -> str:
        return f"${Decimal(self.total_cents) / 100:.2f}"


ORDERS = tuple(
    Order(1001 + i, f"Customer {i + 1:02}", 1299 + i * 173,
          ("Paid", "Packing", "Shipped")[i % 3])
    for i in range(37)
)


def page_orders(page: int = 1, per_page: int = 15, orders=ORDERS) -> dict:
    """Use a half-open slice; page 1 ends at 1015 and page 2 starts at 1016."""
    if type(page) is not int or page < 1:
        raise ValueError("page must be a positive integer")
    if type(per_page) is not int or not 1 <= per_page <= 100:
        raise ValueError("per_page must be an integer between 1 and 100")
    total = len(orders)
    pages = max(1, (total + per_page - 1) // per_page)
    if page > pages:
        raise ValueError(f"page must be between 1 and {pages}")
    start = (page - 1) * per_page
    return {
        "page": page, "per_page": per_page, "total": total, "pages": pages,
        "items": [asdict(order) | {"total": order.total}
                  for order in orders[start:start + per_page]],
    }


def regression_report() -> dict:
    """Explain the historical boundary symptom without changing the working app."""
    ids = [order.id for order in ORDERS]
    # A second-page offset of 14 repeats the last item of the first 15-item page.
    seeded_page_one, seeded_page_two = ids[:15], ids[14:29]
    pages = [page_orders(page) for page in range(1, 4)]
    actual = [item["id"] for page in pages for item in page["items"]]
    return {
        "synthetic_fixture": True,
        "seeded_overlap": sorted(set(seeded_page_one) & set(seeded_page_two)),
        "fixed_page_one_last": pages[0]["items"][-1]["id"],
        "fixed_page_two_first": pages[1]["items"][0]["id"],
        "fixed_count": len(actual), "unique_count": len(set(actual)),
        "complete_and_ordered": actual == ids,
    }
