def generate_response(ticket_id: str, ticket_text: str, cluster_id: int) -> str:
    """
    Generates a response message depending on cluster type.
    """

    if cluster_id == -1:
        return (
            f"Dear Customer,\n\n"
            f"Thank you for contacting us. Your ticket (ID: {ticket_id}) "
            f"has been received and is being reviewed by our support team.\n\n"
            f"Regards,\nCustomer Care"
        )

    return (
        f"Dear Customer,\n\n"
        f"Your ticket (ID: {ticket_id}) is part of a known issue affecting "
        f"multiple users. Our technical team is working on resolving it.\n\n"
        f"We will update you once the issue is fixed.\n\n"
        f"Regards,\nCustomer Care"
    )