# GameAtlas — Project Requirements

## 1. Project overview

GameAtlas is a full-stack video game database and discovery website that allows users to explore, search, filter and discover video games across multiple gaming platforms.

The long-term goal is to develop a comprehensive gaming platform that includes game discovery, retailer price comparison, historical price tracking, personal game collections and data analytics.

However, the initial development should focus on building a simple, functional and maintainable minimum viable product (MVP).

## 2. Project objectives

- Develop a modern and responsive website.
- Collect real video game information through an external API.
- Design a structured and scalable database.
- Implement efficient search, filtering and sorting.
- Establish a maintainable architecture that supports future expansion.
- Demonstrate full-stack development, data engineering and database management skills.

## 3. Technology stack

| Component | Technology |
|---|---|
| Frontend | React + JavaScript |
| Frontend build tool | Vite |
| Styling | Tailwind CSS |
| Backend | Python + FastAPI |
| Database | PostgreSQL |
| External data source | IGDB API |
| Database ORM | SQLAlchemy |
| Database migrations | Alembic |
| Version control | Git and GitHub |
| Future visualisation | Recharts |

Initially, the application should run locally. Cloud hosting will be introduced in a later phase.

## 4. Functional requirements

### FR01 — Homepage

The homepage should display:

- Popular games.
- Recently released games.
- Upcoming games.
- Navigation bar.
- Search bar.
- Game cards with cover images, titles and release dates.

### FR02 — Game catalogue

Users should be able to:

- Browse available games.
- Search by game title.
- Filter by gaming platform.
- Filter by genre.
- Filter by release year.
- Sort by title, rating or release date.
- Navigate through paginated results.

### FR03 — Game details page

Each game should have a dedicated page displaying:

- Game title.
- Cover image.
- Description.
- Release date.
- Supported platforms.
- Genres.
- Developer.
- Publisher.
- Rating, if available.
- Screenshots, if available.

Missing information should be handled gracefully without breaking the page.

### FR04 — Upcoming releases

Users should be able to:

- Browse upcoming games.
- View announced release dates.
- Filter upcoming games by platform.
- Sort games chronologically.
- Identify games without confirmed release dates.

### FR05 — Data collection

The system should:

- Retrieve game information from the IGDB API.
- Clean and standardise incoming data.
- Store processed game information in PostgreSQL.
- Prevent duplicate game records.
- Support updating existing game information.
- Handle API failures and rate limits.
- Record when game information was last updated.

Start with approximately 200 games to validate the system before expanding the database.

## 5. Non-functional requirements

### Performance

- Use pagination instead of loading the entire database.
- Use appropriate database indexes.
- Avoid unnecessary external API requests.
- Optimise image loading.

### Security

- Store API credentials and database credentials in environment variables.
- Never expose API secrets in frontend code.
- Never commit the `.env` file to GitHub.
- Validate backend request parameters.
- Use appropriate CORS configuration.

### Usability

- Support desktop, tablet and mobile devices.
- Maintain consistent navigation and styling.
- Provide loading, empty and error states.
- Use accessible text, buttons and navigation elements.

### Maintainability

- Separate frontend, backend and data collection responsibilities.
- Create reusable frontend components.
- Follow consistent naming conventions.
- Document important functions and architectural decisions.
- Avoid unnecessary dependencies and overengineering.

### Scalability

The architecture should support future additions, including multiple retailers, historical pricing, user accounts and recommendation systems, without requiring a complete redesign.

## 6. Database requirements

Use a relational database with an initial schema containing the following tables:

| Table | Purpose |
|---|---|
| games | Main game information |
| platforms | Gaming platforms |
| genres | Game genres |
| companies | Developers and publishers |
| game_platforms | Game-to-platform relationships |
| game_genres | Game-to-genre relationships |
| game_companies | Game-to-company relationships and roles |
| release_dates | Platform-specific release dates |
| screenshots | Game screenshot references |

Requirements:

- Use primary and foreign keys.
- Preserve unique IGDB identifiers.
- Support many-to-many relationships.
- Prevent duplicate records.
- Store creation and update timestamps.
- Allow unknown or unconfirmed release dates.
- Use database migrations to manage schema changes.

Do not create retailer, pricing or user account tables until the relevant development phase.

## 7. Initial backend API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Check backend status |
| GET | /api/games | Retrieve games with pagination and filters |
| GET | /api/games/upcoming | Retrieve upcoming games |
| GET | /api/games/popular | Retrieve popular games |
| GET | /api/games/recent | Retrieve recently released games |
| GET | /api/games/{id} | Retrieve individual game details |
| GET | /api/platforms | Retrieve available platforms |
| GET | /api/genres | Retrieve available genres |

The game catalogue endpoint should support query parameters for search, filtering, sorting and pagination.

## 8. Project structure

```text
gameatlas/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── assets/
│   │   └── App.jsx
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── routers/
│   │   └── services/
│   ├── tests/
│   └── requirements.txt
├── database/
│   └── migrations/
├── scripts/
├── docs/
│   ├── ROADMAP.md
│   └── REQUIREMENTS.md
├── .env.example
├── .gitignore
└── README.md
```

This structure is a starting point and may be adjusted when necessary.
