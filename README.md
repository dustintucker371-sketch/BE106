# BE106 — Products API

Uses an application factory (`create_app`) and blueprint routing under `products_api/`.

## Environment Variables

Copy `.env.example` to `.env` in the project root before running the app locally (`.env` is gitignored so local config and secrets stay out of version control):

- `DATABASE_URL`: Database connection string used by `DevelopmentConfig` (defaulting to `sqlite:///dev.db` when unset) and `ProductionConfig`. Example: `sqlite:///dev.db`
- `JWT_SECRET_KEY`: Secret signing key read by `BaseConfig` for token handling. Example: `change-me-to-a-long-random-secret`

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

## Running with Docker Compose

### Prerequisites
- Docker and Docker Compose (`docker compose`) installed.

### 1. Configure Environment Variables
Copy `.env.example` to `.env` and fill in `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `DATABASE_URL`, and `JWT_SECRET_KEY`:
```bash
cp .env.example .env
```

### 2. Build and Start the Stack
```bash
docker compose build
docker compose up -d
```

### 3. Run Database Migrations
Find the running web container (`docker ps`, typically `be106-web-1`) and run migrations:
```bash
docker exec -it be106-web-1 flask --app products_api:create_app db upgrade
```

### 4. Verify the API (`http://localhost:8000`)
- **Register:** `POST /api/register` with `{"email":"user@example.com","password":"Password123!","display_name":"Test User"}`
- **Login:** `POST /api/login` with `{"email":"user@example.com","password":"Password123!"}`
- **Create Product:** `POST /api/products` (`Authorization: Bearer <TOKEN>`) with `{"name":"Sample Product","description":"Stored in Postgres","price_cents":1999,"sku":"SKU-001","status":"active","stock_quantity":10}`
- **List Products:** `GET /api/products` (`Authorization: Bearer <TOKEN>`)

### 5. Stop and Restart (Data Persistence)
```bash
docker compose down
docker compose up -d
```
All created users and products persist across container restarts because PostgreSQL data is stored in the named `postgres_data` Docker volume.
