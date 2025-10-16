from django.contrib import admin

from rating_system.models import ReviewAttribute, Review, NumericRating, TextualFeedback, AverageRating


@admin.register(ReviewAttribute)
class ReviewAttributeAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'description', 'content_type', 'is_textual',]
    search_fields = ['name', 'content_type', 'is_textual']

    list_filter = (
        'is_textual',
        'content_type',
        'is_host',
    )


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['id', 'reviewer', 'content_object']
    search_fields = ['id', 'reviewer', 'content_object']

    list_filter = (
        "reviewer",
        "content_type",
    )

    list_editable = (
    )

    prepopulated_fields = {
    }

    save_on_top = False


@admin.register(NumericRating)
class NumericRatingAdmin(admin.ModelAdmin):
    list_display = ['id', 'attribute', 'review_rating', 'review']
    search_fields = ['id', 'attribute', 'review_rating', 'review']

    list_filter = (
        "review",
        "attribute",
    )


@admin.register(TextualFeedback)
class TextualFeedbackAdmin(admin.ModelAdmin):
    list_display = ['id', 'attribute', 'review']
    search_fields = ['id', 'attribute', 'review']

    list_filter = (
        "review",
        "attribute",
    )


@admin.register(AverageRating)
class AverageRatingAdmin(admin.ModelAdmin):
    list_display = ['id', 'content_type', 'content_object', 'reviewed_attribute', 'review_count', 'review_sum']
    search_fields = ['id', 'content_type', 'content_object', 'reviewed_attribute', 'review_count', 'review_sum']

    list_filter = (
        "content_type",
        "reviewed_attribute",
    )
