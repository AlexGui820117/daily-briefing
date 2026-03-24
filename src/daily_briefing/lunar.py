"""Chinese lunar calendar conversion and information."""

from dataclasses import dataclass
from datetime import date, datetime

import cnlunar


@dataclass
class LunarInfo:
    """Chinese lunar calendar information for a date."""

    solar_date: date
    lunar_year: int
    lunar_month: int
    lunar_day: int
    lunar_month_name: str
    lunar_day_name: str
    lunar_year_name: str  # 干支年
    solar_term: str | None  # 节气
    solar_term_date: date | None  # 节气日期
    festival: str | None  # 传统节日
    yi: list[str]  # 宜
    ji: list[str]  # 忌


# Chinese numerals for lunar dates
LUNAR_MONTH_NAMES = [
    "正月", "二月", "三月", "四月", "五月", "六月",
    "七月", "八月", "九月", "十月", "冬月", "腊月",
]

LUNAR_DAY_NAMES = [
    "初一", "初二", "初三", "初四", "初五", "初六", "初七", "初八", "初九", "初十",
    "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
    "廿一", "廿二", "廿三", "廿四", "廿五", "廿六", "廿七", "廿八", "廿九", "三十",
]


def get_lunar_info(target_date: date | None = None) -> LunarInfo:
    """
    Get Chinese lunar calendar information for a date.

    Args:
        target_date: The date to get lunar info for. Defaults to today.

    Returns:
        LunarInfo object with lunar calendar details.
    """
    if target_date is None:
        target_date = date.today()

    # cnlunar requires a datetime object
    target_datetime = datetime.combine(target_date, datetime.min.time())

    # Use cnlunar library for lunar calendar conversion
    lunar = cnlunar.Lunar(target_datetime, godType="8char")

    # Get lunar date components
    lunar_year = lunar.lunarYear
    lunar_month = lunar.lunarMonth
    lunar_day = lunar.lunarDay

    # Get lunar month and day names
    lunar_month_name = (
        LUNAR_MONTH_NAMES[lunar_month - 1] if 1 <= lunar_month <= 12 else str(lunar_month)
    )
    lunar_day_name = LUNAR_DAY_NAMES[lunar_day - 1] if 1 <= lunar_day <= 30 else str(lunar_day)

    # Get year in Gan-Zhi (干支) format
    lunar_year_name = f"{lunar.year8Char[:2]}年"

    # Get solar term (节气)
    solar_term = None
    today_term = lunar.todaySolarTerms if hasattr(lunar, 'todaySolarTerms') else None
    if today_term and today_term != "无":
        solar_term = str(today_term)

    # Check for the most recent solar term date
    solar_term_date = None
    try:
        # Get all solar terms for this year
        terms_dict = lunar.thisYearSolarTermsDic
        current_date = target_date

        # Find the most recent solar term
        recent_term_date = None
        recent_term_name = None
        for term_name, term_tuple in terms_dict.items():
            if term_tuple and isinstance(term_tuple, tuple) and len(term_tuple) == 2:
                month, day = term_tuple
                term_date = date(target_date.year, month, day)
                if term_date <= current_date:
                    if recent_term_date is None or term_date > recent_term_date:
                        recent_term_date = term_date
                        recent_term_name = term_name

        if recent_term_date:
            solar_term_date = recent_term_date
            if not solar_term:  # Only set term name if not already set
                solar_term = recent_term_name
    except Exception:
        pass

    # Get traditional festival if any
    festival = None
    try:
        holidays = lunar.get_otherLunarHolidays()
        if holidays:
            festival = str(holidays)
    except Exception:
        pass

    # Get Yi (宜) and Ji (忌) from the lunar calendar
    yi = []
    ji = []
    if hasattr(lunar, 'goodThing') and lunar.goodThing:
        yi = [str(item) for item in lunar.goodThing if item]
    if hasattr(lunar, 'badThing') and lunar.badThing:
        ji = [str(item) for item in lunar.badThing if item]

    return LunarInfo(
        solar_date=target_date,
        lunar_year=lunar_year,
        lunar_month=lunar_month,
        lunar_day=lunar_day,
        lunar_month_name=lunar_month_name,
        lunar_day_name=lunar_day_name,
        lunar_year_name=lunar_year_name,
        solar_term=solar_term,
        solar_term_date=solar_term_date,
        festival=festival,
        yi=yi[:5] if yi else [],  # Limit to 5 items for display
        ji=ji[:5] if ji else [],
    )


def get_days_since_solar_term(lunar_info: LunarInfo) -> int | None:
    """
    Get the number of days since the last solar term.

    Args:
        lunar_info: Lunar calendar information.

    Returns:
        Number of days since the last solar term, or None if not available.
    """
    if lunar_info.solar_term_date is None:
        return None

    delta = lunar_info.solar_date - lunar_info.solar_term_date
    return max(0, delta.days)


def format_lunar_date(lunar_info: LunarInfo) -> str:
    """
    Format lunar date for display.

    Args:
        lunar_info: Lunar calendar information.

    Returns:
        Formatted string like "农历二月十四".
    """
    return f"农历{lunar_info.lunar_month_name}{lunar_info.lunar_day_name}"
