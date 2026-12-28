from datetime import date
from typing import Optional

from pydantic import BaseModel


class Reference(BaseModel):
    id: int
    name: str


class TitleFacets(BaseModel):
    platforms: list[Reference]
    genres: list[Reference]
    developers: list[Reference]
    publishers: list[Reference]
    release_years: list[int]
    game_types: list[Reference]


class FilterReference(Reference):
    igdb_id: Optional[int] = None


class GameSummary(Reference):
    first_release_date: Optional[date]
    rating: Optional[float]
    rating_count: Optional[int]
    cover_url: Optional[str]
    game_type: Optional[str] = None


class UpcomingGame(GameSummary):
    upcoming_release_date: Optional[date]
    upcoming_date_format: Optional[str]
    upcoming_date_label: Optional[str]


class UpcomingPlatformDate(BaseModel):
    platform_id: Optional[int]
    date: date
    label: Optional[str]
    format: Optional[str]


class LiveUpcomingGame(UpcomingGame):
    platform_ids: list[int]
    releases: list[UpcomingPlatformDate]


class UpcomingSample(BaseModel):
    items: list[LiveUpcomingGame]
    platforms: list[Reference]


class CalendarRelease(GameSummary):
    release_date: date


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


class GameLink(BaseModel):
    label: str
    url: str


class Trailer(BaseModel):
    title: str
    video_id: str


class SuggestedGame(Reference):
    cover_url: Optional[str]


class AgeRating(BaseModel):
    organization: str
    rating: str


class SupportedLanguage(BaseModel):
    language: str
    support_types: list[str]


class GameExtras(BaseModel):
    game_modes: list[Reference]
    expansions: list[Reference]
    similar_games: list[SuggestedGame]
    age_ratings: list[AgeRating]
    supported_languages: list[SupportedLanguage]
    trailers: list[Trailer]
    links: list[GameLink]


class GameDetail(GameSummary):
    igdb_id: Optional[int] = None
    summary: Optional[str]
    platforms: list[FilterReference]
    genres: list[FilterReference]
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
