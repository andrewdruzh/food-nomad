from modeltranslation.translator import translator, TranslationOptions
from .models import Dinner

class DinnerTranslationOptions(TranslationOptions):
    fields = tuple([field for field in Dinner.__translatable_fields__])

translator.register(Dinner, DinnerTranslationOptions)
