import heapq

from datetime import datetime, timedelta

from database_connection import get_connection
from priority_engine import calculate_sla_boost


# Tickets that can enter the processing queue
ACTIVE_STATUSES = (
    "NEW",
    "OPEN",
    "PENDING",
    "ESCALATED"
)


def build_priority_queue():

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        query = """
        SELECT
            t.ticket_id,
            t.subject,
            t.description,
            t.category,
            t.priority_level,
            t.priority_score,
            t.status,
            t.due_at,
            t.created_at,
            r.name AS requester

        FROM tickets t

        JOIN requesters r
            ON t.requester_id = r.requester_id

        WHERE t.status IN (%s, %s, %s, %s)
          AND t.assigned_agent_id IS NULL

        """

        cursor.execute(query, ACTIVE_STATUSES)

        tickets = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    # Min-heap: lower tuple values are processed first
    priority_heap = []

    # Hash map: ticket ID -> ticket details
    ticket_map = {}

    for ticket in tickets:

        ticket_id = ticket["ticket_id"]

        base_score = ticket["priority_score"]

        # Handle tickets that do not have a deadline
        due_at = ticket["due_at"] or (
            datetime.now() + timedelta(days=36500)
        )

        # Calculate additional weight from SLA urgency
        sla_boost = calculate_sla_boost(due_at)

        effective_score = base_score + sla_boost

        # Store ticket in hash map
        ticket_map[ticket_id] = ticket

        # Convert datetime values into timestamps
        due_timestamp = due_at.timestamp()

        created_timestamp = ticket["created_at"].timestamp()

        # Negative score makes the highest score come first.
        # Earlier deadline breaks score ties.
        # Older creation time provides FIFO tie-breaking.
        heap_entry = (
            -effective_score,
            due_timestamp,
            created_timestamp,
            ticket_id
        )

        heapq.heappush(priority_heap, heap_entry)

    return priority_heap, ticket_map


def view_priority_queue():

    priority_heap, ticket_map = build_priority_queue()

    if not priority_heap:
        print("\nNo unassigned active tickets in the queue.")
        return

    print("\n========== PRIORITY QUEUE ==========")

    position = 1

    # Display a sorted copy without destroying the original heap
    sorted_queue = sorted(priority_heap)

    for entry in sorted_queue:

        ticket_id = entry[3]

        ticket = ticket_map[ticket_id]

        effective_score = -entry[0]

        print("\nPosition:", position)
        print("Ticket ID:", ticket_id)
        print("Subject:", ticket["subject"])
        print("Requester:", ticket["requester"])
        print("Priority:", ticket["priority_level"])
        print("Base Score:", ticket["priority_score"])
        print("Effective Score:", effective_score)
        print("Status:", ticket["status"])
        print("SLA Deadline:", ticket["due_at"])

        position += 1


def get_next_ticket():

    priority_heap, ticket_map = build_priority_queue()

    if not priority_heap:
        print("\nNo tickets are waiting for assignment.")
        return

    # Remove the highest-priority ticket from this in-memory heap
    highest_ticket = heapq.heappop(priority_heap)

    ticket_id = highest_ticket[3]

    ticket = ticket_map[ticket_id]

    print("\n========== NEXT TICKET ==========")

    print("Ticket ID:", ticket["ticket_id"])
    print("Subject:", ticket["subject"])
    print("Description:", ticket["description"])
    print("Requester:", ticket["requester"])
    print("Priority:", ticket["priority_level"])
    print("Priority Score:", ticket["priority_score"])
    print("Status:", ticket["status"])
    print("SLA Deadline:", ticket["due_at"])

    print("\nThis ticket should be considered next.")

    print(
        "\nNote: This only previews the next ticket. "
        "It does not assign or remove it from MySQL."
    )


def find_ticket_in_queue():

    try:
        ticket_id = int(input("Enter Ticket ID: "))

        priority_heap, ticket_map = build_priority_queue()

        # O(1) average-time dictionary lookup
        ticket = ticket_map.get(ticket_id)

        if ticket:

            print("\nTicket found in the processing queue.")

            print("Ticket ID:", ticket["ticket_id"])
            print("Subject:", ticket["subject"])
            print("Priority:", ticket["priority_level"])
            print("Priority Score:", ticket["priority_score"])
            print("Status:", ticket["status"])

        else:
            print("\nTicket is not currently in the processing queue.")

    except ValueError:
        print("Enter a valid ticket ID.")
