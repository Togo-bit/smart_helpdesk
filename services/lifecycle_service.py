
from database_connection import get_connection


# Allowed ticket status transitions
VALID_TRANSITIONS = {
    "NEW": ["OPEN", "IN_PROGRESS", "PENDING", "ESCALATED"],
    "OPEN": ["IN_PROGRESS", "PENDING", "ESCALATED", "RESOLVED"],
    "IN_PROGRESS": ["OPEN", "PENDING", "ESCALATED", "RESOLVED"],
    "PENDING": ["OPEN", "IN_PROGRESS", "ESCALATED", "RESOLVED"],
    "ESCALATED": ["OPEN", "IN_PROGRESS", "PENDING", "RESOLVED"],
    "RESOLVED": ["OPEN", "CLOSED"],
    "CLOSED": []
}


def add_ticket_message():

    connection = None
    cursor = None

    try:
        ticket_id = int(input("Enter Ticket ID: "))

        sender_type = input(
            "Sender Type (REQUESTER / AGENT): "
        ).strip().upper()

        if sender_type not in ("REQUESTER", "AGENT"):
            print("Invalid sender type.")
            return

        sender_name = input("Enter sender name: ").strip()
        message = input("Enter message: ").strip()

        if not sender_name or not message:
            print("Sender name and message cannot be empty.")
            return

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # Lock the ticket while processing the message
        cursor.execute("""
            SELECT ticket_id, status
            FROM tickets
            WHERE ticket_id = %s
            FOR UPDATE
        """, (ticket_id,))

        ticket = cursor.fetchone()

        if not ticket:
            print("Ticket not found.")
            return

        if ticket["status"] == "CLOSED":
            print("Cannot add messages to a closed ticket.")
            return

        # Insert message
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
            sender_type,
            sender_name,
            message
        ))

        # Reopen resolved tickets when the requester replies
        if (
            sender_type == "REQUESTER"
            and ticket["status"] == "RESOLVED"
        ):

            cursor.execute("""
                UPDATE tickets
                SET status = 'OPEN',
                    resolved_at = NULL,
                    closed_at = NULL
                WHERE ticket_id = %s
            """, (ticket_id,))

            cursor.execute("""
                INSERT INTO ticket_history
                (ticket_id, old_status, new_status)
                VALUES (%s, %s, %s)
            """, (
                ticket_id,
                "RESOLVED",
                "OPEN"
            ))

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
                "Ticket automatically reopened because "
                "the requester sent a new message."
            ))

            print("Ticket reopened because the requester replied.")

        connection.commit()

        print("Message added successfully!")

    except ValueError:
        print("Enter a valid ticket ID.")

    except Exception as error:

        if connection:
            connection.rollback()

        print("Error adding message:", error)

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


def view_ticket_conversation():

    connection = None
    cursor = None

    try:
        ticket_id = int(input("Enter Ticket ID: "))

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT ticket_id
            FROM tickets
            WHERE ticket_id = %s
        """, (ticket_id,))

        if not cursor.fetchone():
            print("Ticket not found.")
            return

        cursor.execute("""
            SELECT
                sender_type,
                sender_name,
                message,
                created_at
            FROM ticket_messages
            WHERE ticket_id = %s
            ORDER BY created_at ASC, message_id ASC
        """, (ticket_id,))

        messages = cursor.fetchall()

        print("\n========== TICKET CONVERSATION ==========")

        if not messages:
            print("No messages found.")
            return

        for item in messages:

            print("\n----------------------------------")
            print("Sender:", item["sender_name"])
            print("Type:", item["sender_type"])
            print("Time:", item["created_at"])
            print("Message:", item["message"])

    except ValueError:
        print("Enter a valid ticket ID.")

    except Exception as error:
        print("Error retrieving conversation:", error)

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


def change_ticket_status():

    connection = None
    cursor = None

    try:
        ticket_id = int(input("Enter Ticket ID: "))

        new_status = input(
            "Enter new status: "
        ).strip().upper()

        if new_status not in VALID_TRANSITIONS:
            print("Invalid status.")
            return

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # Lock ticket while updating its status
        cursor.execute("""
            SELECT ticket_id, status
            FROM tickets
            WHERE ticket_id = %s
            FOR UPDATE
        """, (ticket_id,))

        ticket = cursor.fetchone()

        if not ticket:
            print("Ticket not found.")
            return

        old_status = ticket["status"]

        if old_status == new_status:
            print("Ticket already has this status.")
            return

        allowed = VALID_TRANSITIONS[old_status]

        if new_status not in allowed:
            print(
                f"Cannot change status from {old_status} "
                f"to {new_status}."
            )
            print("Allowed transitions:", allowed)
            return

        # Update ticket lifecycle timestamps
        cursor.execute("""
            UPDATE tickets
            SET
                status = %s,

                resolved_at = CASE
                    WHEN %s = 'RESOLVED'
                        THEN CURRENT_TIMESTAMP
                    WHEN %s = 'OPEN'
                        THEN NULL
                    ELSE resolved_at
                END,

                closed_at = CASE
                    WHEN %s = 'CLOSED'
                        THEN CURRENT_TIMESTAMP
                    WHEN %s = 'OPEN'
                        THEN NULL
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

        # Record status history
        cursor.execute("""
            INSERT INTO ticket_history
            (ticket_id, old_status, new_status)
            VALUES (%s, %s, %s)
        """, (
            ticket_id,
            old_status,
            new_status
        ))

        # Record system activity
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
            f"Ticket status changed from {old_status} "
            f"to {new_status}."
        ))

        connection.commit()

        print("\nTicket status updated successfully!")
        print("Previous Status:", old_status)
        print("New Status:", new_status)

    except ValueError:
        print("Enter a valid ticket ID.")

    except Exception as error:

        if connection:
            connection.rollback()

        print("Error updating ticket status:", error)

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


def view_ticket_timeline():

    connection = None
    cursor = None

    try:
        ticket_id = int(input("Enter Ticket ID: "))

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT ticket_id
            FROM tickets
            WHERE ticket_id = %s
        """, (ticket_id,))

        if not cursor.fetchone():
            print("Ticket not found.")
            return

        # Combine messages and status changes
        query = """
            SELECT
                created_at AS activity_time,
                'MESSAGE' AS activity_type,
                sender_name AS actor,
                message AS activity_details
            FROM ticket_messages
            WHERE ticket_id = %s

            UNION ALL

            SELECT
                changed_at AS activity_time,
                'STATUS_CHANGE' AS activity_type,
                'System' AS actor,
                CONCAT(
                    COALESCE(old_status, 'NONE'),
                    ' -> ',
                    new_status
                ) AS activity_details
            FROM ticket_history
            WHERE ticket_id = %s

            ORDER BY activity_time ASC
        """

        cursor.execute(query, (ticket_id, ticket_id))

        activities = cursor.fetchall()

        print("\n========== TICKET ACTIVITY TIMELINE ==========")

        if not activities:
            print("No activity recorded.")
            return

        for activity in activities:

            print("\n----------------------------------")
            print("Time:", activity["activity_time"])
            print("Activity:", activity["activity_type"])
            print("Actor:", activity["actor"])
            print("Details:", activity["activity_details"])

    except ValueError:
        print("Enter a valid ticket ID.")

    except Exception as error:
        print("Error retrieving timeline:", error)

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()
