"""Output formatting using Rich."""

from datetime import date

from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .calendar import CalendarEvent
from .lunar import LunarInfo, format_lunar_date, get_days_since_solar_term
from .travel import TravelTime, format_travel_time, suggest_departure_time
from .weather import WeatherInfo, format_weather

console = Console()


def format_header(target_date: date, lunar_info: LunarInfo) -> Panel:
    """Create the header panel with date and lunar info."""
    # Format date
    date_str = target_date.strftime("%Y年%m月%d日")
    weekday_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    weekday = weekday_names[target_date.weekday()]

    # Format lunar date
    lunar_str = format_lunar_date(lunar_info)

    # Build title
    title_parts = [f"📅 每日简报 - {date_str} ({weekday})"]
    subtitle_parts = [lunar_str]

    # Add solar term info
    if lunar_info.solar_term_date:
        days_since = get_days_since_solar_term(lunar_info)
        if days_since is not None and days_since > 0:
            subtitle_parts.append(f"{lunar_info.solar_term}后第{days_since}天")
        elif lunar_info.solar_term:
            subtitle_parts.append(f"今日{lunar_info.solar_term}")

    # Add festival if any
    if lunar_info.festival:
        subtitle_parts.append(f"· {lunar_info.festival}")

    title = title_parts[0]
    subtitle = " · ".join(subtitle_parts)

    content = Text()
    content.append(title, style="bold cyan")
    content.append("\n")
    content.append(subtitle, style="dim")

    return Panel(content, border_style="cyan", padding=(1, 2))


def format_weather_section(weather_data: dict[str, WeatherInfo | None]) -> Panel:
    """Create the weather section panel."""
    content = Text()

    for i, (location, weather) in enumerate(weather_data.items()):
        if i > 0:
            content.append("\n")

        if weather:
            icon = weather.condition_icon
            content.append(f"{icon} {location}: ", style="bold")
            content.append(format_weather(weather))
        else:
            content.append(f"🌤️ {location}: ", style="bold")
            content.append("天气数据获取失败", style="dim")

    return Panel(
        content,
        title="🌤️ 今日天气",
        title_align="left",
        border_style="blue",
        padding=(0, 1),
    )


def format_events_table(events: list[CalendarEvent]) -> Table:
    """Create a table of calendar events."""
    table = Table(
        show_header=True,
        header_style="bold magenta",
        border_style="dim",
        padding=(0, 1),
    )

    table.add_column("时间", style="cyan", width=12)
    table.add_column("事件", style="white", width=20)
    table.add_column("地点", style="dim", width=25)

    for event in events:
        if event.is_all_day:
            time_str = "全天"
        else:
            time_str = event.start_time.strftime("%H:%M")

        # Truncate long summaries
        summary = event.summary[:20] + "..." if len(event.summary) > 20 else event.summary
        location = event.location or "-"
        if len(location) > 25:
            location = location[:22] + "..."

        table.add_row(time_str, summary, location)

    return table


def format_events_section(events: list[CalendarEvent]) -> Panel:
    """Create the events section panel."""
    if not events:
        return Panel(
            Text("今天没有日程安排 🎉", style="dim"),
            title="📋 今日日程",
            title_align="left",
            border_style="green",
        )

    content = Group(
        Text(f"共 {len(events)} 个事件"),
        Text(""),
        format_events_table(events),
    )

    return Panel(
        content,
        title="📋 今日日程",
        title_align="left",
        border_style="green",
        padding=(0, 1),
    )


def format_travel_section(
    events: list[CalendarEvent],
    travel_times: list[tuple[CalendarEvent, CalendarEvent, TravelTime | None]],
) -> Panel | None:
    """Create the travel time section panel."""
    # Filter events with locations and consecutive pairs
    relevant_pairs = [
        (e1, e2, t) for e1, e2, t in travel_times if t is not None and e1.location and e2.location
    ]

    if not relevant_pairs:
        return None

    content = Text()

    for i, (event1, event2, travel) in enumerate(relevant_pairs):
        if i > 0:
            content.append("\n\n")

        if travel:
            # Format travel info
            content.append("🚗 ", style="bold")
            content.append(f"{event1.location or '上一地点'}")
            content.append(" → ", style="dim")
            content.append(f"{event2.location or '下一地点'}: ")
            content.append(format_travel_time(travel), style="yellow")

            # Suggest departure time
            departure = suggest_departure_time(travel, event2.start_time)
            content.append(f"\n   建议 {departure.strftime('%H:%M')} 出发", style="dim")

    return Panel(
        content,
        title="🚗 通勤提醒",
        title_align="left",
        border_style="yellow",
        padding=(0, 1),
    )


def format_lunar_section(lunar_info: LunarInfo) -> Panel | None:
    """Create the lunar tips section panel."""
    if not lunar_info.yi and not lunar_info.ji:
        return None

    content = Text()

    if lunar_info.yi:
        content.append("✅ 今日宜: ", style="green")
        content.append("、".join(lunar_info.yi))

    if lunar_info.ji:
        if lunar_info.yi:
            content.append("\n")
        content.append("❌ 今日忌: ", style="red")
        content.append("、".join(lunar_info.ji))

    return Panel(
        content,
        title="⚡ 农历提示",
        title_align="left",
        border_style="magenta",
        padding=(0, 1),
    )


def print_briefing(
    target_date: date,
    lunar_info: LunarInfo,
    weather_data: dict[str, WeatherInfo | None],
    events: list[CalendarEvent],
    travel_times: list[tuple[CalendarEvent, CalendarEvent, TravelTime | None]],
) -> None:
    """Print the complete daily briefing."""
    console.clear()

    # Header
    console.print(format_header(target_date, lunar_info))
    console.print()

    # Weather
    if weather_data:
        console.print(format_weather_section(weather_data))
        console.print()

    # Events
    console.print(format_events_section(events))
    console.print()

    # Travel times
    travel_section = format_travel_section(events, travel_times)
    if travel_section:
        console.print(travel_section)
        console.print()

    # Lunar tips
    lunar_section = format_lunar_section(lunar_info)
    if lunar_section:
        console.print(lunar_section)
        console.print()


def print_error(message: str) -> None:
    """Print an error message."""
    console.print(Panel(
        Text(message, style="red"),
        title="❌ 错误",
        title_align="left",
        border_style="red",
    ))


def print_warning(message: str) -> None:
    """Print a warning message."""
    console.print(Panel(
        Text(message, style="yellow"),
        title="⚠️ 警告",
        title_align="left",
        border_style="yellow",
    ))
