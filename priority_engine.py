
from datetime import datetime, timedelta


# SLA duration in hours for each priority
SLA_POLICIES = {
    "CRITICAL": 1,
    "HIGH": 4,
    "MEDIUM": 24,
    "LOW": 72
}


# Keywords that indicate important issues
KEYWORD_WEIGHTS = {
    "security breach": 30,
    "data leak": 30,
    "system down": 30,
    "complete outage": 30,

    "payment failure": 20,
    "service unavailable": 20,
    "account hacked": 20,
    "unable to login": 20,

    "error": 10,
    "failed": 10,
    "not working": 10,
    "issue": 5
}


def calculate_priority_details(impact, urgency, subject, description):
    """
    Calculate ticket priority using:
    1. Impact
    2. Urgency
    3. Important keywords
    """

    score = impact * urgency * 10

    text = f"{subject} {description}".lower()

    matched_keywords = []

    for keyword, weight in KEYWORD_WEIGHTS.items():
        if keyword in text:
            score += weight
            matched_keywords.append(keyword)

    if score >= 90:
        priority = "CRITICAL"
    elif score >= 60:
        priority = "HIGH"
    elif score >= 30:
        priority = "MEDIUM"
    else:
        priority = "LOW"

    return score, priority, matched_keywords


def calculate_sla_deadline(priority):
    """
    Calculate the ticket's deadline using its priority.
    """

    hours = SLA_POLICIES[priority]

    due_at = datetime.now() + timedelta(hours=hours)

    return due_at


def calculate_sla_boost(due_at):
    """
    Give additional queue weight to tickets
    approaching or exceeding their SLA deadline.
    """

    now = datetime.now()

    remaining = (due_at - now).total_seconds() / 3600

    if remaining <= 0:
        return 50       # Already overdue
    elif remaining <= 1:
        return 40
    elif remaining <= 4:
        return 25
    elif remaining <= 24:
        return 10
    else:
        return 0
