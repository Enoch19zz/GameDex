from datetime import date, datetime
from typing import Optional

from sqlalchemy import BigInteger, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Timestamped:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IGDBRecord(Timestamped):
    id: Mapped[int] = mapped_column(primary_key=True)
    igdb_id: Mapped[int] = mapped_column(BigInteger, unique=True)


class NamedRecord(IGDBRecord):
    name: Mapped[str] = mapped_column(Text)


class Game(NamedRecord, Base):
    __tablename__ = "games"

    game_type: Mapped[Optional[str]] = mapped_column(Text)
    summary: Mapped[Optional[str]] = mapped_column(Text)
    cover_image_id: Mapped[Optional[str]]
    first_release_date: Mapped[Optional[date]] = mapped_column(index=True)
    rating: Mapped[Optional[float]]
    rating_count: Mapped[Optional[int]]
    igdb_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class Platform(NamedRecord, Base):
    __tablename__ = "platforms"


class Genre(NamedRecord, Base):
    __tablename__ = "genres"


class Company(NamedRecord, Base):
    __tablename__ = "companies"


class GameLink(Timestamped):
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id", ondelete="CASCADE"), primary_key=True)


class GamePlatform(GameLink, Base):
    __tablename__ = "game_platforms"

    platform_id: Mapped[int] = mapped_column(ForeignKey("platforms.id"), primary_key=True, index=True)


class GameGenre(GameLink, Base):
    __tablename__ = "game_genres"

    genre_id: Mapped[int] = mapped_column(ForeignKey("genres.id"), primary_key=True, index=True)


class GameCompany(GameLink, Base):
    __tablename__ = "game_companies"

    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), primary_key=True)
    developer: Mapped[bool]
    publisher: Mapped[bool]
    porting: Mapped[bool]
    supporting: Mapped[bool]


class ReleaseDate(IGDBRecord, Base):
    __tablename__ = "release_dates"

    game_id: Mapped[int] = mapped_column(ForeignKey("games.id", ondelete="CASCADE"), index=True)
    platform_id: Mapped[Optional[int]] = mapped_column(ForeignKey("platforms.id"))
    release_date: Mapped[Optional[date]]
    date_format: Mapped[Optional[str]]
    label: Mapped[Optional[str]]


class Screenshot(IGDBRecord, Base):
    __tablename__ = "screenshots"

    game_id: Mapped[int] = mapped_column(ForeignKey("games.id", ondelete="CASCADE"), index=True)
    image_id: Mapped[str]
