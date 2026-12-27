"""Every deadline is counted here, in plain code. Nothing else in FAITH adds days."""
from datetime import date, datetime, time, timedelta

def day(v): return v.date() if isinstance(v, datetime) else v if isinstance(v, date) else date.fromisoformat(str(v)[:10])
def moment(v):
    """A time as it was written. A day with no time is the start of that day."""
    return v if isinstance(v, datetime) else datetime.combine(v, time()) if isinstance(v, date) else datetime.fromisoformat(str(v))
def day_end(d): return datetime.combine(day(d), time(23, 59))
def add_business_days(d, n):
    d = day(d)
    while n:
        d += timedelta(1); n -= d.weekday() < 5
    return d
def add(start, amount, unit):
    """The last moment something is still on time. Hours run by the clock. Days end at 11:59 at night."""
    if unit == "hours": return moment(start) + timedelta(hours=amount)
    if unit == "days": return day_end(day(start) + timedelta(days=amount))
    if unit == "business days": return day_end(add_business_days(start, amount))
    if unit == "years":          # the same day of the year. February 29 ends on February 28
        d = day(start); n = d.year + amount; return day_end(d.replace(year=n) if (d.month, d.day) != (2, 29) else date(n, 2, 28))
    raise ValueError("Unknown unit " + unit)
def episode_day(start_of_care, d):
    """Day 1 is the start of care."""
    return (day(d) - day(start_of_care)).days + 1
def recert_window(start_of_care, on):
    """The five days to recertify for the 60-day period that holds this day: days 56 to 60, always from the original start."""
    n = (episode_day(start_of_care, on) - 1) // 60
    first = day(start_of_care) + timedelta(days=60 * n)
    return first + timedelta(days=55), first + timedelta(days=59)
