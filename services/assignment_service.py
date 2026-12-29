from database_connection import get_connection

from services.priority_queue_service import build_priority_queue


ACTIVE_STATUSES = (
    "NEW",
    "OPEN",
    "IN_PROGRESS",
    "PENDING",
    "ESCALATED"
)


def get_eligible_agents(cursor, category):
    """
    Find active agents with the required skill.

    If no exact skill match exists, use agents
    with the General skill as a fallback.

    Agents are ordered by active workload.
    """

    query = """
        SELECT
            a.agent_id,
            a.agent_name,
            COUNT(t.ticket_id) AS active_workload

        FROM agents a

        JOIN agent_skills ag
            ON a.agent_id = ag.agent_id

        JOIN skills s
            ON ag.skill_id = s.skill_id

        LEFT JOIN tickets t
            ON a.agent_id = t.assigned_agent_id
            AND t.status IN (
                'NEW',
                'OPEN',
                'IN_PROGRESS',
                'PENDING',
                'ESCALATED'
            )

        WHERE a.is_active = TRUE
          AND LOWER(s.skill_name) = LOWER(%s)

        GROUP BY a.agent_id, a.agent_name

        ORDER BY active_workload ASC, a.agent_id ASC
    """

    # First, search for an exact category match
    cursor.execute(query, (category,))
    agents = cursor.fetchall()

    if agents:
        return agents, "EXACT_SKILL"

    # If no exact match, search for General agents
    cursor.execute(query, ("General",))
    agents = cursor.fetchall()

    if agents:
        return agents, "GENERAL_FALLBACK"

    return [], None


def assign_ticket_to_agent(ticket_id):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # Lock the ticket row during assignment
        cursor.execute("""
            SELECT
                ticket_id,
                category,
                status,
                assigned_agent_id
            FROM tickets
            WHERE ticket_id = %s
            FOR UPDATE
        """, (ticket_id,))

        ticket = cursor.fetchone()

        if not ticket:
            print("Ticket not found.")
            return False

        if ticket["status"] in ("RESOLVED", "CLOSED"):
            print("Cannot assign a resolved or closed ticket.")
            return False

        if ticket["assigned_agent_id"] is not None:
            print("This ticket is already assigned.")
            return False

        # Find eligible agents
        agents, matching_type = get_eligible_agents(
            cursor,
            ticket["category"]
        )

        if not agents:
            print(
                "No active agent has the required skill "
                "or the General fallback skill."
            )
            return False

        # First agent has the lowest workload
        selected_agent = agents[0]

        agent_id = selected_agent["agent_id"]
        agent_name = selected_agent["agent_name"]

        old_status = ticket["status"]

        new_status = (
            "OPEN" if old_status == "NEW" else old_status
        )

        # Assign the ticket
        cursor.execute("""
            UPDATE tickets
            SET assigned_agent_id = %s,
                status = %s
            WHERE ticket_id = %s
        """, (agent_id, new_status, ticket_id))

        # Record assignment history
        cursor.execute("""
            INSERT INTO ticket_assignment_history
            (
                ticket_id,
                old_agent_id,
                new_agent_id,
                assignment_method
            )
            VALUES (%s, %s, %s, %s)
        """, (
            ticket_id,
            None,
            agent_id,
            matching_type
        ))

        # Record status history if status changed
        if old_status != new_status:
            cursor.execute("""
                INSERT INTO ticket_history
                (ticket_id, old_status, new_status)
                VALUES (%s, %s, %s)
            """, (ticket_id, old_status, new_status))

        # Add a system message
        cursor.execute("""
            INSERT INTO ticket_messages
            (
                ticket_id,
                sender_type,
                sender_name,
                message
            )
            VALUES (%s, %s, %s, %s)
        """, (
            ticket_id,
            "SYSTEM",
            "System",
            f"Ticket assigned to {agent_name}."
        ))

        connection.commit()

        print("\n========== ASSIGNMENT SUCCESSFUL ==========")
        print("Ticket ID:", ticket_id)
        print("Assigned Agent:", agent_name)
        print("Agent ID:", agent_id)
        print("Agent's Previous Active Workload:",
              selected_agent["active_workload"])
        print("Matching Method:", matching_type)

        return True

    except Exception as error:

        if connection:
            connection.rollback()

        print("Assignment error:", error)
        return False

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


def assign_ticket_by_id():

    try:
        ticket_id = int(input("Enter Ticket ID: "))

        assign_ticket_to_agent(ticket_id)

    except ValueError:
        print("Enter a valid ticket ID.")


def auto_assign_next_ticket():

    # Get the current priority queue
    priority_heap, ticket_map = build_priority_queue()

    if not priority_heap:
        print("No unassigned active tickets available.")
        return

    # Highest-priority ticket comes first
    next_ticket = priority_heap[0]

    ticket_id = next_ticket[3]

    ticket = ticket_map[ticket_id]

    print("\n========== SELECTED PRIORITY TICKET ==========")
    print("Ticket ID:", ticket_id)
    print("Subject:", ticket["subject"])
    print("Category:", ticket["category"])
    print("Priority:", ticket["priority_level"])

    print("\nFinding the best available agent...")

    # Assign the selected ticket
    assign_ticket_to_agent(ticket_id)


def view_agent_workload():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                a.agent_id,
                a.agent_name,
                a.department,
                COUNT(t.ticket_id) AS active_workload,
                GROUP_CONCAT(DISTINCT s.skill_name) AS skills

            FROM agents a

            LEFT JOIN agent_skills ag
                ON a.agent_id = ag.agent_id

            LEFT JOIN skills s
                ON ag.skill_id = s.skill_id

            LEFT JOIN tickets t
                ON a.agent_id = t.assigned_agent_id
                AND t.status IN (
                    'NEW',
                    'OPEN',
                    'IN_PROGRESS',
                    'PENDING',
                    'ESCALATED'
                )

            WHERE a.is_active = TRUE

            GROUP BY
                a.agent_id,
                a.agent_name,
                a.department

            ORDER BY
                active_workload ASC,
                a.agent_id ASC
        """

        cursor.execute(query)

        agents = cursor.fetchall()

        if not agents:
            print("No active agents found.")
            return

        print("\n========== AGENT WORKLOAD ==========")

        for agent in agents:

            print("\nAgent ID:", agent["agent_id"])
            print("Name:", agent["agent_name"])
            print("Department:", agent["department"])
            print("Skills:", agent["skills"] or "None")
            print("Active Tickets:", agent["active_workload"])

    except Exception as error:
        print("Error retrieving workload:", error)

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()
