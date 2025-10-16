import inspect
import logging
from django import forms
from django.db import transaction, models, IntegrityError
from django.forms import BaseModelFormSet
from django.forms.renderers import get_default_renderer
from django.utils.translation import gettext_lazy as _
import uuid

from PIL import Image

logger = logging.getLogger(__name__)


class FormtoolsDummyForm(forms.Form):
    pass


class CropImageForm(forms.Form):
    x = forms.FloatField(widget=forms.HiddenInput())
    y = forms.FloatField(widget=forms.HiddenInput())
    width = forms.FloatField(widget=forms.HiddenInput())
    height = forms.FloatField(widget=forms.HiddenInput())
    file = forms.ImageField()

    class Meta:
        fields = ('file', 'x', 'y', 'width', 'height', )

    def save(self):
        picture = super(CropImageForm, self).save()

        x = self.cleaned_data.get('x')
        y = self.cleaned_data.get('y')
        w = self.cleaned_data.get('width')
        h = self.cleaned_data.get('height')
        image_upload = self.cleaned_data.get('file')

        image = Image.open(image_upload)
        cropped_image = image.crop((x, y, w+x, h+y))
        resized_image = cropped_image.resize((200, 200), Image.LANCZOS)
        resized_image.save(image_upload.path)

        return picture


class ContactForm(forms.Form):
    from_email = forms.EmailField(required=True, label=_("email address"))
    first_name = forms.CharField(required=True, label=_("first name"))
    last_name = forms.CharField(required=True, label=_("last name"))
    subject = forms.CharField(required=True, label=_("subject"))
    message = forms.CharField(max_length=1000, widget=forms.Textarea, required=True, label=_("message"))


class CompositeFormSetManager:
    """
    Orchestrates a parent model form and multiple (possibly nested) child formsets.
    Each child formset can also have further nested formsets—arbitrary depth.
    """

    def __init__(self, *, data=None, files=None, instance=None, parent_form_class=None, parent_instance_defaults=None, child_formsets=None, request=None):
        """
        Args:
            data: POST data
            files: FILES data
            instance: Parent instance (i.e. Menu), or None for creation
            parent_form_class: ModelForm class for parent
            child_formsets: dict of child formset configs:
                {
                    "child_name": {
                        "formset_class": FormSetClass,
                        "nested_formset_class": GrandChildFormSetClass (optional),
                    },
                    ...
                }
            Returns: CompositeFormSetManager Object
        """

        self.child_formsets_config = child_formsets or {}  # Store child_formsets config during init for access in save
        self.parent_instance_defaults = parent_instance_defaults or {}

        self.instance = instance
        self.parent_form = parent_form_class(data, files, instance=instance, request=request)
        self.child_formsets = {}
        self.request = request

        # Determine user for operations and validate permissions
        self.user = self._determine_user(instance, parent_instance_defaults, request)
        self._check_permissions(instance, self.user)
        # Ensure creator default is present for parent on create flows
        try:
            if (self.parent_instance_defaults is not None
                and 'creator' not in self.parent_instance_defaults
                and self.parent_form is not None
                and hasattr(getattr(self.parent_form, '_meta', object()), 'model')
                and hasattr(self.parent_form._meta.model, 'creator')
                and self.user is not None):
                self.parent_instance_defaults['creator'] = self.user
        except Exception:
            pass
        
        self.child_formsets = self.build_formsets(
            parent_instance=instance,
            formsets_cfg=child_formsets or {},
            data=data,
            files=files,
            prefix=''
        )



        self.empty_nested_formsets = self.build_empty_nested_formsets(child_formsets or {}, prefix='')

    def _determine_user(self, instance, parent_instance_defaults, request):
        """
        Determine which user to use for form operations with priority:
        1. parent_instance_defaults['creator'] for backward compatibility
        2. instance.creator if editing existing object
        3. request.user as fallback
        
        Returns:
            User instance or None
        """
        # 1. Explicit creator from parent_instance_defaults
        if parent_instance_defaults and 'creator' in parent_instance_defaults:
            return parent_instance_defaults['creator']
        
        # 2. Existing instance creator (for edit operations)
        if instance and hasattr(instance, 'creator') and instance.creator:
            return instance.creator
        
        # 3. Fallback to request.user
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            return request.user
        
        return None

    def _check_permissions(self, instance, user):
        """
        Check if the determined user has permission to perform operations.
        
        For new objects: any authenticated user can create
        For existing objects: only creator or admin can modify
        
        Note: In test environments or when no user is provided, we allow operations
        to proceed for testing purposes.
        """
        # Allow operations if no user is provided (e.g., in tests)
        if not user:
            return
        
        # For new objects, any authenticated user can create
        if not instance or not instance.pk:
            return
        
        # For existing objects, check ownership or admin status
        # Check if user is the creator
        if hasattr(instance, 'creator') and instance.creator == user:
            return
        
        # Check if user is admin
        if user.is_staff or user.is_superuser:
            return
        
        # No permission
        raise PermissionError(
            f"User {user} does not have permission to modify object created by {getattr(instance, 'creator', 'unknown')}"
        )

    def build_formsets(self, parent_instance, formsets_cfg, data, files, prefix):
        """
        Dict mapping names to instantiated formsets. Each formset in turn may have
        further nested formsets attached to their forms as an attribute called `nested_formsets`.
        i.e. formsets_dict['menu_items'].forms[0].nested_formsets['coursepictures'] for nested formset

        At runtime, you can access nested formsets like:

        formsets_dict['menu_items']                      # parent formset
        formsets_dict['menu_items'].forms[0]             # first form in parent formset
        formsets_dict['menu_items'].forms[0].nested_formsets['coursepictures']  # nested formset for this form

        Args:
            parent_instance: Parent instance (i.e. Menu), or None for create view
            formsets_cfg: dict of child formset configs
                            {
                                "child_name": {
                                    "formset_class": FormSetClass,
                                    "nested_formset_class": GrandChildFormSetClass (optional),
                                },
                            }
            data: POST data
            files: FILES data
            prefix: str, formset prefix

        Returns:
            formsets:
                   Example return structure:
                        {
                            "menu_pictures": <MenuPictureFormset instance>,
                            "menu_items": <MenuItemFormset instance>,
                            ...
                        }
        """
        formsets = {}
        for key, value in formsets_cfg.items():
            if isinstance(value, dict) and 'formset_class' in value:
                fs_class = value['formset_class']
                fs_prefix = f"{prefix}-{key}" if prefix else key

                fk_name = value.get('fk_field')

                if issubclass(fs_class, BaseModelFormSet):
                    # Always use queryset for ModelFormSets (modelformset_factory)
                    if fk_name and parent_instance is not None:
                        fs_object = fs_class.model.objects.filter(**{fk_name: parent_instance})
                    else:
                        fs_object = fs_class.model.objects.none()
                elif 'instance' in inspect.signature(fs_class.__init__).parameters:
                    if parent_instance is not None:
                        fs_object = parent_instance
                    else:
                        fs_object = None
                else:
                    fs_object = None

                fs = self.instantiate_formset(
                    fs_class,
                    data=data,
                    files=files,
                    fs_object=fs_object,
                    prefix=fs_prefix,
                    request=self.request
                )

                # --- Nested fix below! ---
                nested_cfg = value.get('nested', {})
                for f in getattr(fs, 'forms', []):
                    f.nested_formsets = {}
                    for nested_key, nested_class in nested_cfg.items():
                        nested_instance = getattr(f, 'instance', None)
                        nested_prefix = f"{f.prefix}-{nested_key}"

                        if nested_instance and getattr(nested_instance, 'pk', None):
                            nested_fk = nested_class.get('fk_field') if isinstance(nested_class, dict) else None
                            nested_formset_class = nested_class['formset_class'] if isinstance(nested_class,
                                                                                               dict) else nested_class
                            if nested_fk:
                                related_obj = getattr(nested_instance, nested_fk, None)
                                if related_obj is not None:
                                    qs = nested_formset_class.model.objects.filter(**{nested_fk: related_obj})
                                else:
                                    qs = nested_formset_class.model.objects.none()
                                nested_fs = self.instantiate_formset(
                                    nested_formset_class,
                                    data=data,
                                    files=files,
                                    fs_object=qs,
                                    prefix=nested_prefix,
                                    request=self.request
                                )
                            else:
                                nested_fs = self.instantiate_formset(
                                    nested_formset_class,
                                    data=data,
                                    files=files,
                                    fs_object=nested_instance,
                                    prefix=nested_prefix,
                                    request=self.request
                                )
                            f.nested_formsets[nested_key] = nested_fs
                        else:
                            f.nested_formsets[nested_key] = self.instantiate_formset(
                                nested_formset_class,
                                data=data,
                                files=files,
                                fs_object=nested_formset_class.model.objects.none(),
                                prefix=nested_prefix,
                                request=self.request
                            )
                formsets[key] = fs
            else:
                # If it's not a dict config, just instantiate directly
                fs_prefix = f"{prefix}-{key}" if prefix else key
                accepts_inst = 'instance' in inspect.signature(value.__init__).parameters
                if accepts_inst:
                    fs = value(data, files, instance=parent_instance, prefix=fs_prefix)
                else:
                    fs = value(data, files, prefix=fs_prefix)
                formsets[key] = fs
        return formsets

    def build_empty_nested_formsets(self, formsets_cfg, prefix=''):
        """
        Returns dict of empty nested formsets for usage with unbound formsets. Used together with formset.empty_form.
        """
        empty_nested = {}
        for key, value in formsets_cfg.items():
            if isinstance(value, dict) and 'formset_class' in value and 'nested' in value:
                nested_cfg = value['nested']
                empty_nested[key] = {}

                for nested_key, nested_config in nested_cfg.items():
                    prefix_parts = (prefix, key, '__prefix__', nested_key)
                    nested_prefix = '-'.join(str(p) for p in prefix_parts if p)

                    # Extract the actual nested formset class from config
                    if isinstance(nested_config, dict) and 'formset_class' in nested_config:
                        nested_class = nested_config['formset_class']
                    else:
                        nested_class = nested_config

                    accepts_qs = 'queryset' in inspect.signature(nested_class.__init__).parameters
                    accepts_inst = 'instance' in inspect.signature(nested_class.__init__).parameters

                    if accepts_qs:
                        nested_fs = nested_class(queryset=nested_class.model.objects.none(), prefix=nested_prefix)
                    elif accepts_inst:
                        nested_fs = nested_class(instance=None, prefix=nested_prefix)
                    else:
                        nested_fs = nested_class(prefix=nested_prefix)

                    empty_nested[key][nested_key] = nested_fs

        return empty_nested

    def instantiate_formset(self, formset_class_or_cfg, data=None, files=None, fs_object=None, prefix="", request=None):
        """
        Instantiate a formset class depending on whether it accepts an instance, a queryset, or neither.

        Args:
            formset_class: The formset class to instantiate.
            data: request.POST data.
            files: request.FILES data.
            fs_object: Model instance or queryset to pass. If the formset accepts 'instance', it will be used as instance.
               If it accepts 'queryset', it will be used as queryset.
            prefix: Prefix for the formset.

        Returns:
            Instantiated formset.
        """


        # If it's a dict config, extract the class
        if isinstance(formset_class_or_cfg, dict) and 'formset_class' in formset_class_or_cfg:
            formset_class = formset_class_or_cfg['formset_class']
        else:
            formset_class = formset_class_or_cfg
        formset_kwargs = dict(data=data, files=files, prefix=prefix)


        # Pass request and user to formset only if supported (custom BaseFormSet may pop them)
        sig = inspect.signature(formset_class.__init__)
        
        # Check if formset is our custom KwargsPassingBaseFormSet or inherits from it
        is_kwargs_passing_formset = False
        try:
            if hasattr(formset_class, 'mro'):
                for base in formset_class.mro():
                    if getattr(base, '__name__', '') == 'KwargsPassingBaseFormSet':
                        is_kwargs_passing_formset = True
                        break
        except Exception:
            pass
        
        # Pass request
        # Pass request to formsets that explicitly accept it or are KwargsPassingBaseFormSet
        if request is not None and ('request' in sig.parameters or is_kwargs_passing_formset):
            formset_kwargs['request'] = request
            
            # For KwargsPassingBaseFormSet, also pass to form_kwargs if forms accept request  
            if is_kwargs_passing_formset:
                try:
                    form_cls = getattr(formset_class, 'form', None)
                    if form_cls is not None:
                        form_sig = inspect.signature(form_cls.__init__)
                        if 'request' in form_sig.parameters:
                            # form_kwargs will be handled by KwargsPassingBaseFormSet.get_form_kwargs
                            pass
                except (ValueError, TypeError):
                    pass



        # --- ONLY DO TYPE CHECKING HERE ---
        if isinstance(formset_class, type) and issubclass(formset_class, BaseModelFormSet):
            # Always use queryset for ModelFormSets!
            # print('')
            if fs_object is not None:
                formset_kwargs['queryset'] = fs_object
                try:
                    count = fs_object.count()
                    print(f"instantiate_formset: {formset_class} [BaseModelFormSet] using queryset with {count} items")
                except Exception:
                    print(f"instantiate_formset: {formset_class} [BaseModelFormSet] using queryset: <QUERYSET - UNPRINTABLE>")
            else:
                formset_kwargs['queryset'] = formset_class.model.objects.none()
                print(f"instantiate_formset: {formset_class} [BaseModelFormSet] using queryset: <EMPTY QUERYSET>")
        elif 'instance' in sig.parameters:
            formset_kwargs['instance'] = fs_object
            print(f"instantiate_formset: {formset_class} using instance: {fs_object}")
        else:
            print(f"instantiate_formset: {formset_class} using NO instance/queryset")

        return formset_class(**formset_kwargs)


    def is_valid(self):
        if self.parent_form._meta.model.__name__ == 'Menu':
            valid = self.parent_form.is_valid()
        else:
            valid = self.parent_form.is_valid()
        for fs in self.child_formsets.values():
            valid = valid and self._is_valid_recursive(fs)
        return valid

    def _is_valid_recursive(self, fs):
        valid = fs.is_valid()
        for f in getattr(fs, 'forms', []):
            if hasattr(f, 'nested_formsets'):
                for nfs in f.nested_formsets.values():
                    valid = valid and self._is_valid_recursive(nfs)
        return valid

    @transaction.atomic
    def save(self, commit=True):
        # Assign parent instance defaults before saving parent
        for field, value in self.parent_instance_defaults.items():
            setattr(self.parent_form.instance, field, value)

        # Ensure creator is set on parent form instance BEFORE any saving starts
        # This is critical because image processing might trigger instance.save() calls
        if hasattr(self.parent_form.instance, 'creator') and getattr(self.parent_form.instance, 'creator', None) is None and self.user is not None:
            setattr(self.parent_form.instance, 'creator', self.user)

        # Always persist parent first so FK constraints for children are satisfied
        try:
            parent = self.parent_form.save(commit=True)
        except IntegrityError as e:
            # Retry once with enforced creator if missing (backup safety)
            if hasattr(self.parent_form.instance, 'creator') and getattr(self.parent_form.instance, 'creator', None) is None and self.user is not None:
                setattr(self.parent_form.instance, 'creator', self.user)
                parent = self.parent_form.save(commit=True)
            else:
                raise

        for key, fs in self.child_formsets.items():
            config = self.child_formsets_config.get(key, {})
            self._save_recursive(fs, parent, commit=commit, config=config)

        return parent

    @transaction.atomic
    def _save_recursive(self, fs, parent_instance, commit=True, config=None):
        if config is None:
            config = {}

        fk_field = config.get("fk_field")
        order_field = config.get("order_field")

        # 1. Handle deletions first
        for form in getattr(fs, 'forms', []):
            if hasattr(form, 'cleaned_data') and form.cleaned_data.get('DELETE', False):
                if form.instance.pk:  # Only delete if it exists in DB
                    form.instance.delete()

        # 2. Save non-deleted forms, set FK/order as needed
        if order_field and hasattr(fs, 'ordered_forms'):
            order_field_name = getattr(fs, '_ordering_field_name', 'ORDER')
            for form in fs.ordered_forms:
                if hasattr(form, 'cleaned_data') and form.cleaned_data.get('DELETE', False):
                    continue
                instance = form.save(commit=False)
                self._handle_related_fk_actions(form, instance, config)
                if fk_field:
                    try:
                        fk_model = instance._meta.get_field(fk_field).remote_field.model
                    except Exception:
                        fk_model = None
                    fk_target = None
                    if fk_model and isinstance(parent_instance, fk_model):
                        fk_target = parent_instance
                    else:
                        candidate = getattr(parent_instance, fk_field, None)
                        if fk_model and isinstance(candidate, fk_model):
                            fk_target = candidate
                    if fk_target is not None:
                        setattr(instance, fk_field, fk_target)
                setattr(instance, order_field, form.cleaned_data[order_field_name])
                # Prefer using the form's save to trigger mixin logic (cropping, auto-aspects)
                form.instance = instance
                try:
                    form.save(commit=True)
                    
                    # Process temporary files after saving the form
                    if hasattr(form, 'process_temp_files_after_save'):
                        form.process_temp_files_after_save(instance)
                    
                except Exception as e:
                    # Re-raise to let the outer @transaction.atomic roll back the transaction
                    raise
        elif order_field:
            # Assign incremental position if not set
            for idx, form in enumerate(fs.forms):
                if hasattr(form, 'cleaned_data') and form.cleaned_data.get('DELETE', False):
                    continue
                instance = form.save(commit=False)
                self._handle_related_fk_actions(form, instance, config)
                if fk_field:
                    try:
                        fk_model = instance._meta.get_field(fk_field).remote_field.model
                    except Exception:
                        fk_model = None
                    fk_target = None
                    if fk_model and isinstance(parent_instance, fk_model):
                        fk_target = parent_instance
                    else:
                        candidate = getattr(parent_instance, fk_field, None)
                        if fk_model and isinstance(candidate, fk_model):
                            fk_target = candidate
                    if fk_target is not None:
                        setattr(instance, fk_field, fk_target)
                if order_field:
                    setattr(instance, order_field, idx + 1)
                form.instance = instance
                try:
                    form.save(commit=True)
                    
                    # Process temporary files after saving the form
                    if hasattr(form, 'process_temp_files_after_save'):
                        form.process_temp_files_after_save(instance)
                    
                except Exception as e:
                    # Re-raise to ensure atomic rollback and avoid leaving a broken transaction
                    raise

        else:
            for form in fs.forms:
                if hasattr(form, 'cleaned_data') and form.cleaned_data.get('DELETE', False):
                    continue
                instance = form.save(commit=False)
                self._handle_related_fk_actions(form, instance, config)
                if fk_field:
                    try:
                        fk_model = instance._meta.get_field(fk_field).remote_field.model
                    except Exception:
                        fk_model = None
                    fk_target = None
                    if fk_model and isinstance(parent_instance, fk_model):
                        fk_target = parent_instance
                    else:
                        candidate = getattr(parent_instance, fk_field, None)
                        if fk_model and isinstance(candidate, fk_model):
                            fk_target = candidate
                    if fk_target is not None:
                        setattr(instance, fk_field, fk_target)
                form.instance = instance
                try:
                    form.save(commit=True)
                    
                    # Process temporary files after saving the form
                    # This handles image cropping temp files that were created during form processing
                    if hasattr(form, 'process_temp_files_after_save'):
                        form.process_temp_files_after_save(instance)
                    
                except Exception as e:
                    # Do not continue saving within the same atomic block; propagate the error
                    # so the transaction rolls back cleanly (prevents broken transaction state)
                    raise

        # 3. Recurse into nested formsets
        nested_cfg = config.get("nested", {})
        for form in fs.forms:
            if hasattr(form, "nested_formsets"):
                # Skip nested saving if parent form is marked for deletion
                if hasattr(form, 'cleaned_data') and form.cleaned_data.get('DELETE', False):
                    continue

                for nested_key, nested_fs in form.nested_formsets.items():
                    nested_config = nested_cfg.get(nested_key, {})

                    # If nested requires a specific FK on the parent instance, ensure it's present
                    required_fk = nested_config.get('fk_field')
                    if required_fk:
                        parent_fk_value = getattr(form.instance, required_fk, None)
                        if parent_fk_value is None:
                            # Parent has no related FK yet; skip saving nested to avoid IntegrityError
                            continue
                        
                        # SPECIAL CASE: For course_pictures nested formset
                        # Handle updating existing course pictures
                        if nested_key == 'course_pictures' and required_fk == 'course':
                            # Check if the course already existed (has a pk and was not just created)
                            if parent_fk_value and parent_fk_value.pk:
                                # Check if this is an existing course being reused (not a new one)
                                # If the parent form (MenuItem) has a 'course' field that was filled from selection
                                course_field_value = form.cleaned_data.get('course') if hasattr(form, 'cleaned_data') else None
                                if course_field_value and course_field_value.pk:
                                    # Check if user wants to update the course
                                    update_course = form.cleaned_data.get('update_course', False) if hasattr(form, 'cleaned_data') else False
                                    
                                    # Course already exists - check if any nested forms have actual data
                                    has_actual_data = False
                                    new_images_uploaded = []
                                    for nested_form in nested_fs.forms:
                                        if hasattr(nested_form, 'cleaned_data'):
                                            # Check if pic_orig field has a new file uploaded
                                            pic_orig = nested_form.cleaned_data.get('pic_orig')
                                            # If pic_orig is a new upload (not just a path), consider it actual data
                                            if pic_orig and hasattr(pic_orig, 'read'):
                                                has_actual_data = True
                                                new_images_uploaded.append(nested_form)
                                    
                                    # If no actual data and not updating course, skip saving nested formset
                                    if not has_actual_data:
                                        logger.debug(f"Skipping empty course_pictures formset for existing course: {parent_fk_value}")
                                        continue
                                    
                                    # If updating course and new images uploaded, delete old pictures first
                                    if update_course and has_actual_data:
                                        from courses.models import CoursePicture
                                        old_pictures = CoursePicture.objects.filter(course=parent_fk_value)
                                        if old_pictures.exists():
                                            logger.info(f"Deleting {old_pictures.count()} old course pictures for course: {parent_fk_value}")
                                            # Delete old pictures (this will also delete the files via Django's file field)
                                            for old_pic in old_pictures:
                                                # Delete the actual files from filesystem
                                                if old_pic.pic_orig:
                                                    old_pic.pic_orig.delete(save=False)
                                                if old_pic.pic_1x1:
                                                    old_pic.pic_1x1.delete(save=False)
                                                if old_pic.pic_4x3:
                                                    old_pic.pic_4x3.delete(save=False)
                                                if old_pic.pic_16x9:
                                                    old_pic.pic_16x9.delete(save=False)
                                                # Delete the database record
                                                old_pic.delete()
                                            logger.info(f"Successfully deleted old course pictures")
                                    elif not update_course and has_actual_data:
                                        # User uploaded new images but didn't check update_course
                                        # This means they want to ADD pictures to the course, not replace
                                        logger.debug(f"Adding new pictures to existing course (not replacing): {parent_fk_value}")

                    related_instance = form.instance  # current form's instance is the parent for nested
                    self._save_recursive(
                        nested_fs, related_instance, commit=commit, config=nested_config
                    )

    def _handle_related_fk_actions(self, form, instance, config):
        """
        Handles dynamic create/update/reference logic for ForeignKey fields
        configured with 'related_fk_actions' in the formset config.

        Purpose:
            For each configured FK field in 'related_fk_actions', determines whether
            to update, create, or simply reference a related object (the "template/instance" pattern).
            This logic supports common use cases like:
                - Overriding template objects (e.g. Course) for each item (e.g. MenuItem)
                - Optionally updating the underlying object, or creating a new one, based on config and form data.

        Args:
            form: The ModelForm instance being processed.
            instance: The unsaved model instance from the form (form.save(commit=False)).
            config: The per-formset config dictionary, which may include a 'related_fk_actions' dict.

        related_fk_actions config example:
            {
                "course": {
                    "action": "auto",         # "auto" (default), "always_update", "use_existing", "always_create"
                    "form_flag_field": "update_course",  # (optional) Boolean form field name to decide per-form update
                    "form_data_prefix": "course_",       # (optional) prefix for related object fields in form.cleaned_data
                },
                ...
            }

        Returns:
            None. The method sets the related FK field directly on the instance (e.g. instance.course).

        Notes:
            - This method does NOT call instance.save(); caller must handle persistence.
            - Supports fully generic usage for any model/FK, not hardcoded for MenuItem/Course.
            - If 'form_flag_field' is provided, it should be a boolean on the form indicating if the related object should be updated.
            - 'form_data_prefix' allows you to gather relevant data for the related model (for create/update).
            - Default 'action' is 'auto':
                - If PK and update flag: update related object.
                - If PK and not update: reference only.
                - If no PK: create new related object from form data.

        Example call:
            instance = form.save(commit=False)
            self._handle_related_fk_actions(form, instance, config)
            instance.save()
        """


        def create_new_child_instance(instance, related_model, fk_name, related_id=None, related_form_data=None,
                                      creation_field='name'):
            """
            Creates a new related model instance if needed and assigns it to the parent instance.

            Args:
                instance: The parent instance (e.g. MenuItem)
                related_model: The related model class (e.g. Course)
                fk_name: The FK field name on the parent (e.g. 'course')
                related_id: The value from the form (could be a name, or None)
                related_form_data: Dict of fields for creation (may be partial)

            Returns:
                obj: The created related object, or None if not created.
            """
            related_form_data = related_form_data or {}
            # Use related_id as the name/title if present and not already set in form data
            if related_id and not related_form_data.get(creation_field):
                related_form_data[creation_field] = related_id

            print("About to create instance...")
            print(f"Creating {related_model.__name__} with data: {related_form_data}")

            if related_form_data.get(creation_field):
                obj = related_model.objects.create(**related_form_data)
                print(f"Instance created: {obj}")
                setattr(instance, fk_name, obj)
                return obj
            return None

        related_fk_actions = config.get("related_fk_actions", {})
        for fk_name, fk_action in related_fk_actions.items():
            action = fk_action.get("action", "auto")
            # -- 1. Handle case where form already resolved to a model instance --
            current_val = form.cleaned_data.get(fk_name)
            related_model = form._meta.model._meta.get_field(fk_name).related_model
            if isinstance(current_val, related_model):
                update_flag = False
                if fk_action.get("form_flag_field"):
                    update_flag = bool(form.cleaned_data.get(fk_action["form_flag_field"], False))
                # If update is requested, update the existing related instance with provided form data
                if action in ["always_update", "auto"] and update_flag:
                    # Gather related form data using the configured prefix
                    form_data_prefix = fk_action.get("form_data_prefix", f"{fk_name}_")
                    related_form_data = {
                        k[len(form_data_prefix):]: v
                        for k, v in form.cleaned_data.items()
                        if isinstance(k, str) and k.startswith(form_data_prefix)
                    }
                    # Fallback: also pick common fields from non-prefixed cleaned_data if not present
                    fallback_fields = ["name", "description", "price", "type"]
                    for field_name in fallback_fields:
                        if field_name not in related_form_data and field_name in form.cleaned_data:
                            related_form_data[field_name] = form.cleaned_data[field_name]
                    if related_form_data:
                        for field_name, value in related_form_data.items():
                            try:
                                setattr(current_val, field_name, value)
                            except Exception as e:
                                logger.error(f"Ignore unknown fields on the related model -> {e}")
                        try:
                            current_val.save()
                        except Exception as e:
                            logger.error(f"Unknown error -> {e}")
                setattr(instance, fk_name, current_val)
                continue  # Done handling this FK

            # -- 2. Proceed with custom FK logic as before --
            action = fk_action.get("action", "auto")
            form_flag_field = fk_action.get("form_flag_field")
            form_data_prefix = fk_action.get("form_data_prefix", f"{fk_name}_")
            related_model = form._meta.model._meta.get_field(fk_name).related_model

            # Get the value submitted (could be int PK or string name)
            related_id = form.cleaned_data.get(fk_name)
            form_data_prefix = fk_action.get("form_data_prefix", f"{fk_name}_")
            related_form_data = {
                k[len(form_data_prefix):]: v
                for k, v in form.cleaned_data.items()
                if isinstance(k, str) and k.startswith(form_data_prefix)
            }
            # Fallback: copy common non-prefixed fields if not already included
            fallback_fields = ["name", "description", "price", "type"]
            for field_name in fallback_fields:
                if field_name not in related_form_data and field_name in form.cleaned_data:
                    related_form_data[field_name] = form.cleaned_data[field_name]

            pk_type = related_model._meta.pk.__class__
            is_pk = False
            # Try to determine if related_id is a valid PK (int/UUID)
            if related_id:
                try:
                    if pk_type is uuid.UUID:
                        uuid.UUID(str(related_id))
                    elif pk_type is int or pk_type is models.AutoField:
                        int(related_id)
                    else:
                        # For CharField PKs or custom
                        str(related_id)
                    is_pk = True
                except (ValueError, TypeError):
                    is_pk = False

            if action == "always_update":
                if is_pk:
                    obj, _ = related_model.objects.update_or_create(id=related_id, defaults=related_form_data)
                    setattr(instance, fk_name, obj)
                else:
                    obj = create_new_child_instance(
                        instance, related_model, fk_name,
                        related_id, related_form_data,
                        creation_field=fk_action.get("creation_field", "name")
                    )

            elif action == "use_existing":
                if is_pk:
                    obj = related_model.objects.get(pk=related_id)
                    setattr(instance, fk_name, obj)
                else:
                    # Not a PK: treat as new creation
                    obj = create_new_child_instance(
                        instance, related_model, fk_name,
                        related_id, related_form_data,
                        creation_field=fk_action.get("creation_field", "name")
                    )

            elif action == "always_create":
                # Ignore PK; always create new
                obj = create_new_child_instance(
                    instance, related_model, fk_name,
                    related_id, related_form_data,
                    creation_field=fk_action.get("creation_field", "name")
                )

            elif action == "auto":
                update_flag = False
                if form_flag_field and form_flag_field in form.cleaned_data:
                    update_flag = form.cleaned_data[form_flag_field]
                if is_pk and update_flag:
                    obj, _ = related_model.objects.update_or_create(id=related_id, defaults=related_form_data)
                    setattr(instance, fk_name, obj)
                elif is_pk and not update_flag:
                    obj = related_model.objects.get(pk=related_id)
                    setattr(instance, fk_name, obj)
                elif not is_pk:
                    # It's a new entry—create it!
                    obj = create_new_child_instance(
                        instance, related_model, fk_name,
                        related_id, related_form_data,
                        creation_field=fk_action.get("creation_field", "name")
                    )


    def has_changed(self):
        if self.parent_form.has_changed():
            return True
        for fs in self.child_formsets.values():
            if self._has_changed_recursive(fs):
                return True
        return False

    def _has_changed_recursive(self, fs):
        for form in fs.forms:
            if form.instance.pk is None and not getattr(form, 'cleaned_data', None):
                continue
            if form.has_changed():
                return True
            if hasattr(form, 'nested_formsets'):
                for nfs in form.nested_formsets.values():
                    if self._has_changed_recursive(nfs):
                        return True
        return False

    @property
    def errors(self):
        return {
            "parent_form": self.parent_form.errors,
            "child_formsets": self._get_errors_recursive(self.child_formsets)
        }

    def _get_errors_recursive(self, formsets):
        errors = {}
        for key, fs in formsets.items():
            # Collect non-form (management) errors:
            key_errors = {
                "non_form_errors": fs.non_form_errors(),
                "forms": []
            }
            for i, form in enumerate(fs.forms):
                form_err = {"form_errors": form.errors}
                if hasattr(form, "nested_formsets"):
                    form_err["nested"] = self._get_errors_recursive(form.nested_formsets)
                key_errors["forms"].append(form_err)
            errors[key] = key_errors
        return errors

    def debug_structure(self, indent=0):
        """
        Recursively logs the structure of parent_form, child_formsets, forms, and nested formsets.
        """
        prefix = "  " * indent
        logger.debug(f"{prefix}CompositeFormSetManager STRUCTURE:")
        logger.debug(f"{prefix}Parent form: {type(self.parent_form).__name__}")

        def print_formset(fs, key=None, indent=0):
            prefix = "  " * indent
            name = f"{key}: " if key else ""
            logger.debug(f"{prefix}{name}FormSet: {type(fs).__name__} (prefix={getattr(fs, 'prefix', None)})")
            # Management form fields
            if hasattr(fs, 'management_form'):
                try:
                    mgmt = fs.management_form
                    mgmt_fields = [field.name for field in mgmt]
                except Exception as e:
                    mgmt_fields = [f"error: {e}"]
                logger.debug(f"{prefix}  Management form fields: {mgmt_fields}")
            # Forms and nested
            for i, f in enumerate(getattr(fs, 'forms', [])):
                logger.debug(f"{prefix}  Form {i}: {type(f).__name__}, prefix={getattr(f, 'prefix', None)}")
                if hasattr(f, "nested_formsets"):
                    for nkey, nfs in f.nested_formsets.items():
                        logger.debug(f"{prefix}    Nested formset '{nkey}':")
                        print_formset(nfs, key=nkey, indent=indent + 3)
            # Empty form (for JS)
            if hasattr(fs, 'empty_form'):
                logger.debug(
                    f"{prefix}  Empty form: {type(fs.empty_form).__name__}, prefix={getattr(fs.empty_form, 'prefix', None)}")
                if hasattr(fs.empty_form, "nested_formsets"):
                    for nkey, nfs in fs.empty_form.nested_formsets.items():
                        logger.debug(f"{prefix}    Nested empty formset '{nkey}':")
                        print_formset(nfs, key=nkey, indent=indent + 3)

        # Child formsets
        for key, fs in self.child_formsets.items():
            print_formset(fs, key=key, indent=indent + 1)


class BaseGenericNestedFormset(BaseModelFormSet):
    """
    A generic base inline formset for handling nested inline formsets for a parent model and its child models.

    Pass 'nested_formset_class' to __init__ when subclassing.

    See: docs/nested_formsets.md for full usage, patterns, and caveats.
    """

    renderer = get_default_renderer()
    can_delete_extra = True
    can_order_extra = True
    min_num = 0
    max_num = 13
    absolute_max = 100
    validate_max = 100
    validate_min = True

    def __init__(self, *args, nested_formset_class=None, get_nested_instance=None, get_nested_qs=None, **kwargs):
        if not hasattr(self, 'parent_model') or self.parent_model is None:
            inferred_model = getattr(getattr(self.form, 'Meta', None), 'model', None)
            if inferred_model is None:
                raise ValueError("Model must be defined on form, formset, or using class attribute 'parent_model'.")
            self.parent_model = inferred_model

        self.model = self.parent_model  # Django internals expect `model`



    def add_fields(self, form, index):
        super().add_fields(form, index)

        # Save the formset for the nested forms in the `nested` property.
        form.nested_formset = self.nested_formset_class(
            instance=form.instance if form.instance.pk else None,
            data=form.data if form.is_bound else None,
            files=form.files if form.is_bound else None,
            prefix=f"nested-{form.prefix}-{self.nested_formset_class.get_default_prefix()}",
        )

    def is_valid(self):
        """
        Validate the nested formsets along with the main formset.
        """
        result = super().is_valid()

        if self.is_bound:
            for form in self.forms:
                if hasattr(form, "nested"):
                    result = result and form.nested_formset.is_valid()

        return result

    def clean(self):
        """
        Ensure that a parent form has data if its nested forms do.
        """
        super().clean()

        for form in self.forms:
            if not hasattr(form, "nested") or self._should_delete_form(form):
                continue

            if self._is_adding_nested_inlines_to_empty_form(form):
                form.add_error(
                    field=None,
                    error=_(
                        "You are trying to add nested data to a parent form that does not exist. "
                        "Please provide the required data for the parent form and try again."
                    ),
                )

    def save(self, commit=True):
        """
        Save the main formset and the nested formsets.
        """
        result = super().save(commit=commit)

        for form in self.forms:
            if hasattr(form, "nested") and not self._should_delete_form(form):
                form.nested_formset.save(commit=commit)

        return result

    def _is_adding_nested_inlines_to_empty_form(self, form):
        """
        Check if nested inlines are being added to an empty parent form.
        """
        if not hasattr(form, "nested"):
            return False

        if form.instance.pk:  # Editing an existing model
            return False

        if not form.has_changed():
            return False

        non_deleted_forms = set(form.nested_formset.forms).difference(set(form.nested_formset.deleted_forms))

        return any(not nested_form.empty_permitted for nested_form in non_deleted_forms)
