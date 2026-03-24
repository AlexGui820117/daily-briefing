"""CLI entry point for daily-briefing."""

import asyncio
from datetime import date, datetime
from typing import Annotated

import typer
from rich.progress import Progress, SpinnerColumn, TextColumn

from . import formatter
from .calendar import CalendarClient
from .config import settings
from .lunar import get_lunar_info
from .travel import TravelClient
from .weather import get_weather_for_locations

app = typer.Typer(
    name="daily-briefing",
    help="📅 CLI-based daily briefing with Google Calendar, lunar calendar, weather and travel time",
)


def parse_date(value: str | None) -> date | None:
    """Parse date string in various formats."""
    if value is None:
        return None

    # Try common date formats
    formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%m-%d",
        "%m/%d",
    ]

    for fmt in formats:
        try:
            parsed = datetime.strptime(value, fmt)
            # If year not provided, use current year
            if parsed.year == 1900:
                parsed = parsed.replace(year=date.today().year)
            return parsed.date()
        except ValueError:
            continue

    raise typer.BadParameter(
        f"Invalid date format: {value}. Use YYYY-MM-DD, YYYY/MM/DD, MM-DD, or MM/DD"
    )


@app.command()
def show(
    target_date: Annotated[
        str | None,
        typer.Option(
            "--date", "-d",
            help="Target date (YYYY-MM-DD, MM-DD, or today/tomorrow)",
        ),
    ] = None,
    no_weather: Annotated[
        bool,
        typer.Option("--no-weather", help="Skip weather information"),
    ] = False,
    no_travel: Annotated[
        bool,
        typer.Option("--no-travel", help="Skip travel time calculation"),
    ] = False,
    json_output: Annotated[
        bool,
        typer.Option("--json", "-j", help="Output as JSON"),
    ] = False,
) -> None:
    """Show daily briefing."""
    # Parse date
    if target_date == "today":
        parsed_date = date.today()
    elif target_date == "tomorrow":
        parsed_date = date.today()
        from datetime import timedelta
        parsed_date = parsed_date + timedelta(days=1)
    else:
        parsed_date = parse_date(target_date) or date.today()

    # Run async main
    asyncio.run(_show_briefing(parsed_date, no_weather, no_travel, json_output))


async def _show_briefing(
    target_date: date,
    no_weather: bool,
    no_travel: bool,
    json_output: bool,
) -> None:
    """Async implementation of show command."""
    # Initialize clients
    calendar_client = CalendarClient()
    travel_client = TravelClient()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
    ) as progress:
        # Get lunar info
        task = progress.add_task("获取农历信息...", total=None)
        lunar_info = get_lunar_info(target_date)

        # Get calendar events
        progress.update(task, description="获取日历事件...")
        try:
            events = calendar_client.get_events(target_date)
        except FileNotFoundError as e:
            formatter.print_error(str(e))
            formatter.print_warning(
                "请从 Google Cloud Console 下载 OAuth 凭证文件到 credentials/ 目录"
            )
            raise typer.Exit(1)
        except Exception as e:
            formatter.print_error(f"获取日历失败: {e}")
            raise typer.Exit(1)

        # Get weather for unique locations
        weather_data = {}
        if not no_weather:
            progress.update(task, description="获取天气信息...")
            locations = set()
            for event in events:
                if event.location:
                    # Simple location extraction - use first part before comma
                    loc = event.location.split(",")[0].strip()
                    locations.add(loc)

            # Add default location if no event locations
            if not locations and settings.default_location:
                locations.add(settings.default_location)

            if locations:
                weather_data = await get_weather_for_locations(list(locations))

        # Calculate travel times between consecutive events
        travel_times = []
        if not no_travel and len(events) >= 2:
            progress.update(task, description="计算通勤时间...")
            for i in range(len(events) - 1):
                event1 = events[i]
                event2 = events[i + 1]

                # Skip if either event is all-day
                if event1.is_all_day or event2.is_all_day:
                    continue

                # Skip if events are too far apart (> 6 hours)
                time_gap = (event2.start_time - event1.end_time).total_seconds() / 3600
                if time_gap > 6 or time_gap < 0:
                    continue

                travel_time = await travel_client.get_travel_time(
                    event1.location or "",
                    event2.location or "",
                )
                if travel_time:
                    travel_times.append((event1, event2, travel_time))

    # Output results
    if json_output:
        _print_json(target_date, lunar_info, weather_data, events, travel_times)
    else:
        formatter.print_briefing(target_date, lunar_info, weather_data, events, travel_times)


def _print_json(
    target_date: date,
    lunar_info,
    weather_data,
    events,
    travel_times,
) -> None:
    """Output briefing as JSON."""
    import json

    data = {
        "date": target_date.isoformat(),
        "lunar": {
            "year": lunar_info.lunar_year,
            "month": lunar_info.lunar_month,
            "day": lunar_info.lunar_day,
            "month_name": lunar_info.lunar_month_name,
            "day_name": lunar_info.lunar_day_name,
            "solar_term": lunar_info.solar_term,
            "festival": lunar_info.festival,
        },
        "weather": {
            loc: {
                "temp_min": w.temp_min,
                "temp_max": w.temp_max,
                "condition": w.condition,
            }
            for loc, w in weather_data.items()
            if w
        },
        "events": [
            {
                "id": e.id,
                "summary": e.summary,
                "start": e.start_time.isoformat(),
                "end": e.end_time.isoformat(),
                "location": e.location,
                "is_all_day": e.is_all_day,
            }
            for e in events
        ],
        "travel_times": [
            {
                "origin": t.origin,
                "destination": t.destination,
                "duration_minutes": t.duration_minutes,
                "distance_km": t.distance_km,
            }
            for _, _, t in travel_times
            if t
        ],
    }

    print(json.dumps(data, ensure_ascii=False, indent=2))


@app.command()
def auth() -> None:
    """Authenticate with Google Calendar."""
    formatter.console.print("🔑 开始 Google Calendar 认证...\n")

    try:
        client = CalendarClient()
        # This will trigger the OAuth flow
        _ = client.service
        formatter.console.print("✅ 认证成功！", style="green")
    except FileNotFoundError as e:
        formatter.print_error(str(e))
        formatter.console.print(
            "\n📋 设置步骤:\n"
            "1. 访问 Google Cloud Console (https://console.cloud.google.com/)\n"
            "2. 创建新项目或选择现有项目\n"
            "3. 启用 Google Calendar API\n"
            "4. 创建 OAuth 2.0 客户端 ID (桌面应用)\n"
            "5. 下载凭证 JSON 文件\n"
            "6. 将文件保存到: credentials/credentials.json\n"
        )
        raise typer.Exit(1)
    except Exception as e:
        formatter.print_error(f"认证失败: {e}")
        raise typer.Exit(1)


@app.command()
def demo(
    target_date: Annotated[
        str | None,
        typer.Option(
            "--date", "-d",
            help="Target date (YYYY-MM-DD, MM-DD, or today/tomorrow)",
        ),
    ] = None,
) -> None:
    """Show demo briefing with sample data (no Google Calendar required)."""
    # Parse date
    if target_date == "today":
        parsed_date = date.today()
    elif target_date == "tomorrow":
        parsed_date = date.today()
        from datetime import timedelta
        parsed_date = parsed_date + timedelta(days=1)
    else:
        parsed_date = parse_date(target_date) or date.today()

    asyncio.run(_show_demo(parsed_date))


async def _show_demo(target_date: date) -> None:
    """Show demo briefing with sample data."""

    from .calendar import CalendarEvent
    from .weather import get_mock_weather

    # Get lunar info
    lunar_info = get_lunar_info(target_date)

    # Create sample events
    now = datetime.now()
    events = [
        CalendarEvent(
            id="1",
            summary="团队晨会",
            start_time=now.replace(hour=9, minute=0, second=0, microsecond=0),
            end_time=now.replace(hour=9, minute=30, second=0, microsecond=0),
            location="腾讯会议",
            is_all_day=False,
        ),
        CalendarEvent(
            id="2",
            summary="产品评审",
            start_time=now.replace(hour=11, minute=0, second=0, microsecond=0),
            end_time=now.replace(hour=12, minute=0, second=0, microsecond=0),
            location="会议室A",
            is_all_day=False,
        ),
        CalendarEvent(
            id="3",
            summary="客户拜访",
            start_time=now.replace(hour=14, minute=0, second=0, microsecond=0),
            end_time=now.replace(hour=15, minute=30, second=0, microsecond=0),
            location="国贸大厦",
            is_all_day=False,
        ),
        CalendarEvent(
            id="4",
            summary="1:1 沟通",
            start_time=now.replace(hour=16, minute=30, second=0, microsecond=0),
            end_time=now.replace(hour=17, minute=0, second=0, microsecond=0),
            location="咖啡厅",
            is_all_day=False,
        ),
    ]

    # Get mock weather
    weather_data = {"北京": get_mock_weather("北京")}

    # Calculate sample travel times
    travel_times = []
    travel_client = TravelClient()

    for i in range(len(events) - 1):
        event1 = events[i]
        event2 = events[i + 1]

        # Skip online meetings
        if travel_client._is_online_location(event1.location or "") or \
           travel_client._is_online_location(event2.location or ""):
            continue

        # Create mock travel time
        from .travel import TravelTime
        travel_times.append((
            event1,
            event2,
            TravelTime(
                origin=event1.location or "",
                destination=event2.location or "",
                duration_minutes=25,
                distance_km=3.5,
            ),
        ))

    # Output results
    formatter.print_briefing(target_date, lunar_info, weather_data, events, travel_times)


@app.command()
def version() -> None:
    """Show version information."""
    from . import __version__
    formatter.console.print(f"daily-briefing version {__version__}")


if __name__ == "__main__":
    app()
