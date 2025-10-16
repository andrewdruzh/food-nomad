import json
import logging

logger = logging.getLogger(__name__)

def log_form_validation_errors(form, *, context_label="Form"):
    """
    Logs validation errors for both Forms and FormSets in a general way.
    :param form: a Django Form or FormSet
    :param context_label: custom name (e.g. view name, step name)
    """
    try:
        if hasattr(form, 'errors') and isinstance(form.errors, dict):
            # Case: Single form
            if len(form.errors) > 0:
                logger.error(f"[{context_label}] Validation errors: {json.dumps(form.errors)}")
                if form.non_field_errors():
                    logger.error(f"[{context_label}] Validation non_field_errors: {json.dumps(form.non_field_errors())}")

        if hasattr(form, 'formset'):
            # Case: FormSet
            if len(form.formset) > 0:
                for i, subform in enumerate(form.formset):
                    if subform.errors:
                        logger.error(f"[{context_label}] FormSet errors form-{i}: {json.dumps(subform.errors)}")
                        if subform.non_field_errors():
                            logger.error(f"[{context_label}] FormSet non_field_errors form-{i}: {json.dumps(subform.non_field_errors())}")

    except Exception as e:
        logger.exception(f"[{context_label}] Exception while logging validation errors: {e}")
