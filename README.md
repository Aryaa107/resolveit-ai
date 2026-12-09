# ResolveIT AI
### AI-Powered IT Service Desk and Incident Management System

## 📌 Overview

ResolveIT AI is a full-featured IT Service Desk and Incident Management System (ITSM) designed for small to medium organizations. It provides a centralized platform for employees to raise support tickets, IT support staff to manage incidents, and administrators to monitor and configure the service desk.

The system includes AI-assisted features for incident classification, priority recommendation, troubleshooting suggestions, similar ticket detection, and knowledge base article recommendations — all implemented with a rule-based fallback that works without external API keys.

## 🎯 Key Features

### Authentication & Security
- JWT-based authentication with access/refresh tokens
- Role-based access control (Admin, Support Agent, Employee)
- Password hashing with bcrypt
- Rate limiting on login attempts
- Audit logging for sensitive operations
- Password change functionality
- Account activation/deactivation

### Ticket Management
- Complete ticket lifecycle (Open → Acknowledged → Assigned → In Progress → Pending User/Vendor → Resolved → Closed)
- Unique ticket numbers (RIT-YYYY-XXXXX)
- Categories, priorities, impact, urgency
- Due dates, SLA deadlines
- Comments (public) and internal notes (support-only)
- File attachments with type/size validation
- Full activity history
- Ticket assignment and reassignment
- Search, filter, pagination

### SLA Management
- Configurable SLA policies per priority
- Response and resolution time tracking
- Business hours support
- SLA breach detection and notifications
- Escalation levels
- SLA compliance reporting

### Notifications
- In-app notifications for ticket events
- Unread count and mark-as-read
- Notification preferences

### AI Assistant
- Automatic ticket categorization
- Priority recommendation
- Troubleshooting suggestions
- Similar ticket detection
- Knowledge base article recommendations
- Duplicate ticket warning

### Knowledge Base
- Article CRUD with categories
- Public/draft/archived states
- Search with filters
- Helpful/not helpful feedback
- Article-ticket linking

### Dashboards & Analytics
- Role-specific dashboards (Employee, Support, Admin)
- Real-time metrics from database
- CSV/JSON export for reports
- SLA compliance reports
- Weekly trend charts

### Backup & Recovery
- Manual backup creation
- Local and S3-compatible storage
- Backup history with status
- Restore workflow (admin only)

### Internationalization
- English, Hindi, Marathi
- Persistent language preference
- RTL-ready layout

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | React 18, Vite, React Router |
| Styling | Tailwind CSS |
| Backend | Python 3.11+, FastAPI |
| Database | SQLite (dev), PostgreSQL (prod) |
| ORM | SQLAlchemy 2.0 |
| Migrations | Alembic |
| Authentication | JWT (python-jose), bcrypt |
| File Upload | Local storage, S3-compatible |
| i18n | react-i18next |
| Charts | Chart.js |
| Icons | Lucide React |

## 📂 Project Structure

```
resolveit-ai/
├── backend/
│   ├── app/
│   │   ├── routes/          # API endpoints
│   │   │   ├── auth.py
│   │   │   ├── tickets.py
│   │   │   ├── assignments.py
│   │   │   ├── ai.py
│   │   │   ├── analytics.py
│   │   │   ├── comments.py
│   │   │   ├── sla.py
│   │   │   ├── notifications.py
│   │   │   ├── knowledge.py
│   │   │   └── backup.py
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # Business logic
│   │   ├── database.py
│   │   ├── config.py
│   │   └── main.py
│   ├── alembic/             # Database migrations
│   ├── requirements.txt
│   ├── .env.example
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── pages/           # Page components
│   │   ├── components/      # Reusable components
│   │   ├── layouts/         # Layout components
│   │   ├── services/        # API services
│   │   ├── i18n/            # Translations
│   │   ├── contexts/        # React contexts
│   │   └── styles/          # Global styles
│   ├── package.json
│   └── vite.config.js
├── docs/
├── README.md
└── .gitignore
```

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- Node.js 18+
- Git

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
# Edit .env with your settings

# Run database migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload --port 8001
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### Access the Application
- Frontend: http://localhost:5173
- Backend API: http://localhost:8001
- API Docs: http://localhost:8001/docs

## 🔧 Configuration

### Environment Variables (Backend)

| Variable | Description | Default |
|---|---|---|
| `DATABASE_URL` | Database connection string | `sqlite:///./resolveit_ai.db` |
| `JWT_SECRET_KEY` | Secret for JWT signing | **Required** |
| `JWT_ALGORITHM` | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | `30` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime | `7` |
| `CORS_ORIGINS` | Allowed CORS origins | `http://localhost:5173` |
| `SMTP_HOST` | SMTP server for emails | - |
| `S3_ENDPOINT_URL` | S3-compatible storage endpoint | - |
| `S3_ACCESS_KEY` | S3 access key | - |
| `S3_SECRET_KEY` | S3 secret key | - |
| `S3_BUCKET` | S3 bucket name | - |
| `BACKUP_DIR` | Local backup directory | `./backups` |

### Database Configuration

**SQLite (Development):**
```env
DATABASE_URL=sqlite:///./resolveit_ai.db
```

**PostgreSQL (Production):**
```env
DATABASE_URL=postgresql://user:password@localhost:5432/resolveit_db
DATABASE_POOL_SIZE=5
DATABASE_MAX_OVERFLOW=10
```

Run migrations after changing database:
```bash
alembic revision --autogenerate -m "Description"
alembic upgrade head
```

## 📚 API Documentation

Once the backend is running, visit:
- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

### Key Endpoints

| Module | Endpoints |
|---|---|
| **Auth** | `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/refresh`, `POST /api/auth/change-password`, `GET /api/auth/me`, `GET/POST/PATCH/DELETE /api/auth/users` |
| **Tickets** | `POST /api/tickets`, `GET /api/tickets`, `GET /api/tickets/{id}`, `PATCH /api/tickets/{id}`, `POST /api/tickets/{id}/assign`, `GET /api/tickets/{id}/comments`, `POST /api/tickets/{id}/comments`, `GET/POST /api/tickets/{id}/attachments` |
| **SLA** | `GET/POST /api/sla/policies`, `GET /api/sla/tickets/{id}/tracker`, `POST /api/sla/tickets/{id}/first-response`, `GET /api/sla/compliance`, `GET /api/sla/breaches` |
| **AI** | `POST /api/ai/classify`, `POST /api/ai/suggest-solution`, `POST /api/ai/insights` |
| **Knowledge** | `GET/POST /api/knowledge/categories`, `GET/POST /api/knowledge/articles`, `GET/PATCH/DELETE /api/knowledge/articles/{id}`, `POST /api/knowledge/articles/{id}/feedback`, `POST /api/knowledge/articles/{id}/link-ticket` |
| **Notifications** | `GET /api/notifications`, `GET /api/notifications/unread-count`, `PATCH /api/notifications/{id}/read`, `PATCH /api/notifications/read-all` |
| **Backup** | `POST /api/backup`, `GET /api/backup`, `GET /api/backup/{id}/download`, `POST /api/backup/{id}/restore` |
| **Analytics** | `GET /api/analytics/summary`, `GET /api/analytics/dashboard/employee|support|admin`, `GET /api/analytics/reports/tickets`, `GET /api/analytics/reports/sla` |

## 🌐 Internationalization

Supported languages:
- English (en) - Default
- Hindi (hi)
- Marathi (mr)

Language preference is stored in localStorage and applied immediately.

## 🧪 Testing

### Backend Tests
```bash
cd backend
pytest -v
```

### Frontend Tests
```bash
cd frontend
npm test
```

## 📦 Deployment

### Production Checklist
- [ ] Set strong `JWT_SECRET_KEY` (generate with `openssl rand -hex 32`)
- [ ] Configure PostgreSQL database
- [ ] Set `APP_ENV=production`
- [ ] Configure SMTP for email notifications
- [ ] Configure S3-compatible storage for backups
- [ ] Set up reverse proxy (nginx)
- [ ] Enable HTTPS
- [ ] Set secure CORS origins
- [ ] Configure log aggregation

### Docker (Example)
```dockerfile
# Backend
FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install -r requirements.txt
COPY backend/ .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

# Frontend
FROM node:18-alpine
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci --only=production
COPY frontend/ .
RUN npm run build
```

## 🔒 Security Considerations

- All passwords hashed with bcrypt (72-byte limit)
- JWT tokens with short expiry + refresh tokens
- Rate limiting on authentication endpoints
- Input validation on all endpoints
- Role-based access control enforced on backend
- Audit logging for sensitive operations
- File upload validation (type, size)
- SQL injection prevention via ORM
- CORS configured via environment

## 📝 License

This project is developed as part of an academic activity.

## 👩‍💻 Author

- **Name:** Aryaa Gajbhiye
- **Department:** Information Technology
- **Semester:** Sixth Semester
- **Academic Year:** 2026–2027

---

**ResolveIT AI – Making IT Support Smarter, Faster, and More Organized.**