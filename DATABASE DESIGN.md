# **DATABASE DESIGN**

## **Project Name**

**ResolveIT AI – AI-Powered IT Service Desk and Incident Management System**

## **1\. Database Information**

| Property | Details |
| ----- | ----- |
| Database Name | resolveit\_db |
| Database Management System | SQLite (initial development) |
| ORM | SQLAlchemy |
| Backend | Python, FastAPI |

The database is designed to store user accounts, incident tickets, ticket assignments, ticket activity history, and IT troubleshooting knowledge documents.

## **2\. Database Tables**

### **Table 1: users**

Stores information about registered users.

| Column | Data Type | Description |
| ----- | ----- | ----- |
| id | INTEGER | Primary Key, Auto Increment |
| name | VARCHAR(100) | User's full name |
| email | VARCHAR(150) | Unique email address |
| password\_hash | VARCHAR(255) | Hashed password |
| role | VARCHAR(20) | employee, support, admin |
| created\_at | DATETIME | Account creation time |

### **Table 2: tickets**

Stores information about reported IT incidents.

| Column | Data Type | Description |
| ----- | ----- | ----- |
| id | INTEGER | Primary Key, Auto Increment |
| created\_by | INTEGER | Foreign Key referencing users.id |
| title | VARCHAR(150) | Incident title |
| description | TEXT | Incident description |
| category | VARCHAR(50) | Incident category |
| priority | VARCHAR(20) | Low, Medium, High, Critical |
| status | VARCHAR(30) | Open, Assigned, In Progress, Resolved, Closed |
| created\_at | DATETIME | Ticket creation time |
| updated\_at | DATETIME | Last update time |

### **Table 3: ticket\_assignments**

Stores ticket assignment information.

| Column | Data Type | Description |
| ----- | ----- | ----- |
| id | INTEGER | Primary Key, Auto Increment |
| ticket\_id | INTEGER | Foreign Key referencing tickets.id |
| support\_user\_id | INTEGER | Foreign Key referencing users.id |
| assigned\_by | INTEGER | Foreign Key referencing users.id |
| assigned\_at | DATETIME | Assignment time |
| is\_current | BOOLEAN | Indicates current assignment |

### **Table 4: ticket\_history**

Stores updates and activities performed on tickets.

| Column | Data Type | Description |
| ----- | ----- | ----- |
| id | INTEGER | Primary Key, Auto Increment |
| ticket\_id | INTEGER | Foreign Key referencing tickets.id |
| user\_id | INTEGER | Foreign Key referencing users.id |
| event\_type | VARCHAR(50) | Type of activity |
| old\_value | TEXT | Previous value, if applicable |
| new\_value | TEXT | Updated value, if applicable |
| note | TEXT | Activity or resolution note |
| created\_at | DATETIME | Activity time |

### **Table 5: knowledge\_documents**

Stores information about IT troubleshooting documents used by the AI assistant.

| Column | Data Type | Description |
| ----- | ----- | ----- |
| id | INTEGER | Primary Key, Auto Increment |
| title | VARCHAR(200) | Document title |
| content | TEXT | Document content or extracted text |
| source | VARCHAR(255) | Document source or filename |
| created\_at | DATETIME | Document creation time |

*Note: If RAG is implemented with a separate vector store, embeddings and retrieval indexes will be maintained separately from these relational tables.*

## **3\. Database Relationships**

The database contains the following relationships:

1. One user can create multiple tickets.  
2. One ticket can have multiple assignment records.  
3. One support staff member can be assigned multiple tickets.  
4. One user can perform multiple ticket activities.  
5. One ticket can have multiple history records.  
6. Knowledge documents are maintained as a collection for AI-assisted retrieval.

## **4\. Primary Keys and Foreign Keys**

### **Primary Keys**

* users.id  
* tickets.id  
* ticket\_assignments.id  
* ticket\_history.id  
* knowledge\_documents.id

### **Foreign Key Relationships**

* tickets.created\_by references users.id  
* ticket\_assignments.ticket\_id references tickets.id  
* ticket\_assignments.support\_user\_id references users.id  
* ticket\_assignments.assigned\_by references users.id  
* ticket\_history.ticket\_id references tickets.id  
* ticket\_history.user\_id references users.id

## **5\. Entity Relationship Diagram (ER Diagram)**

The ER diagram represents the five database tables and their relationships.

```
erDiagram
    USERS ||--o{ TICKETS : creates
    USERS ||--o{ TICKET_ASSIGNMENTS : receives
    USERS ||--o{ TICKET_ASSIGNMENTS : assigns
    TICKETS ||--o{ TICKET_ASSIGNMENTS : has
    USERS ||--o{ TICKET_HISTORY : performs
    TICKETS ||--o{ TICKET_HISTORY : records

    USERS {
        int id PK
        string name
        string email
        string password_hash
        string role
        datetime created_at
    }

    TICKETS {
        int id PK
        int created_by FK
        string title
        string description
        string category
        string priority
        string status
        datetime created_at
        datetime updated_at
    }

    TICKET_ASSIGNMENTS {
        int id PK
        int ticket_id FK
        int support_user_id FK
        int assigned_by FK
        datetime assigned_at
        boolean is_current
    }

    TICKET_HISTORY {
        int id PK
        int ticket_id FK
        int user_id FK
        string event_type
        string old_value
        string new_value
        string note
        datetime created_at
    }

    KNOWLEDGE_DOCUMENTS {
        int id PK
        string title
        string content
        string source
        datetime created_at
    }
```

## **6\. Database Design Considerations**

* Each table has a primary key for unique identification.  
* Foreign keys maintain relationships between related records.  
* Email addresses must be unique.  
* Passwords are stored as hashes, not plain text.  
* Ticket history maintains a record of important activities.  
* Ticket assignments allow assignment changes to be tracked.  
* Knowledge documents provide source material for AI-powered troubleshooting.

## **7\. Conclusion**

The proposed database design provides a structured foundation for ResolveIT AI. It organizes user information, incident tickets, assignments, ticket activities, and troubleshooting documents into related tables.

This design will support the upcoming backend development and API implementation.

