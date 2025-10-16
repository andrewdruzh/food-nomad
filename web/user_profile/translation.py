from modeltranslation.translator import translator, TranslationOptions
from .models import UserProfile

class UserProfileTranslationOptions(TranslationOptions):
    fields = ('description',)

translator.register(UserProfile, UserProfileTranslationOptions)
