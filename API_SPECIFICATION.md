# **API SPECIFICATION**

## **Project Name**

**ResolveIT AI – AI-Powered IT Service Desk and Incident Management System**

## **1\. Introduction**

The ResolveIT AI backend will provide RESTful APIs for communication between the React frontend, database, and AI services.

The APIs will handle user authentication, incident management, ticket assignment, AI-powered assistance, and dashboard analytics.

## **2\. Base URL**

```
http://localhost:8000/api
```

The base URL is intended for local development and may change during deployment.

## **3\. Authentication**

The system will use JSON Web Tokens (JWT) for user authentication.

* Users must log in to receive an access token.  
* Protected endpoints will require a valid access token.  
* Access permissions will depend on the authenticated user's role.  
* Passwords will be securely hashed before database storage.

## **4\. API Endpoint List**

The following APIs are planned for the project. They are specifications and are not yet implemented.

| No. | Method | Endpoint | Purpose |
| ----- | ----- | ----- | ----- |
| 1 | POST | /auth/register | Register a new user |
| 2 | POST | /auth/login | Authenticate a user |
| 3 | POST | /tickets | Create a support ticket |
| 4 | GET | /tickets | Retrieve support tickets |
| 5 | PATCH | /tickets/{id} | Update ticket information |
| 6 | POST | /tickets/{id}/assign | Assign a ticket to support staff |
| 7 | POST | /ai/classify | Classify an incident using AI |
| 8 | POST | /ai/suggest-solution | Generate troubleshooting suggestions |
| 9 | GET | /analytics/summary | Retrieve dashboard statistics |

## **5\. API Description**

### **1\. User Registration**

**Endpoint:** POST `/auth/register`

**Purpose:** Creates a new employee account.

**Request Body:**

```
{
  "name": "User Name",
  "email": "user@example.com",
  "password": "password123"
}
```

**Expected Response:**

```
{
  "message": "User registered successfully"
}
```

### **2\. User Login**

**Endpoint:** POST `/auth/login`

**Purpose:** Authenticates a registered user and provides an access token.

**Request Body:**

```
{
  "email": "user@example.com",
  "password": "password123"
}
```

**Expected Response:**

```
{
  "access_token": "generated_jwt_token",
  "token_type": "bearer"
}
```

### **3\. Create Ticket**

**Endpoint:** POST `/tickets`

**Purpose:** Allows an employee to report a new IT-related incident.

**Request Body:**

```
{
  "title": "Internet Connection Issue",
  "description": "Unable to connect to the office network",
  "category": "Network",
  "priority": "Medium"
}
```

**Expected Response:**

```
{
  "message": "Ticket created successfully",
  "ticket_id": 1
}
```

### **4\. Get All Tickets**

**Endpoint:** GET `/tickets`

**Purpose:** Retrieves tickets accessible to the authenticated user. Results may be filtered according to user role.

**Expected Response:**

```
{
  "tickets": [
    {
      "id": 1,
      "title": "Internet Connection Issue",
      "category": "Network",
      "priority": "Medium",
      "status": "Open"
    }
  ]
}
```

### **5\. Update Ticket**

**Endpoint:** PATCH `/tickets/{id}`

**Purpose:** Updates ticket information, status, or resolution details according to user permissions.

**Request Body:**

```
{
  "status": "In Progress",
  "note": "Issue is being investigated"
}
```

**Expected Response:**

```
{
  "message": "Ticket updated successfully"
}
```

### **6\. Assign Ticket**

**Endpoint:** POST `/tickets/{id}/assign`

**Purpose:** Assigns an incident ticket to an available IT support staff member.

**Request Body:**

```
{
  "support_user_id": 2
}
```

**Expected Response:**

```
{
  "message": "Ticket assigned successfully"
}
```

### **7\. AI Incident Classification**

**Endpoint:** POST `/ai/classify`

**Purpose:** Analyzes an incident description and suggests a suitable category and priority.

**Request Body:**

```
{
  "description": "My laptop cannot connect to the office Wi-Fi"
}
```

**Expected Response:**

```
{
  "category": "Network",
  "suggested_priority": "Medium"
}
```

### **8\. AI Troubleshooting Suggestions**

**Endpoint:** POST `/ai/suggest-solution`

**Purpose:** Generates troubleshooting suggestions using the incident description and relevant information retrieved from the IT knowledge base.

**Request Body:**

```
{
  "description": "Unable to connect to the office Wi-Fi"
}
```

**Expected Response:**

```
{
  "suggestions": [
    "Check whether Wi-Fi is enabled.",
    "Restart the network adapter.",
    "Verify the network credentials."
  ]
}
```

### **9\. Dashboard Analytics**

**Endpoint:** GET `/analytics/summary`

**Purpose:** Retrieves ticket statistics for the dashboard.

**Expected Response:**

```
{
  "total_tickets": 50,
  "open_tickets": 15,
  "in_progress": 10,
  "resolved_tickets": 25
}
```

## **6\. API Response and Error Handling**

The backend will use standard HTTP status codes.

| Status Code | Description |
| ----- | ----- |
| 200 | Request successful |
| 201 | Resource created successfully |
| 400 | Invalid request |
| 401 | Authentication required or invalid |
| 403 | Access forbidden |
| 404 | Resource not found |
| 422 | Request validation failed |
| 500 | Internal server error |

Error responses will contain a suitable message describing the issue.

## **7\. API Security**

* JWT authentication will protect restricted endpoints.  
* Role-based authorization will control access.  
* Request data will be validated by the backend.  
* Passwords and sensitive credentials will not be exposed in API responses.  
* AI API credentials will be stored securely using environment variables.

## **8\. API Testing**

The planned APIs will be tested for:

* Valid and invalid user authentication.  
* Ticket creation and retrieval.  
* Ticket updates and assignment.  
* Role-based access restrictions.  
* AI classification and troubleshooting responses.  
* Dashboard statistics.  
* Invalid inputs and error handling.

## **9\. Conclusion**

The proposed API specification defines communication between the frontend, backend, database, and AI services of ResolveIT AI.

These endpoints will provide the foundation for implementing user authentication, incident management, AI assistance, and dashboard functionality.

