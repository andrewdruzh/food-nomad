from unittest.mock import patch
from dinner.models import Dinner
from .test_base import BaseTestCase  # adjust the import path if needed
import logging


logger = logging.getLogger(__name__)


class TestDinnerTranslationSignal(BaseTestCase):

    @patch("main.i18n.utils.LIBRE_TRANSLATOR.translate")
    def test_translation_on_language_change_to_english(self, mock_libre_translate):
        """
        Update the dinner to English, ensure detection, language change, and translation fire.
        """
        dinner = self.dinner  # from BaseTestCase

        # Setup the translator mock
        mock_libre_translate.return_value = "en"
        mock_libre_translate.side_effect = lambda text, lang, **kwargs: f"{text} [{lang}]"

        # Capture original language
        original_language = dinner.language

        # Update to English content
        dinner.name = "Real German Bratwurst at Max's!"
        dinner.description = "Only the best German sausages on my grill!"
        dinner.save()
        dinner.refresh_from_db()

        # Assert the language actually changed
        self.assertNotEqual(dinner.language, original_language)
        self.assertEqual(dinner.language, "en")

        # name_en/description_en: original (now English) content
        # name_en/description_en: should be present (not empty/None)
        self.assertTrue(dinner.name_en)
        self.assertTrue(dinner.description_en)
        # name_de/description_de: should also be present (not empty/None)
        self.assertTrue(dinner.name_de)
        self.assertTrue(dinner.description_de)

        # name_de/description_de: translated (mocked)
        self.assertIn("bratwurst", dinner.name_de.lower())
        self.assertIn("saussage", dinner.name_en.lower())
        logger.info(f"test_translation_on_language_change_to_english --> SUCCESS")

    @patch("main.i18n.utils.LIBRE_TRANSLATOR.translate")
    def test_no_detection_on_save_without_change(self, mock_libre_translate):
        """
        Saving without changing the main fields should not re-run detection/translation.
        """
        dinner = self.dinner
        mock_libre_translate.reset_mock()

        dinner.save()  # Save without changing
        mock_libre_translate.assert_not_called()

    @patch("main.i18n.utils.LIBRE_TRANSLATOR.translate")
    def test_translation_on_dinner_change_to_german(self, mock_libre_translate):
        """Change dinner to German content, verify signal and translation."""
        dinner = self.dinner

        mock_libre_translate.return_value = "de"
        mock_libre_translate.side_effect = lambda text, lang, **kwargs: f"{text} [{lang}]"

        # Update to German content
        dinner.name = "Echte Bratwurst bei Max!"
        dinner.description = "Nur die beste, deutsche Wurst kommt bei mir auf den Grill!"
        dinner.save()
        dinner.refresh_from_db()

        self.assertEqual(dinner.language, "de")
        self.assertEqual(dinner.name_de, "Echte Bratwurst bei Max!")
        self.assertEqual(dinner.description_de, "Nur die beste, deutsche Wurst kommt bei mir auf den Grill!")
        self.assertIn("[en]", dinner.name_en)
        self.assertIn("[en]", dinner.description_en)

    @patch("main.i18n.utils.LIBRE_TRANSLATOR.translate")
    def test_signal_ignores_non_translatable_models(self, mock_libre_translate):
        """If a model lacks __translatable_fields__, signal should do nothing."""
        from main.i18n.signals import auto_translate_instance

        class Dummy:
            pass
        dummy = Dummy()
        dummy._state = type("obj", (), {"adding": True})()

        auto_translate_instance(Dinner, dummy)
        mock_libre_translate.assert_not_called()
        mock_libre_translate.assert_not_called()