import streamlit as st
import pandas as pd

from services import streamlit_service as service


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Smart Helpdesk",
    page_icon="🎫",
    layout="wide"
)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def show_error(error):
    st.error(str(error))


def format_datetime(value):
    if value is None:
        return "Not available"

    return value.strftime("%d %b %Y, %I:%M %p")


def load_ticket_options():
    tickets = service.get_tickets()

    return {
        f"#{ticket['ticket_id']} - {ticket['subject']}":
            ticket["ticket_id"]
        for ticket in tickets
    }


# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

st.sidebar.title("🎫 Smart Helpdesk")
st.sidebar.caption("Ticket Management System")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Tickets",
        "Priority Queue",
        "Agents",
        "Communication"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Python | MySQL | DSA | Streamlit")


# ==================================================
# DASHBOARD
# ==================================================

if page == "Dashboard":

    st.title("Dashboard")
    st.write("Overview of your helpdesk operations.")

    try:
        metrics = service.get_dashboard_metrics()

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Tickets",
            metrics.get("total_tickets", 0)
        )

        col2.metric(
            "Active Tickets",
            metrics.get("active_tickets", 0)
        )

        col3.metric(
            "Resolved Tickets",
            metrics.get("resolved_tickets", 0)
        )

        col4, col5, col6 = st.columns(3)

        col4.metric(
            "Closed Tickets",
            metrics.get("closed_tickets", 0)
        )

        col5.metric(
            "Critical Tickets",
            metrics.get("critical_tickets", 0)
        )

        col6.metric(
            "Overdue Tickets",
            metrics.get("overdue_tickets", 0)
        )

        st.divider()

        left, right = st.columns(2)

        with left:
            st.subheader("Tickets by Status")

            status_data = service.get_status_distribution()

            if status_data:
                status_df = pd.DataFrame(status_data)
                status_df = status_df.set_index("status")
                st.bar_chart(status_df["total"])
            else:
                st.info("No ticket data available.")

        with right:
            st.subheader("Tickets by Priority")

            priority_data = service.get_priority_distribution()

            if priority_data:
                priority_df = pd.DataFrame(priority_data)
                priority_df = priority_df.set_index("priority_level")
                st.bar_chart(priority_df["total"])
            else:
                st.info("No ticket data available.")

        st.divider()

        st.subheader("Recent Tickets")

        recent_tickets = service.get_recent_tickets()

        if recent_tickets:
            st.dataframe(
                pd.DataFrame(recent_tickets),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No tickets have been created yet.")

    except Exception as error:
        show_error(error)


# ==================================================
# TICKETS
# ==================================================

elif page == "Tickets":

    st.title("Ticket Management")
    st.write("Create, search, filter and manage support tickets.")

    create_tab, view_tab = st.tabs(
        ["Create Ticket", "View Tickets"]
    )

    # ----------------------------------------------
    # CREATE TICKET
    # ----------------------------------------------

    with create_tab:

        st.subheader("Create a New Ticket")

        try:
            requesters = service.get_requesters()

            if not requesters:
                st.warning(
                    "No requesters are available. Add a requester "
                    "to the requesters table in MySQL first."
                )
            else:

                requester_options = {
                    f"{r['name']} ({r['email']})": r["requester_id"]
                    for r in requesters
                }

                with st.form("create_ticket_form"):

                    requester_label = st.selectbox(
                        "Requester",
                        list(requester_options.keys())
                    )

                    subject = st.text_input(
                        "Ticket Subject",
                        placeholder="Example: Unable to access account"
                    )

                    description = st.text_area(
                        "Description",
                        placeholder="Describe the issue in detail..."
                    )

                    category = st.selectbox(
                        "Category",
                        [
                            "Technical",
                            "Payments",
                            "Account",
                            "General"
                        ]
                    )

                    col1, col2 = st.columns(2)

                    with col1:
                        impact = st.selectbox(
                            "Impact",
                            [1, 2, 3],
                            index=1,
                            help="1 = Low, 2 = Medium, 3 = High"
                        )

                    with col2:
                        urgency = st.selectbox(
                            "Urgency",
                            [1, 2, 3],
                            index=1,
                            help="1 = Low, 2 = Medium, 3 = High"
                        )

                    submitted = st.form_submit_button(
                        "Create Ticket",
                        use_container_width=True
                    )

                    if submitted:

                        if not subject.strip():
                            st.error("Please enter a ticket subject.")

                        elif not description.strip():
                            st.error("Please enter a ticket description.")

                        else:
                            try:
                                result = service.create_ticket_record(
                                    requester_options[requester_label],
                                    subject.strip(),
                                    description.strip(),
                                    category,
                                    impact,
                                    urgency
                                )

                                st.success(
                                    f"Ticket #{result['ticket_id']} created successfully!"
                                )

                                st.write(
                                    f"**Priority:** {result['priority']}"
                                )

                                st.write(
                                    f"**Priority Score:** {result['score']}"
                                )

                                st.write(
                                    f"**SLA Deadline:** "
                                    f"{format_datetime(result['due_at'])}"
                                )

                                if result["matched_keywords"]:
                                    st.write(
                                        "**Matched Keywords:** "
                                        + ", ".join(result["matched_keywords"])
                                    )

                                st.rerun()

                            except Exception as error:
                                show_error(error)

        except Exception as error:
            show_error(error)

    # ----------------------------------------------
    # VIEW AND FILTER TICKETS
    # ----------------------------------------------

    with view_tab:

        st.subheader("All Tickets")

        col1, col2 = st.columns(2)

        with col1:
            status_filter = st.selectbox(
                "Filter by Status",
                [
                    "ALL",
                    "NEW",
                    "OPEN",
                    "IN_PROGRESS",
                    "PENDING",
                    "ESCALATED",
                    "RESOLVED",
                    "CLOSED"
                ]
            )

        with col2:
            priority_filter = st.selectbox(
                "Filter by Priority",
                ["ALL", "CRITICAL", "HIGH", "MEDIUM", "LOW"]
            )

        search_text = st.text_input(
            "Search by Ticket ID, Subject or Requester"
        )

        try:
            tickets = service.get_tickets(
                status_filter,
                priority_filter,
                search_text.strip()
            )

            if tickets:
                st.dataframe(
                    pd.DataFrame(tickets),
                    use_container_width=True,
                    hide_index=True
                )

                st.caption(f"{len(tickets)} ticket(s) found.")

                st.divider()
                st.subheader("Update Ticket Status")

                ticket_options = load_ticket_options()

                if ticket_options:

                    selected_ticket_label = st.selectbox(
                        "Select Ticket",
                        list(ticket_options.keys()),
                        key="status_ticket"
                    )

                    selected_ticket_id = ticket_options[
                        selected_ticket_label
                    ]

                    ticket_detail = service.get_ticket_detail(
                        selected_ticket_id
                    )

                    if ticket_detail:

                        current_status = ticket_detail["status"]

                        allowed_statuses = service.VALID_TRANSITIONS.get(
                            current_status, []
                        )

                        st.write(
                            f"Current Status: **{current_status}**"
                        )

                        if allowed_statuses:

                            new_status = st.selectbox(
                                "New Status",
                                allowed_statuses
                            )

                            if st.button("Update Status"):

                                try:
                                    service.change_ticket_status_record(
                                        selected_ticket_id,
                                        new_status
                                    )

                                    st.success(
                                        "Ticket status updated successfully."
                                    )
                                    st.rerun()

                                except Exception as error:
                                    show_error(error)

                        else:
                            st.info(
                                "No further status changes are allowed."
                            )

            else:
                st.info("No tickets match your filters.")

        except Exception as error:
            show_error(error)


# ==================================================
# PRIORITY QUEUE
# ==================================================

elif page == "Priority Queue":

    st.title("Priority Queue")

    st.write(
        "Tickets are ranked using priority score, SLA urgency, "
        "deadline and creation time."
    )

    if st.button("Refresh Priority Queue"):
        st.rerun()

    try:
        queue = service.get_priority_queue()

        if queue:

            st.subheader("Unassigned Tickets")

            queue_display = []

            for index, ticket in enumerate(queue, start=1):
                queue_display.append({
                    "Queue Position": index,
                    "Ticket ID": ticket["ticket_id"],
                    "Subject": ticket["subject"],
                    "Requester": ticket["requester"],
                    "Category": ticket["category"],
                    "Priority": ticket["priority_level"],
                    "Priority Score": ticket["priority_score"],
                    "Effective Score": ticket["effective_score"],
                    "Status": ticket["status"],
                    "Due At": ticket["due_at"]
                })

            st.dataframe(
                pd.DataFrame(queue_display),
                use_container_width=True,
                hide_index=True
            )

            st.divider()

            next_ticket = queue[0]

            st.subheader("Next Ticket to Process")

            st.info(
                f"Ticket #{next_ticket['ticket_id']} — "
                f"{next_ticket['subject']}"
            )

            st.write(
                f"**Priority:** {next_ticket['priority_level']}"
            )

            st.write(
                f"**Requester:** {next_ticket['requester']}"
            )

            if st.button("Auto-Assign Next Ticket"):

                try:
                    assignment = service.assign_ticket_record(
                        next_ticket["ticket_id"]
                    )

                    st.success(
                        f"Ticket #{assignment['ticket_id']} assigned "
                        f"to {assignment['agent_name']}."
                    )

                    st.rerun()

                except Exception as error:
                    show_error(error)

            st.divider()

            st.subheader("Assign a Specific Ticket")

            ticket_options = {
                f"#{ticket['ticket_id']} - {ticket['subject']}":
                    ticket["ticket_id"]
                for ticket in queue
            }

            selected_label = st.selectbox(
                "Choose a ticket",
                list(ticket_options.keys())
            )

            if st.button("Assign Selected Ticket"):

                try:
                    assignment = service.assign_ticket_record(
                        ticket_options[selected_label]
                    )

                    st.success(
                        f"Assigned to {assignment['agent_name']}."
                    )

                    st.rerun()

                except Exception as error:
                    show_error(error)

        else:
            st.success(
                "The priority queue is empty. There are no unassigned "
                "active tickets."
            )

    except Exception as error:
        show_error(error)


# ==================================================
# AGENT MANAGEMENT
# ==================================================

elif page == "Agents":

    st.title("Agent Management")

    st.write(
        "Monitor active agents, their skills and their current workload."
    )

    try:
        agents = service.get_agent_workload()

        if agents:

            agent_df = pd.DataFrame(agents)

            st.dataframe(
                agent_df,
                use_container_width=True,
                hide_index=True
            )

            st.divider()
            st.subheader("Agent Workload")

            workload_df = agent_df[
                ["agent_name", "active_tickets"]
            ].set_index("agent_name")

            st.bar_chart(workload_df)

        else:
            st.info("No active agents found.")

    except Exception as error:
        show_error(error)


# ==================================================
# COMMUNICATION
# ==================================================

elif page == "Communication":

    st.title("Ticket Communication")

    st.write(
        "View ticket conversations and send requester or agent messages."
    )

    try:
        ticket_options = load_ticket_options()

        if not ticket_options:

            st.info("No tickets are available.")

        else:

            selected_label = st.selectbox(
                "Select a Ticket",
                list(ticket_options.keys())
            )

            ticket_id = ticket_options[selected_label]

            ticket = service.get_ticket_detail(ticket_id)

            if ticket:

                st.divider()

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Ticket ID",
                    f"#{ticket_id}"
                )

                col2.metric(
                    "Priority",
                    ticket["priority_level"]
                )

                col3.metric(
                    "Status",
                    ticket["status"]
                )

                st.write(f"**Subject:** {ticket['subject']}")
                st.write(f"**Requester:** {ticket['requester_name']}")
                st.write(f"**Assigned Agent:** {ticket['assigned_agent'] or 'Unassigned'}")

                st.divider()
                st.subheader("Conversation")

                messages = service.get_ticket_messages(ticket_id)

                if messages:

                    for message in messages:

                        sender_type = message["sender_type"]
                        sender_name = message["sender_name"]

                        with st.chat_message(
                            "user" if sender_type == "REQUESTER"
                            else "assistant" if sender_type == "AGENT"
                            else "system"
                        ):

                            st.markdown(
                                f"**{sender_name}** "
                                f"· {sender_type}"
                            )

                            st.write(message["message"])

                            st.caption(
                                format_datetime(message["created_at"])
                            )

                else:
                    st.info("No messages have been added.")

                st.divider()
                st.subheader("Send a Message")

                if ticket["status"] == "CLOSED":

                    st.warning(
                        "This ticket is closed. Messages cannot be sent."
                    )

                else:

                    sender_type = st.selectbox(
                        "Sender Type",
                        ["AGENT", "REQUESTER"]
                    )

                    if sender_type == "AGENT":
                        sender_name = ticket["assigned_agent"] or "Support Agent"
                    else:
                        sender_name = ticket["requester_name"]

                    message_text = st.text_area(
                        "Message",
                        placeholder="Type your message..."
                    )

                    if st.button("Send Message"):

                        if not message_text.strip():
                            st.error("Please enter a message.")

                        else:

                            try:
                                service.add_message_record(
                                    ticket_id,
                                    sender_type,
                                    sender_name,
                                    message_text.strip()
                                )

                                st.success("Message sent successfully.")
                                st.rerun()

                            except Exception as error:
                                show_error(error)

                st.divider()
                st.subheader("Ticket Status History")

                history = service.get_ticket_history(ticket_id)

                if history:
                    st.dataframe(
                        pd.DataFrame(history),
                        use_container_width=True,
                        hide_index=True
                    )
                else:
                    st.info("No status history available.")

    except Exception as error:
        show_error(error)
