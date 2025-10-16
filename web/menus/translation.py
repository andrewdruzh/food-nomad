from modeltranslation.translator import translator, TranslationOptions
from .models import Menu, MenuItem

class MenuTranslationOptions(TranslationOptions):
    fields = tuple([field for field in Menu.__translatable_fields__])

translator.register(Menu, MenuTranslationOptions)


class MenuItemTranslationOptions(TranslationOptions):
    fields = tuple([field for field in MenuItem.__translatable_fields__])

translator.register(MenuItem, MenuItemTranslationOptions)
