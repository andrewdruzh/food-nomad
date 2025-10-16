from django.contrib.auth import get_user_model
import uuid

User = get_user_model()
mock_users = User.objects.all()[:3]  # Adjust this query if necessary

dinners = [
    {
        "id": str(uuid.uuid4()),
        "host_id": mock_users[0].id,
        "name": "Italian Feast Night",
        "slug": "italian-feast-night",
        "dining_venue_id": 1,  # Replace with an actual dining venue ID
        "status": 1,  # Assume 1 = Online
        "complete": True,
        "description": "A delightful evening with authentic Italian cuisine.",
        "prep_time": 6,  # 6 hours preparation
    },
    {
        "id": str(uuid.uuid4()),
        "host_id": mock_users[1].id,
        "name": "Sushi and Sake Night",
        "slug": "sushi-and-sake-night",
        "dining_venue_id": 2,  # Replace with an actual dining venue ID
        "status": 0,  # Assume 0 = Offline
        "complete": False,
        "description": "Enjoy fresh sushi and a variety of sake selections.",
        "prep_time": 12,  # 12 hours preparation
    },
    {
        "id": str(uuid.uuid4()),
        "host_id": mock_users[2].id,
        "name": "BBQ Extravaganza",
        "slug": "bbq-extravaganza",
        "dining_venue_id": 3,  # Replace with an actual dining venue ID
        "status": 1,  # Assume 1 = Online
        "complete": True,
        "description": "An outdoor BBQ with smoked meats and refreshing sides.",
        "prep_time": 24,  # 1-day preparation
    },
]

dinner_schedules = [
    {
        "id": str(uuid.uuid4()),
        "dinner_id": dinners[0]["id"],
        "weekday": 5,  # Friday
        "from_hour": "18:00:00",
        "to_hour": "21:00:00",
        "remark": "Happy hour included.",
    },
    {
        "id": str(uuid.uuid4()),
        "dinner_id": dinners[1]["id"],
        "weekday": 6,  # Saturday
        "from_hour": "19:00:00",
        "to_hour": "23:00:00",
        "remark": "Live sushi-making demonstration.",
    },
    {
        "id": str(uuid.uuid4()),
        "dinner_id": dinners[2]["id"],
        "weekday": 7,  # Sunday
        "from_hour": "17:00:00",
        "to_hour": "20:00:00",
        "remark": "Family-friendly BBQ.",
    },
]

dining_menus = [
    {
        "id": str(uuid.uuid4()),
        "dinner_id": dinners[0]["id"],
        "menu_id": 1,  # Replace with an actual Menu ID
        "price": 50,
    },
    {
        "id": str(uuid.uuid4()),
        "dinner_id": dinners[1]["id"],
        "menu_id": 2,
        "price": 75,
    },
    {
        "id": str(uuid.uuid4()),
        "dinner_id": dinners[2]["id"],
        "menu_id": 3,
        "price": 40,
    },
]

dinner_one_offs = [
    {
        "id": str(uuid.uuid4()),
        "dinner_id": dinners[0]["id"],
        "start": "2024-12-22T18:00:00",
        "duration": 180,  # 3 hours
    },
    {
        "id": str(uuid.uuid4()),
        "dinner_id": dinners[1]["id"],
        "start": "2024-12-23T19:00:00",
        "duration": 240,  # 4 hours
    },
    {
        "id": str(uuid.uuid4()),
        "dinner_id": dinners[2]["id"],
        "start": "2024-12-24T17:00:00",
        "duration": 180,  # 3 hours
    },
]

dinner_pictures = [
    {
        "id": str(uuid.uuid4()),
        "dinner_id": dinners[0]["id"],
        "header_image": True,
        "pic_orig": "img/dinner/pic1.jpg",
        "pic_1x1": "img/dinner/pic1_resized.jpg",
    },
    {
        "id": str(uuid.uuid4()),
        "dinner_id": dinners[1]["id"],
        "header_image": False,
        "pic_orig": "img/dinner/pic2.jpg",
        "pic_1x1": "img/dinner/pic2_resized.jpg",
    },
    {
        "id": str(uuid.uuid4()),
        "dinner_id": dinners[2]["id"],
        "header_image": True,
        "pic_orig": "img/dinner/pic3.jpg",
        "pic_1x1": "img/dinner/pic3_resized.jpg",
    },
]
