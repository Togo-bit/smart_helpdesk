from datetime import datetime
from database_connection import get_connection
from priority_engine import (
    calculate_priority_details,
    calculate_sla_deadline,
    calculate_sla_boost
)


ACTIVE_STATUSES = (
    "NEW", "OPEN", "IN_PROGRESS", "PENDING", "ESCALATED"
)

QUEUE_STATUSES = (
    "NEW", "OPEN", "PENDING", "ESCALATED"
)

VALID_TRANSITIONS = {
    "NEW": ["OPEN", "IN_PROGRESS", "PENDING", "ESCALATED"],
    "OPEN": ["IN_PROGRESS", "PENDING", "ESCALATED", "RESOLVED"],
    "IN_PROGRESS": ["OPEN", "PENDING", "ESCALATED", "RESOLVED"],
    "PENDING": ["OPEN", "IN_PROGRESS", "ESCALATED", "RESOLVED"],
    "ESCALATED": ["OPEN", "IN_PROGRESS", "PENDING", "RESOLVED"],
    "RESOLVED": ["OPEN", "CLOSED"],
    "CLOSED": []
}


def fetch_all(query, values=()):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(query, values)
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def fetch_one(query, values=()):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(query, values)
        return cursor.fetchone()
    finally:
        cursor.close()
        connection.close()


def get_requesters():
    return fetch_all(
        "SELECT requester_id, name, email FROM requesters ORDER BY name"
    )


def get_agents():
    return fetch_all("""
        SELECT
            a.agent_id,
            a.agent_name,
            a.email,
            a.department,
            a.is_active
        FROM agents a
        ORDER BY a.agent_name
    """)


def get_dashboard_metrics():
    query = """
        SELECT
            COUNT(*) AS total_tickets,
            SUM(status IN ('NEW', 'OPEN', 'IN_PROGRESS',
                           'PENDING', 'ESCALATED')) AS active_tickets,
            SUM(status = 'RESOLVED') AS resolved_tickets,
            SUM(status = 'CLOSED') AS closed_tickets,
            SUM(priority_level = 'CRITICAL'
                AND status NOT IN ('RESOLVED', 'CLOSED')) AS critical_tickets,
            SUM(due_at < NOW()
                AND status NOT IN ('RESOLVED', 'CLOSED')) AS overdue_tickets
        FROM tickets
    """

    result = fetch_one(query)

    if not result:
        return {}

    return {
        key: int(value or 0)
        for key, value in result.items()
    }


def get_status_distribution():
    return fetch_all("""
        SELECT status, COUNT(*) AS total
        FROM tickets
        GROUP BY status
        ORDER BY total DESC
    """)


def get_priority_distribution():
    return fetch_all("""
        SELECT priority_level, COUNT(*) AS total
        FROM tickets
        GROUP BY priority_level
        ORDER BY FIELD(
            priority_level, 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'
        )
    """)


def get_recent_tickets(limit=10):
    return fetch_all("""
        SELECT
            t.ticket_id,
            r.name AS requester,
            t.subject,
            t.category,
            t.priority_level,
            t.status,
            t.created_at,
            a.agent_name AS assigned_agent
        FROM tickets t
        JOIN requesters r
            ON t.requester_id = r.requester_id
        LEFT JOIN agents a
            ON t.assigned_agent_id = a.agent_id
        ORDER BY t.created_at DESC
        LIMIT %s
    """, (limit,))


def get_tickets(status=None, priority=None, search_text=None):
    query = """
        SELECT
            t.ticket_id,
            r.name AS requester,
            t.subject,
            t.description,
            t.category,
            t.impact,
            t.urgency,
            t.priority_level,
            t.priority_score,
            t.status,
            t.created_at,
            t.due_at,
            a.agent_name AS assigned_agent
        FROM tickets t
        JOIN requesters r
            ON t.requester_id = r.requester_id
        LEFT JOIN agents a
            ON t.assigned_agent_id = a.agent_id
        WHERE 1 = 1
    """

    values = []

    if status and status != "ALL":
        query += " AND t.status = %s"
        values.append(status)

    if priority and priority != "ALL":
        query += " AND t.priority_level = %s"
        values.append(priority)

    if search_text:
        query += """
            AND (
                CAST(t.ticket_id AS CHAR) LIKE %s
                OR t.subject LIKE %s
                OR r.name LIKE %s
            )
        """
        search_value = f"%{search_text}%"
        values.extend([search_value, search_value, search_value])

    query += " ORDER BY t.created_at DESC"

    return fetch_all(query, tuple(values))


def get_ticket_detail(ticket_id):
    return fetch_one("""
        SELECT
            t.*,
            r.name AS requester_name,
            r.email AS requester_email,
            a.agent_name AS assigned_agent
        FROM tickets t
        JOIN requesters r
            ON t.requester_id = r.requester_id
        LEFT JOIN agents a
            ON t.assigned_agent_id = a.agent_id
        WHERE t.ticket_id = %s
    """, (ticket_id,))


def create_ticket_record(
    requester_id,
    subject,
    description,
    category,
    impact,
    urgency
):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT requester_id FROM requesters WHERE requester_id = %s",
            (requester_id,)
        )

        if not cursor.fetchone():
            raise ValueError("The selected requester does not exist.")

        score, priority, matched_keywords = calculate_priority_details(
            impact, urgency, subject, description
        )

        due_at = calculate_sla_deadline(priority)

        cursor.execute("""
            INSERT INTO tickets (
                requester_id,
                subject,
                description,
                category,
                impact,
                urgency,
                priority_level,
                priority_score,
                status,
                created_at,
                updated_at,
                due_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s,
                    'NEW', NOW(), NOW(), %s)
        """, (
            requester_id,
            subject,
            description,
            category,
            impact,
            urgency,
            priority,
            score,
            due_at
        ))

        ticket_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO ticket_history (
                ticket_id, old_status, new_status, changed_at
            )
            VALUES (%s, NULL, 'NEW', NOW())
        """, (ticket_id,))

        cursor.execute("""
            INSERT INTO ticket_messages (
                ticket_id, sender_type, sender_name, message, created_at
            )
            VALUES (
                %s, 'SYSTEM', 'System',
                'Ticket created successfully.', NOW()
            )
        """, (ticket_id,))

        connection.commit()

        return {
            "ticket_id": ticket_id,
            "priority": priority,
            "score": score,
            "due_at": due_at,
            "matched_keywords": matched_keywords
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def change_ticket_status_record(ticket_id, new_status):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT status
            FROM tickets
            WHERE ticket_id = %s
            FOR UPDATE
        """, (ticket_id,))

        ticket = cursor.fetchone()

        if not ticket:
            raise ValueError("Ticket not found.")

        old_status = ticket["status"]

        if new_status not in VALID_TRANSITIONS.get(old_status, []):
            raise ValueError(
                f"Cannot change status from {old_status} to {new_status}."
            )

        cursor.execute("""
            UPDATE tickets
            SET
                status = %s,
                updated_at = NOW(),
                resolved_at = CASE
                    WHEN %s = 'RESOLVED' THEN NOW()
                    WHEN %s = 'OPEN' THEN NULL
                    WHEN %s = 'IN_PROGRESS' THEN NULL
                    ELSE resolved_at
                END,
                closed_at = CASE
                    WHEN %s = 'CLOSED' THEN NOW()
                    ELSE closed_at
                END
            WHERE ticket_id = %s
        """, (
            new_status,
            new_status,
            new_status,
            new_status,
            new_status,
            ticket_id
        ))

        cursor.execute("""
            INSERT INTO ticket_history (
                ticket_id, old_status, new_status, changed_at
            )
            VALUES (%s, %s, %s, NOW())
        """, (ticket_id, old_status, new_status))

        cursor.execute("""
            INSERT INTO ticket_messages (
                ticket_id, sender_type, sender_name, message, created_at
            )
            VALUES (%s, 'SYSTEM', 'System', %s, NOW())
        """, (
            ticket_id,
            f"Status changed from {old_status} to {new_status}."
        ))

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def add_message_record(ticket_id, sender_type, sender_name, message):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT status
            FROM tickets
            WHERE ticket_id = %s
            FOR UPDATE
        """, (ticket_id,))

        ticket = cursor.fetchone()

        if not ticket:
            raise ValueError("Ticket not found.")

        if ticket["status"] == "CLOSED":
            raise ValueError("Cannot send a message to a closed ticket.")

        cursor.execute("""
            INSERT INTO ticket_messages (
                ticket_id, sender_type, sender_name, message, created_at
            )
            VALUES (%s, %s, %s, %s, NOW())
        """, (ticket_id, sender_type, sender_name, message))

        if sender_type == "REQUESTER" and ticket["status"] == "RESOLVED":
            cursor.execute("""
                UPDATE tickets
                SET status = 'OPEN',
                    resolved_at = NULL,
                    updated_at = NOW()
                WHERE ticket_id = %s
            """, (ticket_id,))

            cursor.execute("""
                INSERT INTO ticket_history (
                    ticket_id, old_status, new_status, changed_at
                )
                VALUES (%s, 'RESOLVED', 'OPEN', NOW())
            """, (ticket_id,))

            cursor.execute("""
                INSERT INTO ticket_messages (
                    ticket_id, sender_type, sender_name, message, created_at
                )
                VALUES (
                    %s, 'SYSTEM', 'System',
                    'Ticket automatically reopened after requester reply.',
                    NOW()
                )
            """, (ticket_id,))

        else:
            cursor.execute("""
                UPDATE tickets
                SET updated_at = NOW()
                WHERE ticket_id = %s
            """, (ticket_id,))

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def get_ticket_messages(ticket_id):
    return fetch_all("""
        SELECT
            message_id,
            sender_type,
            sender_name,
            message,
            created_at
        FROM ticket_messages
        WHERE ticket_id = %s
        ORDER BY created_at ASC, message_id ASC
    """, (ticket_id,))


def get_ticket_history(ticket_id):
    return fetch_all("""
        SELECT
            old_status,
            new_status,
            changed_at
        FROM ticket_history
        WHERE ticket_id = %s
        ORDER BY changed_at ASC
    """, (ticket_id,))


def get_priority_queue():
    tickets = fetch_all("""
        SELECT
            t.ticket_id,
            t.subject,
            t.category,
            t.priority_level,
            t.priority_score,
            t.status,
            t.created_at,
            t.due_at,
            r.name AS requester
        FROM tickets t
        JOIN requesters r
            ON t.requester_id = r.requester_id
        WHERE t.assigned_agent_id IS NULL
          AND t.status IN ('NEW', 'OPEN', 'PENDING', 'ESCALATED')
        ORDER BY t.created_at ASC
    """)

    queue = []

    for ticket in tickets:
        due_at = ticket["due_at"]

        sla_boost = calculate_sla_boost(due_at) if due_at else 0
        effective_score = int(ticket["priority_score"] or 0) + sla_boost

        due_timestamp = (
            due_at.timestamp()
            if due_at else float("inf")
        )

        created_timestamp = (
            ticket["created_at"].timestamp()
            if ticket["created_at"] else float("inf")
        )

        queue.append((
            -effective_score,
            due_timestamp,
            created_timestamp,
            ticket["ticket_id"],
            ticket
        ))

    queue.sort(key=lambda item: item[:4])

    return [item[4] | {
        "effective_score": -item[0],
        "sla_boost": item[4].get("sla_boost", 0)
    } for item in queue]


def assign_ticket_record(ticket_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT *
            FROM tickets
            WHERE ticket_id = %s
            FOR UPDATE
        """, (ticket_id,))

        ticket = cursor.fetchone()

        if not ticket:
            raise ValueError("Ticket not found.")

        if ticket["status"] in ("RESOLVED", "CLOSED"):
            raise ValueError("Cannot assign a resolved or closed ticket.")

        if ticket["assigned_agent_id"] is not None:
            raise ValueError("This ticket is already assigned.")

        category = ticket["category"]

        cursor.execute("""
            SELECT
                a.agent_id,
                a.agent_name,
                COUNT(t.ticket_id) AS workload
            FROM agents a
            JOIN agent_skills ags
                ON a.agent_id = ags.agent_id
            JOIN skills s
                ON ags.skill_id = s.skill_id
            LEFT JOIN tickets t
                ON t.assigned_agent_id = a.agent_id
               AND t.status IN (
                    'NEW', 'OPEN', 'IN_PROGRESS', 'PENDING', 'ESCALATED'
               )
            WHERE a.is_active = 1
              AND s.skill_name = %s
            GROUP BY a.agent_id, a.agent_name
            ORDER BY workload ASC, a.agent_id ASC
            FOR UPDATE
        """, (category,))

        eligible_agents = cursor.fetchall()

        if not eligible_agents:
            cursor.execute("""
                SELECT
                    a.agent_id,
                    a.agent_name,
                    COUNT(t.ticket_id) AS workload
                FROM agents a
                JOIN agent_skills ags
                    ON a.agent_id = ags.agent_id
                JOIN skills s
                    ON ags.skill_id = s.skill_id
                LEFT JOIN tickets t
                    ON t.assigned_agent_id = a.agent_id
                   AND t.status IN (
                        'NEW', 'OPEN', 'IN_PROGRESS', 'PENDING', 'ESCALATED'
                   )
                WHERE a.is_active = 1
                  AND s.skill_name = 'General'
                GROUP BY a.agent_id, a.agent_name
                ORDER BY workload ASC, a.agent_id ASC
                FOR UPDATE
            """)

            eligible_agents = cursor.fetchall()

        if not eligible_agents:
            raise ValueError("No eligible active agent is available.")

        selected_agent = eligible_agents[0]

        old_status = ticket["status"]
        new_status = "OPEN" if old_status == "NEW" else old_status

        cursor.execute("""
            UPDATE tickets
            SET assigned_agent_id = %s,
                status = %s,
                updated_at = NOW()
            WHERE ticket_id = %s
        """, (
            selected_agent["agent_id"],
            new_status,
            ticket_id
        ))

        cursor.execute("""
            INSERT INTO ticket_assignment_history (
                ticket_id,
                old_agent_id,
                new_agent_id,
                assignment_method,
                assigned_at
            )
            VALUES (%s, NULL, %s, 'SKILL_AND_LOAD', NOW())
        """, (ticket_id, selected_agent["agent_id"]))

        if new_status != old_status:
            cursor.execute("""
                INSERT INTO ticket_history (
                    ticket_id, old_status, new_status, changed_at
                )
                VALUES (%s, %s, %s, NOW())
            """, (ticket_id, old_status, new_status))

        cursor.execute("""
            INSERT INTO ticket_messages (
                ticket_id, sender_type, sender_name, message, created_at
            )
            VALUES (%s, 'SYSTEM', 'System', %s, NOW())
        """, (
            ticket_id,
            f"Ticket assigned to {selected_agent['agent_name']}."
        ))

        connection.commit()

        return {
            "agent_id": selected_agent["agent_id"],
            "agent_name": selected_agent["agent_name"],
            "ticket_id": ticket_id
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def get_agent_workload():
    return fetch_all("""
        SELECT
            a.agent_id,
            a.agent_name,
            a.department,
            GROUP_CONCAT(DISTINCT s.skill_name
                         ORDER BY s.skill_name SEPARATOR ', ') AS skills,
            COUNT(
                CASE
                    WHEN t.status IN (
                        'NEW', 'OPEN', 'IN_PROGRESS', 'PENDING', 'ESCALATED'
                    )
                    THEN t.ticket_id
                END
            ) AS active_tickets,
            COUNT(
                CASE
                    WHEN t.status IN ('RESOLVED', 'CLOSED')
                    THEN t.ticket_id
                END
            ) AS completed_tickets
        FROM agents a
        LEFT JOIN agent_skills ags
            ON a.agent_id = ags.agent_id
        LEFT JOIN skills s
            ON ags.skill_id = s.skill_id
        LEFT JOIN tickets t
            ON a.agent_id = t.assigned_agent_id
        WHERE a.is_active = 1
        GROUP BY a.agent_id, a.agent_name, a.department
        ORDER BY active_tickets ASC, a.agent_name
    """)
