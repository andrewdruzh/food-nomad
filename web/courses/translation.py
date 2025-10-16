from modeltranslation.translator import translator, TranslationOptions
from .models import Course

class CourseTranslationOptions(TranslationOptions):
    fields = tuple([field for field in Course.__translatable_fields__])

translator.register(Course, CourseTranslationOptions)
