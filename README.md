# BE106 — Products API

Uses an application factory (`create_app`) and blueprint routing under `products_api/`.

## Environment Variables

Copy `.env.example` to `.env` in the project root before running the app locally (`.env` is gitignored so local config and secrets stay out of version control):

- `DATABASE_URL`: Database connection string used by `DevelopmentConfig` (defaulting to `sqlite:///dev.db` when unset) and `ProductionConfig`. Example: `sqlite:///dev.db`
- `JWT_SECRET`: Secret signing key read by `BaseConfig` for token handling. Example: `change-me-to-a-long-random-secret`

## Setup

1. Clone the repository and move into the project root:
   ```bash
   git clone <repo-url>
   cd BE106
   ```

2. Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Create your local environment file from `.env.example`:
   ```bash
   cp .env.example .env
   ```

5. Run the Flask development server:
   ```bash
   flask --app products_api:create_app run
   ```
