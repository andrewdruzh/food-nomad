# main/i18n/utils.py
from bs4 import BeautifulSoup
from django.conf import settings
from django.utils import translation
import logging
import re
import requests
import nltk

logger = logging.getLogger(__name__)

# ---------- Translator interfaces ----------

class TranslatorService:
    def translate(self, text, target_lang, **kwargs):
        raise NotImplementedError

    def detect_language(self, text):
        raise NotImplementedError

class DeepLTranslator(TranslatorService):
    def __init__(self, api_key):
        try:
            import deepl  # lazy import
        except Exception:  # pragma: no cover
            deepl = None
        self.translator = None
        if api_key and deepl:
            self.translator = deepl.Translator(api_key)

    def translate(self, text, target_lang, **kwargs):
        if not self.translator or not _is_str_nonempty(text):
            return ""
        try:
            if target_lang.lower() == "de":
                result = self.translator.translate_text(text, target_lang=target_lang.upper(), formality="less")
            else:
                result = self.translator.translate_text(text, target_lang=target_lang.upper())
            return getattr(result, "text", "")
        except Exception as e:
            logger.error(f"DeepL translation error: {e}")
            return ""

    def detect_language(self, text):
        # Not available via standard DeepL API keys
        raise NotImplementedError("Language detection is not supported by DeepLTranslator. Use a different service.")


class LibreTranslateService(TranslatorService):
    def __init__(self, api_url=None):
        self.api_url = (api_url or getattr(settings, 'LIBRETRANSLATE_API_URL', "https://libretranslate:5000")).rstrip("/")

    def translate(self, text, target_lang, source_lang='en', **kwargs):
        if not _is_str_nonempty(text):
            return ""
        data = {
            'q': text,
            'source': _normalize_language_code(source_lang),
            'target': _normalize_language_code(target_lang),
            'format': 'text',
        }
        try:
            response = requests.post(f"{self.api_url}/translate", data=data, timeout=10)
            response.raise_for_status()
            return response.json().get('translatedText', '')
        except Exception as e:
            logger.error(f"LibreTranslate API error: {e}")
            return ""

    def detect_language(self, text):
        """
        Detect the language of the given text using LibreTranslate API.
        Returns a 2-letter language code (e.g., 'en', 'de').
        """
        if not _is_str_nonempty(text):
            return None
        try:
            response = requests.post(
                f"{self.api_url}/detect",
                data={"q": text[:400]},
                timeout=10
            )
            response.raise_for_status()
            results = response.json()
            if results and isinstance(results, list):
                return (results[0].get("language") or None)
        except Exception as e:
            logger.error(f"LibreTranslate detection error: {e}")
        return None

# ---------- Service selection ----------

DEEPL_API_KEY = getattr(settings, "DEEPL_API_KEY", None)
DEEPL_TRANSLATOR = DeepLTranslator(DEEPL_API_KEY) if DEEPL_API_KEY else None
LIBRE_TRANSLATOR = LibreTranslateService(getattr(settings, "LIBRETRANSLATE_API_URL", "https://libretranslate.com"))

LANG_CODES_2 = {str(code).split("-")[0][:2] for code, _ in getattr(settings, "LANGUAGES", [("en", "English")])}

TRANSLATION_SERVICES = {
    "deepl": DEEPL_TRANSLATOR,
    "libre": LIBRE_TRANSLATOR,
}

def get_translator_service(model_name=None, translator_service=None, default="libre"):
    """
    Returns the preferred TranslatorService instance for the given model or explicit name.
    Falls back to an available service if the preferred one is not configured.
    """
    if translator_service is not None:
        svc = TRANSLATION_SERVICES.get(translator_service)
        if svc:
            return svc

    svc_by_model = getattr(settings, 'TRANSLATOR_SERVICE', None)
    if svc_by_model and model_name:
        for ts, lst_models in svc_by_model.items():
            if model_name in lst_models and TRANSLATION_SERVICES.get(ts):
                return TRANSLATION_SERVICES[ts]

    # choose default or first available
    svc = TRANSLATION_SERVICES.get(default)
    if svc:
        return svc
    # last resort: any configured service
    for svc in TRANSLATION_SERVICES.values():
        if svc:
            return svc
    return None

# ---------- Field helpers ----------

def get_translated_field(obj, field, lang):
    return getattr(obj, f"{field}_{_normalize_language_code(lang)}", None)

def set_translated_field(obj, field, lang, value):
    setattr(obj, f"{field}_{_normalize_language_code(lang)}", value)

def needs_translation(obj, field, lang, base_lang):
    orig_value = get_translated_field(obj, field, base_lang)
    trans_value = get_translated_field(obj, field, lang)
    return _is_str_nonempty(orig_value) and (not _is_str_nonempty(trans_value))

# ---------- HTML-aware translation ----------

def translate_html(html, target_lang, source_lang="en", translate_func=None):
    """
    Translate only visible text in HTML, preserving structure.
    Skips script/style/noscript/code/pre/textarea/svg/math.
    """
    soup = BeautifulSoup(html, "html.parser")
    skip_names = {"script", "style", "noscript", "code", "pre", "textarea", "svg", "math"}

    def visit(node):
        if getattr(node, "name", None) in skip_names:
            return
        # Text node:
        if node.name is None and node.string and node.string.strip():
            translated = translate_func(node.string, target_lang, source_lang)
            node.replace_with(translated)
            return
        # Element node
        if hasattr(node, "contents"):
            for child in list(node.contents):
                visit(child)

    visit(soup)
    return str(soup)

# ---------- Chunking + tokenization ----------

def _ensure_punkt():
    try:
        nltk.data.find('tokenizers/punkt')
        return True
    except LookupError:
        try:
            nltk.download('punkt', quiet=True)
            nltk.data.find('tokenizers/punkt')
            return True
        except Exception:
            return False

def _fallback_sentence_split(s: str):
    # Light tokenizer: split on .?! while keeping basic spacing
    parts = re.split(r'(?<=[\.\!\?])\s+', s.strip())
    return [p for p in parts if p]

def chunk_sentences(sentences, max_chars=5000):
    batch, length = [], 0
    for sent in sentences:
        add_len = len(sent) + 1
        if length + add_len > max_chars and batch:
            yield ' '.join(batch)
            batch, length = [], 0
        batch.append(sent)
        length += add_len
    if batch:
        yield ' '.join(batch)

def _chunked_translate(text, service, target_lang, source_lang="en", max_chars=1500):
    """
    Helper for splitting text into manageable chunks, translating, and joining.
    """
    if not _is_str_nonempty(text):
        return ""
    try:
        if _ensure_punkt():
            from nltk.tokenize import sent_tokenize
            sentences = sent_tokenize(text)
        else:
            sentences = _fallback_sentence_split(text)
    except Exception:
        sentences = _fallback_sentence_split(text)

    tokenized_translation = []
    for chunk in chunk_sentences(sentences, max_chars=max_chars):
        try:
            tokenized_translation.append(
                service.translate(chunk, target_lang, source_lang=source_lang) or ""
            )
        except Exception as e:
            logger.error(f"Translate chunk failed: {e}")
            tokenized_translation.append("")
    translated_text = ' '.join([t for t in tokenized_translation if t is not None])
    return translated_text.strip()

# ---------- Public API ----------

def translate_text(text, target_lang=None, model_name=None, source_lang=None):
    """
    Translates the given text (plain or HTML) to the target language using the preferred translation service.
    Automatically preserves HTML tags and only translates visible text.
    """
    assert isinstance(target_lang, str), "Target language must be a string."
    assert isinstance(text, str), "Text to translate must be a string."

    target_lang = _normalize_language_code(target_lang)
    if source_lang is None:
        source_lang = get_language_from_text(text)
    source_lang = _normalize_language_code(source_lang)

    service = get_translator_service(model_name)
    if not service:
        logger.warning("No translator service configured.")
        return ""
    if not _is_str_nonempty(text):
        return ""

    if _looks_like_html(text):
        return translate_html(
            text,
            target_lang,
            source_lang=source_lang,
            translate_func=lambda chunk, tgt, src: _chunked_translate(chunk, service, tgt, src)
        )
    else:
        # Translate as plain text
        return _chunked_translate(text, service, target_lang, source_lang)

def get_language_from_text(text, default_language=None):
    """
    Detects the language of the text using LibreTranslate (or other configured service).
    Returns a 2-letter language code, falling back to project default on failure.
    """
    fallback = _normalize_language_code(default_language or getattr(settings, 'MODELTRANSLATION_DEFAULT_LANGUAGE', getattr(settings, 'LANGUAGE_CODE', 'en')))
    service = get_translator_service(translator_service='libre')
    lang = None
    try:
        lang = service.detect_language(text) if service else None
    except Exception as e:
        logger.warning(f"Language detection error: {e}")

    lang = _normalize_language_code(lang) if lang else fallback
    if lang not in LANG_CODES_2:
        # if your project LANGUAGES doesn't include this, fallback
        return fallback
    return lang

def make_translated_forms(language, *form_defs):
    """Create form instances with translation override."""
    with translation.override(language):
        forms = [form() for form in form_defs]
        return forms[0] if len(forms) == 1 else [form() for form in form_defs]

# ---------- Helpers ----------

def _looks_like_html(s: str) -> bool:
    return bool(s) and ("<" in s and ">" in s)

def _normalize_language_code(code: str) -> str:
    if not code:
        return "en"
    return str(code).split("-")[0][:2]

def _is_str_nonempty(val) -> bool:
    """
    Checks if is String and if empty string
    returns: bool
    """
    return isinstance(val, str) and val.strip() != ""

def _project_lang_codes() -> list[str]:
    # Prefer MODELTRANSLATION_LANGUAGES if present; else fallback to LANGUAGES
    langs = getattr(settings, "MODELTRANSLATION_LANGUAGES", None)
    if langs:
        return [_normalize_language_code(l) for l in langs]
    return [_normalize_language_code(code) for code, _ in getattr(settings, "LANGUAGES", [("en", "English")])]
