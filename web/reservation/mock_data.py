from dinner.mock_data import dinners
from django.contrib.auth import get_user_model
import uuid

# Fetch three mock users from your database
User = get_user_model()
mock_users = User.objects.all()[:3]  # Adjust this query if necessary

reservations = [
    {
        "id": str(uuid.uuid4()),
        "guest_id": mock_users[0].id,
        "dinner_id": dinners[0].id,
        "message_guest": "Looking forward to the dinner!",
        "message_host": "Welcome!",
        "amount_guests": 2,
        "date": "2024-12-20",  # Friday (matches the schedule weekday: 5)
        "from_hour": "18:00:00",  # Matches schedule time range
        "to_hour": "21:00:00",  # Matches schedule time range
        "net_price": 100,
        "tips": 10,
        "nomad_fee": 5,
        "vat": 15,
        "confirmation_status": 0,
        "paid": True,
        "payment_method": 0,
    },
    {
        "guest_id": mock_users[1].id,
        "dinner_id": dinners[0].id,
        "message_guest": "Excited about this event.",
        "message_host": "Happy to have you!",
        "amount_guests": 1,
        "date": "2024-12-20",  # Friday (matches the schedule weekday: 5)
        "from_hour": "18:00:00",  # Matches schedule time range
        "to_hour": "21:00:00",  # Matches schedule time range
        "net_price": 80,
        "tips": 5,
        "nomad_fee": 3,
        "vat": 10,
        "confirmation_status": 1,
        "paid": False,
        "payment_method": 2,
    },
    {
        "id": str(uuid.uuid4()),
        "guest_id": mock_users[2].id,
        "dinner_id": dinners[1].id,
        "message_guest": "Can't wait to join.",
        "message_host": "Great to see you!",
        "amount_guests": 3,
        "date": "2024-12-21",  # Saturday (matches the schedule weekday: 6)
        "from_hour": "19:00:00",  # Matches schedule time range
        "to_hour": "23:00:00",  # Matches schedule time range
        "net_price": 120,
        "tips": 20,
        "nomad_fee": 7,
        "vat": 18,
        "confirmation_status": 0,
        "paid": True,
        "payment_method": 1,
    },
]