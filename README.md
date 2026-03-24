# Daily Briefing 📅

CLI-based daily briefing app with Google Calendar, Chinese lunar calendar, weather, and travel time estimates.

## Features

- 📅 **Google Calendar Integration** - View today's agenda
- 🌙 **Chinese Lunar Calendar** - Display 农历 dates and 节气 (solar terms)
- 🚗 **Travel Time Estimates** - Calculate commute time between event locations
- 🌤️ **Weather Integration** - Show weather for event locations (using QWeather API)
- 🎨 **Beautiful CLI Output** - Rich terminal formatting with colors and tables

## Installation

```bash
# Using uv (recommended)
cd daily-briefing
uv sync

# Or using pip
pip install -e .
```

## Setup

### 1. Google Calendar Credentials

1. Visit [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable **Google Calendar API** (APIs & Services → Library → Google Calendar API → Enable)
4. Go to **APIs & Services → Credentials**
5. Click **Create Credentials → OAuth client ID**
6. Select **Desktop application**
7. Download the JSON file
8. Save it as `credentials/credentials.json`

### 2. Weather API (Optional)

For weather data, get a free API key from [QWeather (和风天气)](https://dev.qweather.com/):

```bash
# Set environment variable
export DAILY_BRIEFING_QWEATHER_API_KEY="your-api-key"
```

Without an API key, mock weather data will be displayed.

### 3. Authenticate

```bash
daily-briefing auth
```

This will open a browser for Google OAuth authentication.

## Usage

```bash
# Show today's briefing
daily-briefing

# Show specific date
daily-briefing --date 2024-03-23
daily-briefing --date 03-23
daily-briefing --date tomorrow

# Skip weather
daily-briefing --no-weather

# Skip travel time
daily-briefing --no-travel

# JSON output
daily-briefing --json

# Show version
daily-briefing version
```

## Sample Output

```
📅 每日简报 - 2024年3月23日 (周六)
农历二月十四 · 春分后第3天

╭─────────────── 🌤️ 今日天气 ───────────────╮
│ ⛅ 北京: 12°C - 18°C, 多云, 东南3级       │
╰───────────────────────────────────────────╯

╭─────────────── 📋 今日日程 ───────────────╮
│ 共 4 个事件                               │
│                                           │
│  时间      事件              地点          │
│  ─────────────────────────────────────── │
│  09:00    团队晨会          腾讯会议      │
│  11:00    产品评审          会议室A       │
│  14:00    客户拜访          国贸大厦      │
│  16:30    1:1 沟通          咖啡厅        │
╰───────────────────────────────────────────╯

╭─────────────── 🚗 通勤提醒 ───────────────╮
│ 🚗 会议室A → 国贸大厦: 约25分钟 (3.5公里)  │
│    建议 13:30 出发                        │
╰───────────────────────────────────────────╯

╭─────────────── ⚡ 农历提示 ───────────────╮
│ ✅ 今日宜: 祭祀、出行、签约               │
│ ❌ 今日忌: 动土、安葬                     │
╰───────────────────────────────────────────╯
```

## Configuration

Environment variables (can be set in `.env` file):

| Variable | Description | Default |
|----------|-------------|---------|
| `DAILY_BRIEFING_QWEATHER_API_KEY` | QWeather API key | None |
| `DAILY_BRIEFING_DEFAULT_LOCATION` | Default location for weather | 北京 |
| `DAILY_BRIEFING_GOOGLE_CREDENTIALS_PATH` | Path to credentials.json | credentials/credentials.json |

## Development

```bash
# Install dev dependencies
uv sync --extra dev

# Run tests
uv run pytest

# Format code
uv run ruff format .

# Lint
uv run ruff check .
```

## License

MIT
