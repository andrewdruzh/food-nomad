from modeltranslation.translator import translator, TranslationOptions
from .models import BlogPost

class BlogPostTranslationOptions(TranslationOptions):
    fields = tuple([field for field in BlogPost.__translatable_fields__])

translator.register(BlogPost, BlogPostTranslationOptions)
