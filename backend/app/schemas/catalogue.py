from datetime import date
from typing import Optional

from pydantic import BaseModel


class Reference(BaseModel):
    id: int
    name: str


class GameSummary(Reference):
    first_release_date: Optional[date]
    rating: Optional[float]
    rating_count: Optional[int]
    cover_url: Optional[str]


class UpcomingGame(GameSummary):
    upcoming_release_date: Optional[date]
    upcoming_date_format: Optional[str]
    upcoming_date_label: Optional[str]


class CompanyCredit(Reference):
    developer: bool
    publisher: bool
    porting: bool
    supporting: bool


class PlatformRelease(BaseModel):
    id: int
    platform: Optional[Reference]
    release_date: Optional[date]
    date_format: Optional[str]
    label: Optional[str]


class GameDetail(GameSummary):
    summary: Optional[str]
    platforms: list[Reference]
    genres: list[Reference]
    companies: list[CompanyCredit]
    release_dates: list[PlatformRelease]
    screenshots: list[str]


class Page(BaseModel):
    page: int
    page_size: int
    total: int


class GamePage(Page):
    items: list[GameSummary]


class UpcomingPage(Page):
    items: list[UpcomingGame]
