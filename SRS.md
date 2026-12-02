# **Software Requirements Specification (SRS)**

## **1\. Project Title**

AI-Powered IT Service Desk and Incident Management System (ResolveIT AI)

## **2\. Project Overview**

ResolveIT AI is a web-based IT Service Desk and Incident Management System that provides a centralized platform for reporting, managing, tracking, and resolving IT-related incidents.

The system connects employees, IT support staff, and administrators through a common platform.

It allows employees to create support tickets, track incident status, receive AI-based troubleshooting suggestions, and manage IT-related issues efficiently. The system also assists support staff with incident classification and priority recommendations using Artificial Intelligence.

## **3\. User Roles**

1. Employee  
2. IT Support Staff  
3. Administrator

## **4\. Functional Requirements**

### **FR-01: User Registration**

The system shall allow new users to register using their name, email, password, and role.

### **FR-02: User Login**

The system shall allow registered users to log in securely using their email and password.

### **FR-03: User Profile**

The system shall allow users to view and manage their profile information.

### **FR-04: Incident Ticket Creation**

The system shall allow employees to create IT support tickets with a title, description, category, and priority.

### **FR-05: Ticket Management**

The system shall allow authorized users to view, update, and manage incident tickets.

### **FR-06: Ticket Assignment**

The system shall allow administrators or authorized personnel to assign incident tickets to IT support staff.

### **FR-07: Ticket Status Tracking**

The system shall allow users to track ticket progress through statuses such as Open, Assigned, In Progress, Resolved, and Closed.

### **FR-08: AI-Based Incident Classification**

The system shall analyze incident descriptions using AI to suggest suitable incident categories and priority levels.

### **FR-09: AI Troubleshooting Assistance**

The system shall provide troubleshooting suggestions using AI and relevant information retrieved from IT knowledge documents.

### **FR-10: Dashboard and Analytics**

The system shall provide users with a dashboard to view relevant ticket information, incident statistics, assignments, and resolution activities.

## **5\. Non-Functional Requirements**

### **NFR-01: Security**

The system shall store passwords in hashed format and protect restricted operations through authentication and role-based access control.

### **NFR-02: Performance**

The system should respond to normal user requests within a reasonable time.

### **NFR-03: Usability**

The system shall provide a simple and user-friendly interface for all user roles.

### **NFR-04: Reliability**

The system shall store user and incident information consistently and handle errors properly.

### **NFR-05: Maintainability**

The application shall use a modular structure so that features can be updated easily.

### **NFR-06: Scalability**

The system should support adding more users, support staff, and incident tickets in the future.

## **6\. Project Scope**

The project will provide a common web-based platform for employees, IT support staff, and administrators to manage IT-related incidents.

The system will include:

1. User registration, login, and role-based access.  
2. IT incident ticket creation and management.  
3. Ticket assignment and status tracking.  
4. AI-based incident classification and priority recommendations.  
5. AI-powered troubleshooting assistance using RAG.  
6. Dashboard and analytics for monitoring support activities.

## **7\. Project Limitations**

1. AI-based incident classification and priority recommendations may not always be completely accurate.  
2. AI troubleshooting suggestions will depend on the quality and availability of information in the knowledge base.  
3. AI-generated suggestions will assist users and support staff but will not independently guarantee incident resolution.  
4. The system will require an internet connection for hosted AI services.  
5. Final incident priority and resolution decisions will remain with authorized support staff.

## **8\. Expected Outcome**

A functional web-based IT Service Desk and Incident Management System that allows employees to report and track IT issues, enables support staff to manage incidents, and provides AI-based classification, priority recommendations, troubleshooting assistance, and dashboard analytics.

