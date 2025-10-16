from django.contrib import admin

from menus import models


# Menu Admin Panel
admin.site.register(models.Menu,)
admin.site.register(models.MenuPicture,)
admin.site.register(models.MenuItem,)
