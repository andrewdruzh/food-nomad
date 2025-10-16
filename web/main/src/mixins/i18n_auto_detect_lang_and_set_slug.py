# main/src/mixins/i18n_auto_detect_lang_and_set_slug.py
import logging
from typing import Callable, Iterable, Optional, Tuple, Set
from django.conf import settings
from django.core.exceptions import FieldDoesNotExist, ValidationError
from django.db import IntegrityError
from django.utils.text import slugify
from django.utils import translation
from main.i18n.utils import _normalize_language_code, _is_str_nonempty, _project_lang_codes

# Use your public API from utils.py
try:
    from main.i18n.utils import translate_text, get_language_from_text
except ImportError:  # pragma: no cover
    def translate_text(text, target_lang=None, model_name=None, source_lang=None):
        return text or ""
    def get_language_from_text(text, default_language=None):
        return (default_language or "en")[:2]

logger = logging.getLogger(__name__)

try:
    from unidecode import unidecode
except ImportError:  # pragma: no cover
    def unidecode(s: str) -> str:  # type: ignore
        return s


def i18n_slugify(value: str) -> str:
    return slugify(unidecode(value or ""), allow_unicode=False)


class AutoLanguageAndSlugMixin:
    """
    Scenarios:

    1) CREATE:
       - Detect leading language from content and set `language`.
       - Assign base fields under translation.override(leading language).
       - Auto-translate ALL other languages (skip manual edits in same save).

    2) UPDATE, allow_language_change=False:
       - If a leading-source field changed -> translate ONLY that field (skip manual target edits).
       - If only target translations changed -> write ONLY those targets (no propagation).
       - Keep `language` unchanged.

    3) UPDATE, allow_language_change=True:
       - Re-detect `language`, assign bases, and full re-translate (skip manual target edits).
    """

    language_field: str = 'language'
    fields_for_language: Iterable[str] = ('description', 'name', 'content', 'title', 'subtitle')  # ordered for priority

    # Slug config
    name_field: str = 'title'
    slug_field: str = 'slug'
    slugify_func: Callable[[str], str] = staticmethod(i18n_slugify)

    # ModelTranslation config
    translatable_fields: Iterable[str] = ()  # defined on the model: __translatable_fields__ = ('title', 'subtitle', ...)

    # Opt-in flag to allow changing the leading language on update
    allow_language_change: bool = False

    # ---------------- Helpers ----------------
    @staticmethod
    def _default_language() -> str:
        return getattr(
            settings, 'MODELTRANSLATION_DEFAULT_LANGUAGE',
            getattr(settings, 'LANGUAGE_CODE', 'en')
        )[:2]


    @staticmethod
    def _translated_attr(base_field_name: str, lang: str) -> str:
        """returns the field name i.e. content_en"""
        return f"{base_field_name}_{str(lang).split('-')[0][:2]}"


    @staticmethod
    def _first_nonempty_text(instance, fields):
        """
        returns first nonempty field of an instance and its value
        """
        for field in fields:
            if hasattr(instance, field):
                field_val = getattr(instance, field, None)
                if isinstance(field_val, str) and field_val.strip():
                    return field, field_val
        return None, ''

    @staticmethod
    def _get_old_instance(instance):
        """
        returns the instance stored in the db. Used for comparison with "in memory" instance
        """
        Model = type(instance)
        if getattr(instance, "pk", None) is None:
            return None
        try:
            return Model._default_manager.get(pk=instance.pk)
        except Model.DoesNotExist:
            return None

    # --------- Determine the leading language (refactored names) ---------
    def _determine_leading_language(self, old_instance) -> str:
        """
        Decide which language should be considered the 'leading language'.

        1) If `self.language` already set -> keep it.
        2) If updating and allow_language_change=False -> keep old_instance.language.
        3) Otherwise -> detect from content (base fields, then per-language variants).
        """

        # 1) Explicitly set on instance -> use that
        language_field_value = getattr(self, self.language_field, None)
        if _is_str_nonempty(language_field_value):
            logger.debug(f"1) Use language from 'language' field: {language_field_value}")
            return _normalize_language_code(language_field_value)

        # 2) Updating an existing object and language change not allowed -> reuse old
        if old_instance is not None and not getattr(self, "allow_language_change", False):
            language_field_value = getattr(old_instance, self.language_field, None)
            if _is_str_nonempty(language_field_value):
                logger.debug(f"2) Use language from 'language' field: {language_field_value}")
                return _normalize_language_code(language_field_value)

        # 3) Need to detect from text
        # Build a list of candidate base fields for detection
        candidate_fields = list(getattr(self, 'fields_for_language', []))
        translatable_fields = list(
            getattr(self, "translatable_fields", None)
            or getattr(self, "__translatable_fields__", [])
        )
        # create union of two lists
        for field in translatable_fields:
            if field not in candidate_fields:
                candidate_fields.append(field)

        # Find the first non-empty string among base fields
        _field_used, text_value = self._first_nonempty_text(self, candidate_fields)

        # If empty, try per-language variants (e.g., title_en, subtitle_de)
        if not _is_str_nonempty(text_value):
            for base_field in candidate_fields:
                for lc in _project_lang_codes():
                    candidate_value = getattr(self, f"{base_field}_{lc}", None)
                    if _is_str_nonempty(candidate_value):
                        text_value = candidate_value
                        break
                if _is_str_nonempty(text_value):
                    break

        # Run language detection (fallback to default on error or empty text)
        try:
            detected_language = get_language_from_text(text_value, default_language=self._default_language())
        except Exception as e:
            logger.warning(f"[leading-lang] detection failed: {e}; using default")
            detected_language = self._default_language()

        logger.debug(f"Using detected language {detected_language}")
        return _normalize_language_code(detected_language)

    # ---------- Diff helpers ----------
    def _diff_changes(
        self,
        old_instance,
        leading_lang: str,
        base_fields: Iterable[str],
        langs: Iterable[str],
    ) -> Tuple[Set[str], Set[Tuple[str, str]]]:
        """
        Compares the current in-memory instance (self) against the persisted old_instance from the DB
        Example: if 'content_de' was edited and leading_lang="de", then 'content' will appear in this set.

        Return (changed_sources, changed_targets):
          - changed_sources: set of base field names whose LEADING slot changed (e.g. 'content')
          - changed_targets: edited translations. set of (field, lang) where target slot changed (e.g. ('content','en'))
        """
        changed_sources: Set[str] = set()
        changed_targets: Set[Tuple[str, str]] = set()
        if old_instance is None:
            logger.debug(f"old_instance is None. Translating...")
            # Create new instance: All non-empty sources are considered "changed" to trigger translation
            for field in base_fields:
                src_field = self._translated_attr(field, leading_lang) # get base content
                new_src_content = getattr(self, src_field, None)
                if _is_str_nonempty(new_src_content):
                    changed_sources.add(field)
            return changed_sources, changed_targets

        for field in base_fields:
            # Update existing instance: leading source
            src_field = self._translated_attr(field, leading_lang)
            old_src_content = getattr(old_instance, src_field, None)
            new_src_content = getattr(self, src_field, None)
            if old_src_content != new_src_content:
                changed_sources.add(field)

            # targets
            for lc in langs:
                if lc == leading_lang:
                    continue
                tgt_attr = self._translated_attr(field, lc)
                old_t = getattr(old_instance, tgt_attr, None)
                new_t = getattr(self, tgt_attr, None)
                if old_t != new_t:
                    changed_targets.add((field, lc))

        return changed_sources, changed_targets

    # --------- Main auto-translate with strict scenarios ---------
    def _auto_translate_fields(
        self,
        update_fields: Optional[Iterable[str]],
        old_instance,
        mode: str  # "create" | "update_no_change" | "update_allow_change"
    ) -> None:
        """
        - mode="create": detect leading, set language, translate ALL fields.
        - mode="update_no_change": keep leading language; per-field behavior:
            * if leading-source changed -> translate ONLY that field
            * if any non-leading target changed -> write ONLY that target (no propagation)
        - mode="update_allow_change": re-detect leading, set language, translate ALL fields.
        """
        translatable_fields = (
                getattr(self, "translatable_fields", None)
                or getattr(self, "__translatable_fields__", [])
        )
        if not translatable_fields:
            return

        # Never auto-translate slug; slugs are generated by _generate_slugs
        slug_field_name = getattr(self, "slug_field", "slug")
        base_fields = [f for f in translatable_fields if f != slug_field_name]

        langs = _project_lang_codes()
        update_fields_set = set(update_fields) if update_fields else None
        model_name = getattr(self._meta, "model_name", self.__class__.__name__.lower())

        logger.debug(f"Executing mode: {mode}")

        # Decide leading language per scenario
        if mode == "create":
            leading_lang = self._determine_leading_language(old_instance=None)
        elif mode == "update_allow_change":
            logger.debug(f"updating source.... updating self.language")
            leading_lang = self._determine_leading_language(old_instance=old_instance)
        else:
            leading_lang = self._determine_leading_language(old_instance)

        setattr(self, self.language_field, leading_lang)

        # collect changed source/target fields
        changed_sources, changed_targets = self._diff_changes(old_instance, leading_lang, base_fields, langs)

        # Short-circuit Scenario 2 (update_no_change) when ONLY targets were edited:
        if mode == "update_no_change" and not changed_sources and changed_targets:
            # User edited translation(s) only -> write those only; do nothing else.
            return

        # Iterate base fields
        for base_field in base_fields:
            src_attr = self._translated_attr(base_field, leading_lang)

            # Determine new source; allow CREATE seeding from alias if empty
            new_source_val = getattr(self, src_attr, None)
            if mode == "create" and not _is_str_nonempty(new_source_val):
                alias_val = getattr(self, base_field, None)
                if _is_str_nonempty(alias_val):
                    new_source_val = alias_val

            if not _is_str_nonempty(new_source_val):
                continue  # nothing to do for this field

            # Persist source under alias only when it changed (or on create)
            source_changed = (base_field in changed_sources) or (old_instance is None)
            if source_changed:
                with translation.override(leading_lang):
                    setattr(self, base_field, new_source_val)

            # Decide if we may touch targets for this field per scenario
            if mode == "create":
                may_translate_targets = True
                allow_fill_on_empty = True
            elif mode == "update_allow_change":
                # Full translate but only if source actually changed to avoid churn
                may_translate_targets = base_field in changed_sources
                allow_fill_on_empty = False
            else:  # update_no_change
                # Only translate this field if its leading source changed
                may_translate_targets = base_field in changed_sources
                allow_fill_on_empty = False

            if not may_translate_targets:
                continue

            for lc in langs:
                if lc == leading_lang:
                    continue
                tgt_attr = self._translated_attr(base_field, lc)
                if not hasattr(self, tgt_attr):
                    raise AttributeError(f"Missing field for translation: '{tgt_attr}'")

                # Respect manual target edits (in this save)
                manual_target_update = False
                if old_instance is not None:
                    old_t = getattr(old_instance, tgt_attr, None)
                    new_t = getattr(self, tgt_attr, None)
                    if new_t is not None and new_t != old_t:
                        manual_target_update = True
                if update_fields_set is not None and tgt_attr in update_fields_set:
                    manual_target_update = True
                if manual_target_update:
                    continue

                current_target = getattr(self, tgt_attr, None)
                should_translate = (
                        (mode == "create") or
                        (base_field in changed_sources) or
                        (allow_fill_on_empty and not _is_str_nonempty(current_target))
                )
                if not should_translate:
                    continue

                translated = translate_text(
                    text=new_source_val,
                    target_lang=lc,
                    model_name=model_name,
                    source_lang=leading_lang,
                ) or ""
                if _is_str_nonempty(translated):
                    setattr(self, tgt_attr, translated)

    # --------- Slug generation ---------
    def _unique_slug_for_field(self, base: str, field_name: str) -> str:
        Model = type(self)
        slug_base = self.slugify_func(base)
        slug = slug_base or 'item'
        i = 2

        def exists(val: str) -> bool:
            qs = Model.objects.all()
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            return qs.filter(**{field_name: val}).exists()

        candidate = slug
        while exists(candidate):
            candidate = f"{slug}-{i}"
            i += 1
        return candidate

    def _generate_slugs(self) -> None:
        # Per-language slug_xx from name_field_xx if available
        if getattr(self, 'translatable_fields', None) or getattr(self, '__translatable_fields__', None):
            for lc, _ in settings.LANGUAGES:
                lc = lc[:2]
                name_field = f"{self.name_field}_{lc}"
                slug_field = f"{self.slug_field}_{lc}"
                name_val = getattr(self, name_field, None)
                if name_val:
                    base = self.slugify_func(name_val)
                    current = getattr(self, slug_field, "") or ""
                    if current != base:
                        setattr(self, slug_field, base)
                        logger.debug(f"[_generate_slugs] set {slug_field}='{base}'")

        # Canonical slug preferring leading language, then others, then non-translated
        canonical = getattr(self, self.slug_field, "") or ""
        if not canonical:
            preferred_lc = getattr(self, self.language_field, '')[:2]
            candidates = []
            if preferred_lc:
                candidates.append(getattr(self, f"{self.name_field}_{preferred_lc}", None))
            for lc, _ in settings.LANGUAGES:
                if lc[:2] != preferred_lc:
                    candidates.append(getattr(self, f"{self.name_field}_{lc[:2]}", None))
            candidates.append(getattr(self, self.name_field, None))

            for name_val in candidates:
                if isinstance(name_val, str) and name_val.strip():
                    canonical = self._unique_slug_for_field(name_val, self.slug_field)
                    logger.debug(f"[_generate_slugs] canonical slug generated='{canonical}'")
                    break
        if not canonical:
            canonical = self._unique_slug_for_field("post", self.slug_field)
            logger.debug(f"[_generate_slugs] fallback canonical slug='{canonical}'")
        setattr(self, self.slug_field, canonical)

    # --------- Master save ---------
    def save(self, *args, **kwargs):
        update_fields = kwargs.get('update_fields')
        has_translatables = bool(
            getattr(self, "translatable_fields", None)
            or getattr(self, "__translatable_fields__", None)
        )
        old_instance = self._get_old_instance(self)

        if has_translatables and old_instance is not None and not getattr(self, "allow_language_change", False):
            # Preserve prior leading language
            old_lang = getattr(old_instance, self.language_field, None)
            leading_lang = _normalize_language_code(old_lang) if _is_str_nonempty(
                old_lang) else self._default_language()
            setattr(self, self.language_field, leading_lang)

            # Use EXISTING _diff_changes to see what changed
            langs = _project_lang_codes()
            slug_field_name = getattr(self, "slug_field", "slug")
            base_fields = [
                f for f in (getattr(self, "translatable_fields", None)
                            or getattr(self, "__translatable_fields__", []))
                if f != slug_field_name
            ]
            changed_sources, changed_targets = self._diff_changes(
                old_instance=old_instance,
                leading_lang=leading_lang,
                base_fields=base_fields,
                langs=langs,
            )

            # 🔒 STRICT RULE: if ANY target changed -> bail out (no translation, no alias writes)
            if changed_targets:
                self._generate_slugs()
                return super().save(*args, **kwargs)

            # Otherwise, only source changed -> translate only that field
            self._auto_translate_fields(update_fields=update_fields, old_instance=old_instance, mode="update_no_change")

        else:
            # CREATE or allow_language_change=True or no translatables
            if has_translatables:
                if old_instance is None:
                    self._auto_translate_fields(update_fields=update_fields, old_instance=None, mode="create")
                else:
                    self._auto_translate_fields(update_fields=update_fields, old_instance=old_instance,
                                                mode="update_allow_change")
            else:
                self._detect_language_if_needed()

        self._generate_slugs()
        try:
            return super().save(*args, **kwargs)
        except IntegrityError as exc:
            raise ValidationError(
                {
                    self.slug_field: [
                        "Slug is already in use. Please choose a different title.",
                        f"value={getattr(self, self.slug_field, None)}"
                    ],
                    "exception": str(exc),
                }
            )
