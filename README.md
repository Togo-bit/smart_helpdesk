# Smart Helpdesk & Ticket Management System

A Python and MySQL-based helpdesk application built with Streamlit to manage support tickets, prioritise issues, assign agents, track resolution progress, and monitor support operations through an interactive dashboard.

## Project Overview

Organisations often receive multiple support requests, making it difficult to identify urgent issues, distribute workloads efficiently, and ensure timely resolutions.

The **Smart Helpdesk & Ticket Management System** addresses this problem by providing a centralised platform for managing support tickets. It evaluates ticket priority based on impact, urgency, and relevant keywords, calculates SLA deadlines, and supports agent assignment based on skills and workload.

The application also provides ticket communication, status tracking, assignment history, and analytical reports to help monitor helpdesk operations.

## Key Features

- **Ticket Management:** Create, view, search, and filter support tickets.
- **Priority Calculation:** Automatically determines ticket priority using impact, urgency, and keyword-based scoring.
- **SLA Management:** Assigns resolution deadlines based on ticket priority and identifies overdue tickets.
- **Priority Queue:** Organises active tickets based on priority, SLA urgency, and ticket creation time.
- **Agent Assignment:** Supports skill-based and workload-based ticket assignment, with a General fallback.
- **Ticket Lifecycle Management:** Tracks ticket status changes and maintains ticket history.
- **Communication System:** Maintains conversations between requesters, agents, and the system.
- **Analytics Dashboard:** Displays ticket statistics, priority distribution, status distribution, and other operational reports.

## Application Screenshots

### 1. Application Architecture

The architecture diagram illustrates the overall application workflow, including the Streamlit interface, Python service layer, priority and DSA components, and MySQL database.

![Application Architecture](screenshots/architecture.png)

### 2. Dashboard

The main dashboard provides an overview of helpdesk operations through key metrics and graphical reports.

![Dashboard](screenshots/dashboard.png)

### 3. Ticket Management

The ticket management interface displays available support tickets and provides filtering options based on priority and status.

![Ticket Management](screenshots/tickets.png)

### 4. Ticket Communication

The communication interface displays the conversation history associated with an individual support ticket.

![Ticket Communication](screenshots/communication.png)

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend logic and application development |
| Streamlit | Interactive frontend |
| MySQL | Relational database management |
| Pandas | Data handling and analysis |
| mysql-connector-python | Python–MySQL connectivity |
| python-dotenv | Environment variable management |
| Heap / Priority Queue | Ticket prioritisation logic |
| Hash Maps | Efficient ticket lookup |
| Sorting | Ordering tickets based on priority and SLA criteria |

## Data Structures and Algorithms

The project incorporates DSA concepts to support efficient ticket management:

- **Heap / Priority Queue:** Implemented in the backend priority queue service to organise tickets using effective priority scores, SLA deadlines, creation timestamps, and ticket IDs.
- **Hash Maps:** Used for efficient ticket lookup.
- **Sorting:** Used to order tickets based on priority and deadline criteria.
- **FIFO Tie-Breaking:** Earlier-created tickets are prioritised when other ordering criteria are equal.

## Priority and SLA Logic

Ticket priority is calculated using:

- Impact
- Urgency
- Keyword-based weights from the ticket subject and description

The calculated score determines one of four priority levels:

| Priority | SLA Target |
|---|---|
| CRITICAL | 1 hour |
| HIGH | 4 hours |
| MEDIUM | 24 hours |
| LOW | 72 hours |

These SLA durations are configurable demonstration policies used in this project.

The priority queue also considers how close a ticket is to its SLA deadline when determining its effective ordering.

## Database Design

The application uses MySQL for persistent storage.

The database consists of the following tables:

| Table | Purpose |
|---|---|
| requesters | Stores requester information |
| agents | Stores support agent details |
| skills | Maintains available agent skills |
| agent_skills | Maps agents to their skills |
| tickets | Stores ticket information, priority, status, and SLA details |
| ticket_messages | Stores ticket conversations |
| ticket_history | Tracks ticket status changes |
| ticket_assignment_history | Records ticket assignment changes |

The SQL files are available in the `database/` directory.

- `schema.sql` – Database and table structure.
- `demo_data.sql` – Sample records for exploring the application.

## Project Structure

```text
Smart-Helpdesk-Ticket-Management/
│
├── app.py
├── main.py
├── database_connection.py
├── priority_engine.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── services/
│   ├── __init__.py
│   ├── ticket_service.py
│   ├── priority_queue_service.py
│   ├── assignment_service.py
│   ├── lifecycle_service.py
│   ├── analytics_service.py
│   └── streamlit_service.py
│
├── dsa/
│
├── database/
│   ├── schema.sql
│   └── demo_data.sql
│
└── screenshots/
    ├── architecture.png
    ├── dashboard.png
    ├── tickets.png
    └── communication.png
```

## Installation and Setup

### Prerequisites

- Python 3.10 or later
- MySQL Server
- MySQL Workbench (recommended)
- Git

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd Smart-Helpdesk-Ticket-Management
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it:

**Windows:**
```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure MySQL

- Open MySQL Workbench.
- Execute the SQL script in `database/schema.sql` to create the database and tables.
- Execute `database/demo_data.sql` to insert demonstration records.

### 5. Configure Environment Variables

Create a `.env` file in the project root directory using `.env.example` as a reference.

Add your MySQL connection details:

```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=smart_helpdesk
```

Replace the placeholder values with your own MySQL configuration.

**Note:** The `.env` file contains local database credentials and should never be uploaded to GitHub.

### 6. Run the Application

```bash
streamlit run app.py
```

The application will open in your browser.

## Future Improvements

Potential enhancements for future versions include:

- Automated email notifications for ticket updates.
- Sentiment-based ticket analysis.
- Customer satisfaction surveys.
- Advanced SLA monitoring and escalation automation.

## Author

Developed as a practical project combining Python development, Data Structures and Algorithms, MySQL database management, and interactive application development.
