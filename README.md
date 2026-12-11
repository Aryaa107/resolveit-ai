# ResolveIT AI
### AI-Powered IT Service Desk and Incident Management System

## Overview

ResolveIT AI is a web-based IT Service Desk and Incident Management System developed to simplify IT support operations. It provides a centralized platform where employees can raise support tickets, support staff can manage and assign incidents, and administrators can monitor service desk activity.

The application combines ticket management, role-based access, dashboard analytics, and a rule-based AI assistant to support incident classification and troubleshooting.

This repository contains the **college submission edition** of ResolveIT AI, with a focused implementation and 16 exposed API operations.

## Key Features

### 1. Authentication and User Management
- User registration and login.
- JWT-based authentication.
- Role-based access for Admin, Support Agent, and Employee.
- View and update user profile.
- Password change functionality.
- Protected application routes.

### 2. Ticket Management
- Create and submit IT support tickets.
- View ticket lists and individual ticket details.
- Update ticket information and status.
- View ticket activity.
- Retrieve available support agents.
- Assign tickets to support agents.
- Unique ticket identification.

### 3. AI Assistant
- Automatic incident category classification.
- Priority recommendation based on incident keywords.
- Predefined troubleshooting suggestions.
- Rule-based keyword matching.
- Works without requiring an external AI API key.

**Implementation note:** The current college edition uses rule-based classification and keyword matching. It does not use a trained large language model (LLM) or generative AI API.

### 4. Dashboard and Analytics
- Dashboard overview.
- Ticket-related summary metrics.
- Analytics summary endpoint.
- Role-aware dashboard navigation.

### 5. User Interface
- Responsive React interface.
- Role-based navigation.
- Light and dark themes.
- English, Hindi, and Marathi language support.
- Saved language preference.
- Activity notifications indicator.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React 19 |
| Build Tool | Vite 8 |
| Routing | React Router 7 |
| HTTP Client | Axios |
| Styling and Icons | Project CSS, Lucide React |
| Backend | Python, FastAPI |
| ORM | SQLAlchemy |
| Database | SQLite (local development), PostgreSQL (deployment) |
| Database Migrations | Alembic |
| Authentication | JWT |
| Internationalization | i18next, react-i18next |
| Linting | Oxlint |

## Project Structure

```text
ResolveIT-AI/
│
├── backend/
│   ├── app/
│   │   ├── routes/
│   │   │   ├── auth.py
│   │   │   ├── tickets.py
│   │   │   ├── assignments.py
│   │   │   ├── ai.py
│   │   │   └── analytics.py
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── database.py
│   │   ├── config.py
│   │   └── main.py
│   ├── alembic/
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── services/
│   │   ├── i18n/
│   │   │   └── locales/
│   │   └── theme/
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
├── AI_USAGE_LOG.md
├── API_SPECIFICATION.md
├── APPLICATION_REPAIR_REPORT.md
├── DATABASE DESIGN.md
├── Database_erd.png
├── DEPLOYMENT.md
├── SRS.md
├── TESTING_REPORT.md
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- Python installed.
- Node.js and npm installed.
- Git.
- A code editor such as Visual Studio Code.

### 1. Clone the Repository

```bash
git clone https://github.com/Aryaa107/resolveit-ai.git
cd resolveit-ai
```

### 2. Backend Setup

Open a terminal in the project directory:

```bash
cd backend
```

Create and activate a virtual environment.

**Windows PowerShell:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python -m venv .venv
source .venv/bin/activate
```

Install the backend dependencies:

```bash
pip install -r requirements.txt
```

Create a local environment file by copying the example:

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**

```bash
cp .env.example .env
```

Update the required configuration in `.env`, including a secure `JWT_SECRET_KEY`.

Apply database migrations:

```bash
alembic upgrade head
```

Start the backend server:

```bash
uvicorn app.main:app --reload --port 8001
```

The backend will be available at:

`http://127.0.0.1:8001`

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Create `frontend/.env.local` with the local backend API URL:

```env
VITE_API_BASE_URL=http://127.0.0.1:8001/api
```

Start the frontend development server:

```bash
npm run dev
```

The frontend will be available at:

`http://localhost:5173`

### 4. Application Links

| Component | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://127.0.0.1:8001 |
| Swagger API Documentation | http://127.0.0.1:8001/docs |
| ReDoc API Documentation | http://127.0.0.1:8001/redoc |
| Health Check | http://127.0.0.1:8001/health |

## API Documentation

The backend exposes **16 API operations**, including the health check endpoint.

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Register a user |
| POST | `/api/auth/login` | Authenticate a user |
| GET | `/api/auth/me` | Retrieve current user profile |
| PATCH | `/api/auth/me` | Update current user profile |
| POST | `/api/auth/change-password` | Change account password |

### Ticket Management

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/tickets` | Create a ticket |
| GET | `/api/tickets` | Retrieve tickets |
| GET | `/api/tickets/agents` | Retrieve available agents |
| GET | `/api/tickets/activity` | Retrieve ticket activity |
| GET | `/api/tickets/{ticket_id}` | Retrieve ticket details |
| PATCH | `/api/tickets/{ticket_id}` | Update a ticket |
| POST | `/api/tickets/{ticket_id}/assign` | Assign a ticket |

### AI Assistant

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/ai/classify` | Classify an incident |
| POST | `/api/ai/suggest-solution` | Generate rule-based troubleshooting suggestions |

### Analytics

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/analytics/summary` | Retrieve analytics summary |

### System

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check backend health |

Interactive API documentation is available through Swagger UI at `/docs` when the backend is running.

## Database

ResolveIT AI uses SQLAlchemy for database operations.

- **SQLite:** Used for local development.
- **PostgreSQL:** Supported for deployment.
- **Alembic:** Used to manage database schema migrations.

The default local database configuration is:

```env
DATABASE_URL=sqlite:///./resolveit_ai.db
```

For PostgreSQL deployment, configure `DATABASE_URL` with the appropriate database connection string.

## Environment Configuration

Backend configuration is managed through environment variables.

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Database connection string |
| `JWT_SECRET_KEY` | JWT signing secret |
| `JWT_ALGORITHM` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token expiration |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token expiration |
| `CORS_ORIGINS` | Allowed frontend origins |
| `APP_ENV` | Application environment |
| `APP_NAME` | Application name |

Refer to `backend/.env.example` for the available configuration options.

**Security:** Do not commit `.env` files, database credentials, JWT secrets, or other sensitive configuration values to GitHub.

## Deployment

The application is deployed using:

- **Frontend:** Vercel
- **Backend:** Render
- **Production Database:** PostgreSQL

Deployment configuration and instructions are documented in [`DEPLOYMENT.md`](DEPLOYMENT.md).

## Project Documentation

Additional project documentation is available in the repository:

| Document | Description |
|---|---|
| `SRS.md` | Software Requirements Specification |
| `API_SPECIFICATION.md` | API endpoint documentation |
| `DATABASE DESIGN.md` | Database design documentation |
| `Database_erd.png` | Entity Relationship Diagram |
| `TESTING_REPORT.md` | Testing documentation |
| `DEPLOYMENT.md` | Deployment instructions |
| `AI_USAGE_LOG.md` | AI assistance usage record |
| `APPLICATION_REPAIR_REPORT.md` | Application repair documentation |

## Author

**Aryaa Gajbhiye**  
Department of Information Technology  
B.Tech – Information Technology

---

*ResolveIT AI – Making IT Support Smarter, Faster, and More Organized.*
