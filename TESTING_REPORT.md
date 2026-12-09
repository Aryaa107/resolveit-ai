# ResolveIT AI - Backend Testing Report

## API Validation

| Test Case | Expected Status | Actual Status | Result |
|---|---|---|---|
| Invalid email registration | 422 | | |
| Short password registration | 422 | | |
| Nonexistent ticket lookup | 404 | | |
| Nonexistent support user assignment | 404 | | |
| Assign ticket to employee | 400 | | |
| Short AI description | 422 | | |
| Analytics without authentication | 401 | | |

## Notes
- Backend tested using FastAPI Swagger UI.
- Database: SQLite
- Framework: FastAPI
- ORM: SQLAlchemy