from django.db import models
from django.contrib.auth import get_user_model
from django.conf import settings
from main.models import UUIDBaseModel

User = get_user_model()

class AbstractForkableModel(UUIDBaseModel):
    template = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='forks'
    )
    is_template = models.BooleanField(default=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    public = models.BooleanField(default=False)
    attribution_text = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.template and not self.attribution_text:
            self.attribution_text = f"Based on {self.template}"
        super().save(*args, **kwargs)

    def fork(self, user):
        # Creates a forked copy for a given user (ownership transferred)
        clone = copy.copy(self)
        clone.pk = None
        clone.owner = user
        clone.template = self
        clone.is_template = False
        clone.public = False
        clone.attribution_text = f"Based on {self}"
        clone.save()
        return clone

class PictureAttachableModel(models.Model):
    # Example: Attach any number of pictures
    # You can use a generic relation or explicit FKs as needed
    class Meta:
        abstract = True

class Menu(AbstractForkableModel, PictureAttachableModel):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default='')
    # ... other menu fields ...

class MenuPicture(models.Model):
    menu = models.ForeignKey(Menu, on_delete=models.CASCADE, related_name="pictures")
    image = models.ImageField(upload_to="menu_pics/")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    # ... other fields ...
