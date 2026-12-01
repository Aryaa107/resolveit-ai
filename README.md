# ResolveIT AI
### AI-Powered IT Service Desk and Incident Management System

## 📌 Overview

ResolveIT AI is a web-based IT Service Desk and Incident Management System designed to simplify the reporting, tracking, and resolution of IT-related issues.

The platform provides a centralized environment where employees can raise support tickets, IT support staff can manage incidents, and administrators can monitor service desk activities.

It also aims to integrate Artificial Intelligence (AI) to assist with incident classification, priority recommendations, and troubleshooting suggestions.

## 🎯 Objectives

- Develop a centralized IT incident management platform.
- Simplify ticket creation, assignment, and tracking.
- Implement secure authentication and role-based access.
- Integrate AI for incident classification and troubleshooting assistance.
- Provide dashboards for monitoring ticket activities.

## 🧩 Main Modules

1. **User Management and Authentication** – Registration, login, and role-based access for employees, support staff, and administrators.
2. **Incident and Ticket Management** – Create, view, update, and manage IT support tickets.
3. **Ticket Assignment and Status Tracking** – Assign tickets to support staff and monitor their progress.
4. **AI-Powered Incident Assistant** – AI-based incident classification, priority suggestions, and troubleshooting assistance.
5. **Dashboard and Analytics** – Display ticket statistics, categories, priorities, and resolution activities.

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | React.js, Vite |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| Database | SQLite / PostgreSQL |
| ORM | SQLAlchemy |
| Authentication | JWT, Password Hashing |
| AI Integration | Hosted LLM API |
| Knowledge Retrieval | RAG |
| Testing | Pytest |
| Version Control | Git, GitHub |

*The technology stack may be refined during implementation.*

## 🔗 Planned API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Register a user |
| POST | `/api/auth/login` | User authentication |
| POST | `/api/tickets` | Create a ticket |
| GET | `/api/tickets` | Retrieve tickets |
| PATCH | `/api/tickets/{id}` | Update a ticket |
| POST | `/api/tickets/{id}/assign` | Assign a ticket |
| POST | `/api/ai/classify` | Classify an incident |
| POST | `/api/ai/suggest-solution` | Suggest troubleshooting solutions |
| GET | `/api/analytics/summary` | Retrieve dashboard statistics |

## 🤖 AI Integration

The project aims to use AI for:

- Automatic incident classification.
- Ticket priority recommendations.
- AI-generated troubleshooting suggestions.
- Retrieval-Augmented Generation (RAG) to retrieve relevant information from IT troubleshooting documents.

## 🏗️ Proposed System Architecture

```text
        User Interface
        (React + Vite)
              |
              ▼
        FastAPI Backend
              |
       ┌──────┼──────┐
       ▼      ▼      ▼
    Database AI API  RAG
```

## 📂 Project Structure

```text
ResolveIT-AI/
│
├── frontend/
├── backend/
├── docs/
├── tests/
│
├── README.md
├── AI_USAGE_LOG.md
└── .gitignore
```

## 👩‍💻 Student Information

- **Name:** Aryaa Gajbhiye
- **Department:** Information Technology
- **Semester:** Sixth Semester
- **Academic Year:** 2026–2027

---

*Developed as part of the Winter School Activity.*

**ResolveIT AI – Making IT Support Smarter, Faster, and More Organized.**
