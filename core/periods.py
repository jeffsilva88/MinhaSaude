from datetime import date, timedelta

DAY = timedelta(days=1)
PERIODS = {"day": "Dia", "week": "Semana", "month": "Mês", "year": "Ano"}


def window(day: date, period: str) -> tuple[date, date]:
    if period == "day":
        return day, day + DAY
    if period == "week":
        start = day - day.weekday() * DAY
        return start, start + 7 * DAY
    if period == "month":
        start = day.replace(day=1)
        return start, (start + 31 * DAY).replace(day=1)
    return day.replace(month=1, day=1), date(day.year + 1, 1, 1)
