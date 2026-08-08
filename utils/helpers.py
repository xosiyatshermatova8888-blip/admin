from math import ceil

PER_PAGE = 10


def format_money(amount: int) -> str:
    return f"{amount:,}".replace(",", " ")


def paginate(total: int, page: int, per_page: int = PER_PAGE) -> tuple[int, int]:
    """(offset, total_pages)"""
    total_pages = max(1, ceil(total / per_page))
    page = min(max(1, page), total_pages)
    return (page - 1) * per_page, total_pages


def chunk_list(items: list, size: int = PER_PAGE) -> list[list]:
    return [items[i : i + size] for i in range(0, len(items), size)]