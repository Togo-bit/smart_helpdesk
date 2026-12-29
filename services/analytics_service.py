
from database_connection import get_connection


# --------------------------------------------------
# DATABASE HELPERS
# --------------------------------------------------

def fetch_all(query, values=()):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(query, values)

        return cursor.fetchall()

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


def fetch_one(query, values=()):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(query, values)

        return cursor.fetchone()

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# --------------------------------------------------
# DISPLAY HELPER
# --------------------------------------------------

def display_report(title, rows):

    print("\n" + "=" * 55)
    print(title.center(55))
    print("=" * 55)

    if not rows:
        print("No data available.")
        return

    for row in rows:

        for key, value in row.items():

            label = key.replace("_", " ").title()

            if value is None:
                value = "N/A"

            print(f"{label}: {value}")

        print("-" * 55)


# --------------------------------------------------
# 1. OVERALL DASHBOARD
# --------------------------------------------------

def overall_dashboard():

    query = """
        SELECT
            COUNT(*) AS total_tickets,

            SUM(
                CASE
                    WHEN status IN (
                        'NEW', 'OPEN', 'IN_PROGRESS',
                        'PENDING', 'ESCALATED'
                    )
                    THEN 1 ELSE 0
                END
            ) AS active_tickets,

            SUM(
                CASE WHEN status = 'RESOLVED'
                THEN 1 ELSE 0 END
            ) AS resolved_tickets,

            SUM(
                CASE WHEN status = 'CLOSED'
                THEN 1 ELSE 0 END
            ) AS closed_tickets,

            SUM(
                CASE WHEN priority_level = 'CRITICAL'
                THEN 1 ELSE 0 END
            ) AS critical_tickets,

            SUM(
                CASE
                    WHEN due_at < NOW()
                     AND status NOT IN ('RESOLVED', 'CLOSED')
                    THEN 1 ELSE 0
                END
            ) AS overdue_tickets

        FROM tickets
    """

    result = fetch_one(query)

    display_report("OVERALL HELP DESK DASHBOARD", [result])


# --------------------------------------------------
# 2. STATUS DISTRIBUTION
# --------------------------------------------------

def status_distribution():

    query = """
        SELECT
            status,
            COUNT(*) AS total_tickets

        FROM tickets

        GROUP BY status

        ORDER BY total_tickets DESC
    """

    results = fetch_all(query)

    display_report("TICKET STATUS DISTRIBUTION", results)


# --------------------------------------------------
# 3. PRIORITY DISTRIBUTION
# --------------------------------------------------

def priority_distribution():

    query = """
        SELECT
            priority_level,
            COUNT(*) AS total_tickets

        FROM tickets

        GROUP BY priority_level

        ORDER BY
            CASE priority_level
                WHEN 'CRITICAL' THEN 1
                WHEN 'HIGH' THEN 2
                WHEN 'MEDIUM' THEN 3
                WHEN 'LOW' THEN 4
            END
    """

    results = fetch_all(query)

    display_report("TICKET PRIORITY DISTRIBUTION", results)


# --------------------------------------------------
# 4. CATEGORY ANALYSIS
# --------------------------------------------------

def category_analysis():

    query = """
        SELECT
            category,
            COUNT(*) AS total_tickets,

            SUM(
                CASE
                    WHEN status IN (
                        'NEW', 'OPEN', 'IN_PROGRESS',
                        'PENDING', 'ESCALATED'
                    )
                    THEN 1 ELSE 0
                END
            ) AS active_tickets,

            SUM(
                CASE
                    WHEN status IN ('RESOLVED', 'CLOSED')
                    THEN 1 ELSE 0
                END
            ) AS completed_tickets

        FROM tickets

        GROUP BY category

        ORDER BY total_tickets DESC
    """

    results = fetch_all(query)

    display_report("CATEGORY-WISE TICKET ANALYSIS", results)


# --------------------------------------------------
# 5. AGENT PERFORMANCE
# --------------------------------------------------

def agent_performance():

    query = """
        SELECT
            a.agent_id,
            a.agent_name,

            COUNT(t.ticket_id) AS total_assigned,

            SUM(
                CASE
                    WHEN t.status IN (
                        'NEW', 'OPEN', 'IN_PROGRESS',
                        'PENDING', 'ESCALATED'
                    )
                    THEN 1 ELSE 0
                END
            ) AS active_tickets,

            SUM(
                CASE
                    WHEN t.status IN ('RESOLVED', 'CLOSED')
                    THEN 1 ELSE 0
                END
            ) AS completed_tickets,

            ROUND(
                AVG(
                    CASE
                        WHEN t.resolved_at IS NOT NULL
                        THEN TIMESTAMPDIFF(
                            MINUTE,
                            t.created_at,
                            t.resolved_at
                        ) / 60.0
                    END
                ),
                2
            ) AS avg_resolution_hours

        FROM agents a

        LEFT JOIN tickets t
            ON a.agent_id = t.assigned_agent_id

        GROUP BY
            a.agent_id,
            a.agent_name

        ORDER BY completed_tickets DESC
    """

    results = fetch_all(query)

    display_report("AGENT PERFORMANCE REPORT", results)


# --------------------------------------------------
# 6. RESOLUTION TIME ANALYSIS
# --------------------------------------------------

def resolution_time_analysis():

    query = """
        SELECT

            COUNT(*) AS total_resolved,

            ROUND(
                AVG(
                    TIMESTAMPDIFF(
                        MINUTE,
                        created_at,
                        resolved_at
                    ) / 60.0
                ),
                2
            ) AS average_resolution_hours,

            ROUND(
                MIN(
                    TIMESTAMPDIFF(
                        MINUTE,
                        created_at,
                        resolved_at
                    ) / 60.0
                ),
                2
            ) AS fastest_resolution_hours,

            ROUND(
                MAX(
                    TIMESTAMPDIFF(
                        MINUTE,
                        created_at,
                        resolved_at
                    ) / 60.0
                ),
                2
            ) AS slowest_resolution_hours

        FROM tickets

        WHERE resolved_at IS NOT NULL
    """

    result = fetch_one(query)

    display_report("RESOLUTION TIME ANALYSIS", [result])


# --------------------------------------------------
# 7. SLA ANALYSIS
# --------------------------------------------------

def sla_analysis():

    query = """
        SELECT

            COUNT(*) AS resolved_with_sla,

            SUM(
                CASE
                    WHEN resolved_at <= due_at
                    THEN 1 ELSE 0
                END
            ) AS resolved_within_sla,

            SUM(
                CASE
                    WHEN resolved_at > due_at
                    THEN 1 ELSE 0
                END
            ) AS resolved_after_sla,

            ROUND(
                100.0 * SUM(
                    CASE
                        WHEN resolved_at <= due_at
                        THEN 1 ELSE 0
                    END
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS sla_compliance_percentage

        FROM tickets

        WHERE resolved_at IS NOT NULL
          AND due_at IS NOT NULL
    """

    result = fetch_one(query)

    display_report("SLA COMPLIANCE REPORT", [result])

    # Show tickets that are currently overdue
    overdue_query = """
        SELECT
            ticket_id,
            subject,
            priority_level,
            status,
            due_at

        FROM tickets

        WHERE due_at < NOW()
          AND status NOT IN ('RESOLVED', 'CLOSED')

        ORDER BY due_at ASC
    """

    overdue_tickets = fetch_all(overdue_query)

    display_report("CURRENTLY OVERDUE TICKETS", overdue_tickets)


# --------------------------------------------------
# 8. DAILY TICKET TRENDS
# --------------------------------------------------

def ticket_trends():

    query = """
        SELECT
            DATE(created_at) AS ticket_date,
            COUNT(*) AS tickets_created

        FROM tickets

        WHERE created_at >=
            DATE_SUB(CURDATE(), INTERVAL 6 DAY)

        GROUP BY DATE(created_at)

        ORDER BY ticket_date ASC
    """

    results = fetch_all(query)

    display_report("DAILY TICKET TRENDS - LAST 7 DAYS", results)


# --------------------------------------------------
# 9. RUN ALL REPORTS
# --------------------------------------------------

def run_all_reports():

    print("\nGenerating all helpdesk reports...")

    reports = [
        overall_dashboard,
        status_distribution,
        priority_distribution,
        category_analysis,
        agent_performance,
        resolution_time_analysis,
        sla_analysis,
        ticket_trends
    ]

    for report in reports:

        try:
            report()

        except Exception as error:
            print("\nCould not generate report.")
            print("Error:", error)

    print("\nAll reports processed.")
