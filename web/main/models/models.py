from django.db import models

# Proxy/dummy model to attach custom permissions without creating tables
class HostAccess(models.Model):
    class Meta:
        managed = False # does not create any database entry
        default_permissions = ()
        permissions = (
            ("host_admin_panel", "Can access host admin section"),
        )
