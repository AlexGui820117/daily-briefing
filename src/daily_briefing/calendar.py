"""Google Calendar API integration."""

from datetime import date, datetime
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from pydantic import BaseModel

from .config import settings

# If modifying these scopes, delete the file token.json.
SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]


class CalendarEvent(BaseModel):
    """Represents a calendar event."""

    id: str
    summary: str
    start_time: datetime
    end_time: datetime
    location: str | None = None
    description: str | None = None
    is_all_day: bool = False


class CalendarClient:
    """Google Calendar API client."""

    def __init__(self, credentials_path: Path | None = None, token_path: Path | None = None):
        self.credentials_path = credentials_path or settings.google_credentials_path
        self.token_path = token_path or settings.google_token_path
        self._service = None

    def _get_credentials(self) -> Credentials:
        """Get valid user credentials from OAuth flow."""
        creds = None

        # Load existing token if available
        if self.token_path.exists():
            creds = Credentials.from_authorized_user_file(str(self.token_path), SCOPES)

        # If there are no (valid) credentials available, let the user log in.
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not self.credentials_path.exists():
                    raise FileNotFoundError(
                        f"Credentials file not found at {self.credentials_path}. "
                        "Please download it from Google Cloud Console."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.credentials_path), SCOPES
                )
                creds = flow.run_local_server(port=0)

            # Save the credentials for the next run
            self.token_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.token_path, "w") as token:
                token.write(creds.to_json())

        return creds

    @property
    def service(self):
        """Get the Calendar API service instance."""
        if self._service is None:
            creds = self._get_credentials()
            self._service = build("calendar", "v3", credentials=creds)
        return self._service

    def get_events(self, target_date: date | None = None) -> list[CalendarEvent]:
        """
        Get all events for a specific date.

        Args:
            target_date: The date to fetch events for. Defaults to today.

        Returns:
            List of CalendarEvent objects.
        """
        if target_date is None:
            target_date = date.today()

        # Define time range for the day
        time_min = datetime.combine(target_date, datetime.min.time())
        time_max = datetime.combine(target_date, datetime.max.time())

        try:
            events_result = (
                self.service.events()
                .list(
                    calendarId="primary",
                    timeMin=time_min.isoformat() + "+08:00",  # Assuming China timezone
                    timeMax=time_max.isoformat() + "+08:00",
                    singleEvents=True,
                    orderBy="startTime",
                )
                .execute()
            )

            events = events_result.get("items", [])
            return [self._parse_event(event) for event in events]

        except HttpError as e:
            raise RuntimeError(f"Failed to fetch calendar events: {e}") from e

    def _parse_event(self, event: dict) -> CalendarEvent:
        """Parse a Google Calendar event dict into CalendarEvent."""
        start = event["start"]
        end = event["end"]

        # Handle all-day events
        if "date" in start:
            start_time = datetime.fromisoformat(start["date"])
            end_time = datetime.fromisoformat(end["date"])
            is_all_day = True
        else:
            start_time = datetime.fromisoformat(start["dateTime"].replace("Z", "+00:00"))
            end_time = datetime.fromisoformat(end["dateTime"].replace("Z", "+00:00"))
            is_all_day = False

        return CalendarEvent(
            id=event["id"],
            summary=event.get("summary", "(无标题)"),
            start_time=start_time,
            end_time=end_time,
            location=event.get("location"),
            description=event.get("description"),
            is_all_day=is_all_day,
        )

    def get_busy_times(self, target_date: date | None = None) -> list[tuple[datetime, datetime]]:
        """
        Get busy time slots for a specific date.

        Args:
            target_date: The date to check. Defaults to today.

        Returns:
            List of (start, end) datetime tuples.
        """
        events = self.get_events(target_date)
        return [(e.start_time, e.end_time) for e in events if not e.is_all_day]
