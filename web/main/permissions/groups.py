groups = [
    "User.Guest",
    "User.Host",
    "User.Host.SuperChef"
    "User.Host.VerifiedHost",
    "Team.Moderator",
    "Team.Admin",
    "Team.Staff",
    "External.ChefPartner",
]

permissions = {
    "dinner.Dinner":
        ["can_view_dinner",
         "can_book_dinner",
         "can_edit_own_dinner",
         "can_delete_own_dinner"
         ],
    "reservation.Reservations":
        ["can_edit_own_reservation",
         "can_delete_own_reservation",
         ]
}

group_permissions = {
            "Guest": ["can_view_dinner", "can_book_dinner"] + permissions.get("reservation.Reservations"),
            "Host": permissions.get("dinner.Dinner") + permissions.get("reservation.Reservations"),
            "Admin": ["__all__"],
        }
