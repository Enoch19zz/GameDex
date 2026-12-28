# GameAtlas — Development Roadmap

### Phase 1 — Project foundation

- [x] Initialise the project structure.
- [x] Configure React and Vite.
- [x] Configure Tailwind CSS.
- [x] Initialise the FastAPI backend.
- [x] Create a backend health-check endpoint.
- [x] Connect the frontend to the backend.
- [x] Configure environment variables.
- [x] Create `.gitignore`.
- [x] Document local setup instructions.

**Completion criteria:** The frontend and backend run locally and communicate successfully.

### Phase 2 — Database and data collection

- [x] Configure PostgreSQL.
- [x] Design the database schema.
- [x] Implement SQLAlchemy models.
- [x] Configure Alembic migrations.
- [x] Configure IGDB authentication.
- [x] Develop an IGDB data collection service.
- [x] Clean and transform game data.
- [x] Import approximately 200 games.
- [x] Prevent duplicate records.
- [x] Test data collection and database operations.

**Completion criteria:** Real game information is successfully collected, processed and stored in PostgreSQL.

Live Twitch authentication and the initial IGDB import succeeded. PostgreSQL contains 200 games with 200 distinct IGDB IDs.

### Phase 3 — Backend API development

- [x] Implement game catalogue endpoints.
- [x] Implement individual game endpoints.
- [x] Implement search functionality.
- [x] Implement platform and genre filtering.
- [x] Implement sorting and pagination.
- [x] Implement popular, recent and upcoming game endpoints.
- [x] Implement error handling.
- [x] Write backend tests.

**Completion criteria:** The backend provides reliable access to game information stored in PostgreSQL.

### Phase 4 — Frontend development

- [x] Build the navigation bar.
- [x] Build reusable game card components.
- [x] Develop the homepage.
- [x] Develop the game catalogue.
- [x] Develop the game details page.
- [x] Develop the upcoming releases page.
- [x] Connect frontend pages to backend endpoints.
- [x] Implement search, filters and sorting.
- [x] Search IGDB from the catalogue and open details for games outside the local sample.
- [x] Implement loading and error states.
- [x] Ensure responsive design.

**Completion criteria:** Users can browse, search, filter and view real game information through the website.

### Phase 5 — Testing and deployment

- [x] Conduct frontend and backend testing.
- [ ] Optimise database queries.
- [x] Review application security.
- [ ] Improve performance.
- [x] Update project documentation.
- [ ] Deploy the frontend.
- [ ] Deploy the backend.
- [ ] Deploy the PostgreSQL database.
- [ ] Configure production environment variables.

**Completion criteria:** The MVP is publicly accessible and functional.

The production build can serve the frontend and API from one local origin. Public hosting and its environment variables are pending.

### Phase 6 — Price comparison

Future development only.

- [ ] Integrate Steam Store pricing.
- [ ] Display Australian prices in AUD.
- [ ] Track historical prices where permitted.
- [ ] Display discounts.
- [ ] Investigate Amazon Creators API.
- [ ] Investigate authorised JB Hi-Fi and EB Games data sources.
- [ ] Match retailer products to games, platforms and editions.
- [ ] Implement price comparison.
- [ ] Implement price alerts.

Retailer integrations must comply with applicable API licences and terms of service.

### Phase 7 — User features

Future development only.

- [ ] User registration and authentication.
- [ ] Personal game collections.
- [ ] Game wishlists.
- [ ] Owned and completed game tracking.
- [ ] Favourite games.
- [ ] Personalised notifications.

### Phase 8 — Data analytics and machine learning

Future development only.

- [ ] Gaming industry analytics dashboard.
- [ ] Genre popularity analysis.
- [ ] Game release trend analysis.
- [ ] Platform distribution analysis.
- [ ] Historical price analysis.
- [ ] Personalised game recommendation system.
- [ ] Similar game recommendations.
