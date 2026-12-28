def parse_price(text):
    """Turn '12,50' into cents, an integer."""
    return int(round(float(text.replace(",", ".")) * 100))


def format_price(cents):
    """Format cents as a euro amount with a comma."""
    return f"\u20ac {cents / 100:.2f}".replace(".", ",")


def price_label(text):
    """Parse and format in one step."""
    return format_price(parse_price(text))


def slugify(title):
    """Lowercase words joined by hyphens, for file names."""
    return "-".join(title.lower().split())
