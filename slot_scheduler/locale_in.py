"""India-locale formatting: ₹, lakh/crore grouping, DD/MM/YYYY, IST."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
RUPEE = "₹"


def group_indian(digits: str) -> str:
    """'12345678' -> '1,23,45,678' (last 3 digits, then groups of 2)."""
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])


def format_number(value: int) -> str:
    """Integer with Indian digit grouping: 1234567 -> '12,34,567'."""
    sign = "-" if value < 0 else ""
    return sign + group_indian(str(abs(value)))


def format_inr_paise(paise: int) -> str:
    """Money stored as integer paise -> '₹1,23,45,678.90'."""
    if not isinstance(paise, int) or isinstance(paise, bool):
        raise TypeError("Amount must be an integer number of paise")
    sign = "-" if paise < 0 else ""
    rupees, remainder = divmod(abs(paise), 100)
    return f"{sign}{RUPEE}{group_indian(str(rupees))}.{remainder:02d}"


def format_inr_short(paise: int) -> str:
    """Compact form: '₹2.50 L' (lakh), '₹1.50 Cr' (crore); small amounts use full form."""
    rupees = abs(paise) / 100
    sign = "-" if paise < 0 else ""
    if rupees >= 1e7:
        return f"{sign}{RUPEE}{rupees / 1e7:.2f} Cr"
    if rupees >= 1e5:
        return f"{sign}{RUPEE}{rupees / 1e5:.2f} L"
    return format_inr_paise(paise)


def _to_ist(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("Datetime must be timezone-aware")
    return value.astimezone(IST)


def format_date(value) -> str:
    """date or aware datetime -> 'DD/MM/YYYY' (datetimes are shown in IST)."""
    if isinstance(value, datetime):
        value = _to_ist(value)
    return value.strftime("%d/%m/%Y")


def format_time(value: datetime) -> str:
    return _to_ist(value).strftime("%I:%M %p")


def format_time_range(start: datetime, end: datetime) -> str:
    return f"{format_time(start)}–{format_time(end)}"


def format_datetime(value: datetime) -> str:
    """'02/12/2026, 10:00 AM IST'"""
    return f"{format_date(value)}, {format_time(value)} IST"


def parse_date(text: str) -> date:
    """Parse 'DD/MM/YYYY'. Raises ValueError on bad input."""
    return datetime.strptime(text.strip(), "%d/%m/%Y").date()