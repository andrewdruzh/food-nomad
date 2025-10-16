import logging

from django.db import models
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


from main.models.UUIDBaseModel import UUIDBaseModel
from rating_system.managers.average_rating import AverageRatingManager
from rating_system.managers.reviews import ReviewManager

logger = logging.getLogger(__name__)


class Review(UUIDBaseModel):
    # Defines the model, which is being rated (i.e. User, Menu, Dinner, Course)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.UUIDField()
    content_object = GenericForeignKey('content_type', 'object_id')

    # Defines the specific object to be reviewed (i.e. a 'Menu' or 'Dinner' instance, Dinner, etc.). Unique constraint validation is on this model field.
    reviewed_content_type = models.ForeignKey(ContentType, related_name='reviewed_content_type', on_delete=models.CASCADE, null=False, blank=False)
    reviewed_object_id = models.UUIDField(null=False, blank=False)
    reviewed_object = GenericForeignKey('reviewed_content_type', 'reviewed_object_id')

    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, related_name='reviews', null=True)
    ip = models.GenericIPAddressField(blank=True, null=True)

    # Timestamp fields
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ReviewManager()

    class Meta:
        ordering = ("-created_at",)

        constraints = [
            models.UniqueConstraint(fields=['reviewed_content_type', 'reviewed_object_id', 'content_type', 'object_id'],
                                    name='unique_review')
        ]

    def __str__(self):
        return f"{self.created_at}_{self.reviewer} - {self.content_type}: {self.content_object}"

    @property
    def editable(self):
        return False  # Prevents editing of reviews

    @property
    def user_name(self):
        """
        renamed from name to user_name

        Returns the users full name.
        """
        if self.user is not None:
            return self.user.full_name
        else:
            return None

    @property
    def get_average_rating(self):
        return AverageRating.objects.filter(
            content_type=self.content_type,
            object_id=self.object_id
        )


class ReviewAttribute(UUIDBaseModel):
    """
    Table with attributes, which can be rated or textual
    """
    class UserRole(models.IntegerChoices):
        GUEST = 0, _('guest')
        HOST = 1, _('host')

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_textual = models.BooleanField(default=False, help_text=_("True if the attribute is for textual feedback."))
    is_host = models.BooleanField(default=False, help_text=_("Rated user is host."))
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)

    def __str__(self):
        return self.name

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['name', 'content_type'], name='unique_review_attribute')
        ]


class TextualFeedback(UUIDBaseModel):
    review = models.ForeignKey(Review, related_name='textual_feedbacks', on_delete=models.CASCADE)
    attribute = models.ForeignKey(ReviewAttribute, limit_choices_to={'is_textual': True}, on_delete=models.CASCADE, blank=True, null=True)
    review_text = models.TextField(null=True, blank=True, verbose_name="review", help_text=_("Text of the review"))

    def __str__(self):
        return f"{self.review}_{self.attribute}"


class NumericRating(UUIDBaseModel):
    review = models.ForeignKey(Review, related_name='numeric_ratings', on_delete=models.CASCADE)
    attribute = models.ForeignKey(ReviewAttribute, limit_choices_to={'is_textual': False}, on_delete=models.CASCADE)
    review_rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], verbose_name="rating", help_text=_("Rating score from 1.0 to 5.0"))

    def __str__(self):
        return f"{self.review}_{self.attribute}"


class AverageRating(UUIDBaseModel):
    """
    Stores the sum and count of all reviews according to the reviewed model.
    This makes calculation of Avg rating simpler.
    """
    # model, which is being rated (i.e. User, Menu, Dinner, Course)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, verbose_name="Reviewed Content Type")
    object_id = models.UUIDField(verbose_name="Reviewed Object ID")
    content_object = GenericForeignKey('content_type', 'object_id')

    reviewed_attribute = models.ForeignKey(ReviewAttribute, on_delete=models.SET_NULL, null=True)

    review_count = models.PositiveBigIntegerField(
        validators=[MinValueValidator(0)],
    )
    review_sum = models.PositiveBigIntegerField(
        validators=[MinValueValidator(0)],
    )

    objects = AverageRatingManager()

    def __str__(self):
        return f"{self.content_type}_{self.reviewed_attribute}"

    @property
    def avg_rating(self):
        # todo: is this even in use?
        if self.review_count == 0:
            return 0
        return self.review_sum / self.review_count

    @property
    def get_avg_rating_for_content_type(self):
        logger.debug("get_avg_rating_for_content_type -> working")
        avg_rating = self.objects.get_by_reviewed_content_type(content_type=self.content_type,
                                                               object_id=self.object_id)
        logger.debug(f"ct average: {avg_rating}")
        return avg_rating

    def get_by_reviewed_content_type(self, content_type, object_id):
        reviewed_object = self.filter(content_type=content_type, object_id=object_id).first()
        if reviewed_object and hasattr(reviewed_object, 'review_count') and hasattr(reviewed_object, 'review_sum'):
            return reviewed_object.review_sum / reviewed_object.review_count
        else:
            raise AttributeError(_("ContentType is missing 'review_sum' and 'review_count' attributes"))
