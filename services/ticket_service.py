from database_connection import get_connection

from priority_engine import (
    calculate_priority_details,
    calculate_sla_deadline
)

# --------------------------------
# 1. CALCULATE PRIORITY
# --------------------------------

def calculate_priority(impact, urgency):

    score = impact * urgency

    if score >= 9:
        return "CRITICAL"
    elif score >= 6:
        return "HIGH"
    elif score >= 3:
        return "MEDIUM"
    else:
        return "LOW"


# --------------------------------
# 2. CREATE TICKET
# --------------------------------
def create_ticket():
    try:
        requester_id = int(input("Requester ID: "))

        subject = input("Subject: ").strip()
        description = input("Description: ").strip()
        category = input("Category: ").strip()

        impact = int(input("Impact (1-3): "))
        urgency = int(input("Urgency (1-3): "))

        if not subject or not description or not category:
            print("Text fields cannot be empty.")
            return

        if impact not in (1, 2, 3) or urgency not in (1, 2, 3):
            print("Impact and urgency must be between 1 and 3.")
            return

        # Calculate priority score and level
        score, priority, keywords = calculate_priority_details(
            impact,
            urgency,
            subject,
            description
        )

        # Calculate SLA deadline
        due_at = calculate_sla_deadline(priority)

        connection = get_connection()
        cursor = connection.cursor()

        try:
            query = """
            INSERT INTO tickets
            (
                requester_id,
                subject,
                description,
                category,
                impact,
                urgency,
                priority_level,
                priority_score,
                status,
                due_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """

            values = (
                requester_id,
                subject,
                description,
                category,
                impact,
                urgency,
                priority,
                score,
                "NEW",
                due_at
            )

            cursor.execute(query, values)

            ticket_id = cursor.lastrowid

            # Record initial ticket status
            cursor.execute("""
                INSERT INTO ticket_history
                (ticket_id, old_status, new_status)
                VALUES (%s, %s, %s)
            """, (ticket_id, None, "NEW"))

            connection.commit()

            print("\nTicket created successfully!")
            print("Ticket ID:", ticket_id)
            print("Priority:", priority)
            print("Priority Score:", score)
            print("SLA Deadline:", due_at)

            if keywords:
                print("Matched Keywords:", ", ".join(keywords))

        except Exception:
            connection.rollback()
            raise

        finally:
            cursor.close()
            connection.close()

    except ValueError:
        print("Please enter valid numeric values.")

    except Exception as error:
        print("Error creating ticket:", error)


# --------------------------------
# 3. VIEW ALL TICKETS
# --------------------------------

def view_tickets():

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        query = """
        SELECT
            t.ticket_id,
            r.name AS requester,
            a.agent_name AS assigned_agent,
            t.subject,
            t.category,
            t.priority_level,
            t.status,
            t.created_at
        FROM tickets t
        JOIN requesters r
            ON t.requester_id = r.requester_id
        LEFT JOIN agents a
            ON t.assigned_agent_id = a.agent_id
        ORDER BY t.created_at DESC
        """

        cursor.execute(query)

        tickets = cursor.fetchall()

        if not tickets:
            print("No tickets found.")
            return

        for ticket in tickets:
            print("-" * 40)
            for key, value in ticket.items():
                print(f"{key}: {value}")

    finally:
        cursor.close()
        connection.close()


# --------------------------------
# 4. SEARCH TICKET BY ID
# --------------------------------

def search_ticket():

    try:
        ticket_id = int(input("Enter Ticket ID: "))

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            query = """
            SELECT
                t.*,
                r.name AS requester,
                a.agent_name AS assigned_agent
            FROM tickets t
            JOIN requesters r
                ON t.requester_id = r.requester_id
            LEFT JOIN agents a
                ON t.assigned_agent_id = a.agent_id
            WHERE t.ticket_id = %s
            """

            cursor.execute(query, (ticket_id,))

            ticket = cursor.fetchone()

            if ticket:
                for key, value in ticket.items():
                    print(f"{key}: {value}")
            else:
                print("Ticket not found.")

        finally:
            cursor.close()
            connection.close()

    except ValueError:
        print("Enter a valid ticket ID.")


# --------------------------------
# 5. UPDATE TICKET STATUS
# --------------------------------

def update_ticket_status():

    ticket_id = int(input("Enter Ticket ID: "))

    valid_statuses = {
        "NEW", "OPEN", "IN_PROGRESS",
        "PENDING", "ESCALATED",
        "RESOLVED", "CLOSED"
    }

    new_status = input("Enter new status: ").strip().upper()

    if new_status not in valid_statuses:
        print("Invalid status.")
        return

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT status FROM tickets WHERE ticket_id = %s",
            (ticket_id,)
        )

        ticket = cursor.fetchone()

        if not ticket:
            print("Ticket not found.")
            return

        old_status = ticket["status"]

        if old_status == new_status:
            print("Ticket already has this status.")
            return

        if old_status in ("RESOLVED", "CLOSED"):
            print("This ticket is no longer active.")
            return

        cursor.execute("""
            UPDATE tickets
            SET status = %s,
                resolved_at = CASE
                    WHEN %s = 'RESOLVED' THEN CURRENT_TIMESTAMP
                    ELSE NULL
                END
            WHERE ticket_id = %s
        """, (new_status, new_status, ticket_id))

        cursor.execute("""
            INSERT INTO ticket_history
            (ticket_id, old_status, new_status)
            VALUES (%s, %s, %s)
        """, (ticket_id, old_status, new_status))

        connection.commit()

        print("Ticket status updated successfully!")

    except Exception as error:
        connection.rollback()
        print("Error:", error)

    finally:
        cursor.close()
        connection.close()


# --------------------------------
# 6. FILTER TICKETS
# --------------------------------

def filter_tickets():

    print("1. Filter by status")
    print("2. Filter by priority")
    print("3. Filter by category")

    choice = input("Choose filter: ")

    filters = {
        "1": "status",
        "2": "priority_level",
        "3": "category"
    }

    if choice not in filters:
        print("Invalid choice.")
        return

    column = filters[choice]
    value = input("Enter filter value: ").strip().upper()

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        query = f"""
        SELECT ticket_id, subject, category,
               priority_level, status
        FROM tickets
        WHERE {column} = %s
        ORDER BY created_at DESC
        """

        cursor.execute(query, (value,))

        tickets = cursor.fetchall()

        if not tickets:
            print("No matching tickets found.")
        else:
            for ticket in tickets:
                print(ticket)

    finally:
        cursor.close()
        connection.close()


# --------------------------------
# 7. ASSIGN TICKET TO AGENT
# --------------------------------

def assign_ticket():

    ticket_id = int(input("Enter Ticket ID: "))
    agent_id = int(input("Enter Agent ID: "))

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT ticket_id
            FROM tickets
            WHERE ticket_id = %s
        """, (ticket_id,))

        ticket = cursor.fetchone()

        if not ticket:
            print("Ticket not found.")
            return

        cursor.execute("""
            SELECT agent_id
            FROM agents
            WHERE agent_id = %s AND is_active = TRUE
        """, (agent_id,))

        agent = cursor.fetchone()

        if not agent:
            print("Agent not found or inactive.")
            return

        cursor.execute("""
            UPDATE tickets
            SET assigned_agent_id = %s
            WHERE ticket_id = %s
        """, (agent_id, ticket_id))

        connection.commit()

        print("Ticket assigned successfully!")

    except Exception as error:
        connection.rollback()
        print("Error:", error)

    finally:
        cursor.close()
        connection.close()
