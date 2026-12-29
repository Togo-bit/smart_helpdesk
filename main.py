from services.ticket_service import (
    create_ticket,
    view_tickets,
    search_ticket,
    filter_tickets
)

from services.priority_queue_service import (
    view_priority_queue,
    get_next_ticket,
    find_ticket_in_queue
)

from services.assignment_service import (
    assign_ticket_by_id,
    auto_assign_next_ticket,
    view_agent_workload
)

from services.lifecycle_service import (
    add_ticket_message,
    view_ticket_conversation,
    change_ticket_status,
    view_ticket_timeline
)

from services.analytics_service import (
    overall_dashboard,
    status_distribution,
    priority_distribution,
    category_analysis,
    agent_performance,
    resolution_time_analysis,
    sla_analysis,
    ticket_trends,
    run_all_reports
)


def main():

    while True:

        print("\n========== SMART HELPDESK ==========")

        print("\n--- Ticket Management ---")
        print("1. Create Ticket")
        print("2. View All Tickets")
        print("3. Search Ticket")
        print("4. Filter Tickets")

        print("\n--- Priority Processing ---")
        print("5. View Priority Queue")
        print("6. Get Next Ticket")
        print("7. Find Ticket in Queue")

        print("\n--- Agent Assignment ---")
        print("8. Automatically Assign a Ticket")
        print("9. Auto-Assign Next Priority Ticket")
        print("10. View Agent Workload")

        print("\n--- Communication & Lifecycle ---")
        print("11. Add Ticket Message")
        print("12. View Ticket Conversation")
        print("13. Change Ticket Status")
        print("14. View Ticket Activity Timeline")

        print("\n--- Analytics & Reporting ---")
        print("15. Overall Dashboard")
        print("16. Status Distribution")
        print("17. Priority Distribution")
        print("18. Category Analysis")
        print("19. Agent Performance")
        print("20. Resolution Time Analysis")
        print("21. SLA Compliance Report")
        print("22. Daily Ticket Trends")
        print("23. Generate All Reports")

        print("\n24. Exit")

        choice = input("\nEnter your choice: ")

        if choice == "1":
            create_ticket()

        elif choice == "2":
            view_tickets()

        elif choice == "3":
            search_ticket()

        elif choice == "4":
            filter_tickets()

        elif choice == "5":
            view_priority_queue()

        elif choice == "6":
            get_next_ticket()

        elif choice == "7":
            find_ticket_in_queue()

        elif choice == "8":
            assign_ticket_by_id()

        elif choice == "9":
            auto_assign_next_ticket()

        elif choice == "10":
            view_agent_workload()

        elif choice == "11":
            add_ticket_message()

        elif choice == "12":
            view_ticket_conversation()

        elif choice == "13":
            change_ticket_status()

        elif choice == "14":
            view_ticket_timeline()

        elif choice == "15":
            overall_dashboard()

        elif choice == "16":
            status_distribution()

        elif choice == "17":
            priority_distribution()

        elif choice == "18":
            category_analysis()

        elif choice == "19":
            agent_performance()

        elif choice == "20":
            resolution_time_analysis()

        elif choice == "21":
            sla_analysis()

        elif choice == "22":
            ticket_trends()

        elif choice == "23":
            run_all_reports()

        elif choice == "24":
            print("Exiting Smart Helpdesk.")
            break

        else:
            print("Invalid choice. Try again.")


if __name__ == "__main__":
    main()