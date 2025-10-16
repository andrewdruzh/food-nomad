from django import forms
from django.forms import modelformset_factory, inlineformset_factory
from django.forms.models import BaseModelFormSet
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

from main.src.mixins.image_editing import ImageEditing
from main.src.image_processing.image_cropping import CroppableImageFormMixin

# import models
from courses.models import Course
from menus.models import Menu, MenuPicture, MenuItem
import logging


logger = logging.getLogger(__name__)

"""
Menu Forms
"""
class MenuForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        logger.debug('Args MenuForm: ', args)
        logger.debug('Kwargs MenuForm: ', kwargs)
        self.request = kwargs.pop('request', None)
        logger.debug('MenuForm request.user ', self.request)
        super().__init__(*args, **kwargs)

    def save(self, commit=True):
        """
        Ensure `creator` is always set from the current user if missing.
        This guards against IntegrityError on menus_menu.creator_id NOT NULL.
        """
        instance = super().save(commit=False)
        try:
            # If creator not set, derive from request.user when authenticated
            if getattr(instance, 'creator_id', None) is None:
                request = getattr(self, 'request', None)
                if request is not None and hasattr(request, 'user'):
                    user = request.user
                    if user is not None and getattr(user, 'is_authenticated', False):
                        instance.creator = user
        except Exception:
            # Fail-soft: leave as-is; database will enforce NOT NULL if still missing
            pass

        if commit:
            instance.save()
            self.save_m2m()
        return instance


    class Meta:
        model = Menu
        fields = '__all__'

        exclude = ('creator', 'language', 'slug', 'duration_minutes', )


    def clean(self):
        cleaned_data = super().clean()
        logger.debug(cleaned_data)
        name = cleaned_data.get('name')

        if name:
            slug = slugify(name)
            logger.debug(slug)
            qs = Menu.objects.filter(slug=slug)
            logger.debug(qs)
            # Exclude self when editing
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
                logger.debug('QS:',qs)
            if qs.exists():
                self.add_error(
                    'name',
                    "A menu with a similar name already exists. Please choose a different name."
                )
        logger.debug('VALIDATION SUCCESFULL')
        return cleaned_data



"""
MenuPicture Forms
"""
class MenuPictureForm(CroppableImageFormMixin, forms.ModelForm, ImageEditing):
    
    def save(self, commit=True):
        """Enhanced save method to ensure proper menu assignment"""
        return super().save(commit=commit)

    class Meta:
        model = MenuPicture
        fields = ('pic_orig', 'pic_1x1', 'pic_4x3', 'pic_16x9', 'menu', )
        exclude = ('pic_1x1', 'pic_4x3', 'pic_16x9', 'menu')
        widgets = {
            'pic_orig': forms.FileInput,
        }
        # used for 'CroppableImageFormMixin'
        crop_fk_field = 'menu'
        crop_related_model = MenuPicture
        crop_related_field = 'menu'
        crop_image_config = {
            'orig': 'pic_orig',
            'resized': 'pic_1x1',
            'dimension': (1080, 1080),
            'auto_aspect_crops': {
                (4, 3): 'pic_4x3',
                (16, 9): 'pic_16x9',
            },
        }

    def clean_pic_orig(self):
        pic = self.cleaned_data.get('pic_orig')
        if not pic:
            return pic
        # Server-side validations
        max_bytes = 5 * 1024 * 1024  # 5 MB
        allowed_mimetypes = {"image/jpeg", "image/png", "image/webp", "image/gif"}
        name = getattr(pic, 'name', '')
        content_type = getattr(pic, 'content_type', '')
        ext = (name.rsplit('.', 1)[-1].lower() if '.' in name else '')
        allowed_ext = {"jpg", "jpeg", "png", "webp", "gif"}

        if (content_type not in allowed_mimetypes) and (ext not in allowed_ext):
            raise forms.ValidationError(_("Unsupported file format. Allowed: JPG, PNG, WEBP, GIF."))
        if getattr(pic, 'size', 0) and pic.size > max_bytes:
            raise forms.ValidationError(_("File is too large. Maximum size is 5 MB."))
        return pic


MenuPictureFormset = modelformset_factory(MenuPicture,
                                          form=MenuPictureForm,
                                          extra=0,
                                          max_num=1,
                                          can_delete=False,
                                          can_order=False,
                                          )

MenuPictureFormset = inlineformset_factory(
    Menu, MenuPicture, form=MenuPictureForm, extra=1, max_num=5, can_delete=False, can_order=False,)


"""
MenuItem Forms
"""
class MenuItemForm(forms.ModelForm):
    update_course = forms.BooleanField(initial=False, required=False)
    course_type = forms.ChoiceField(choices=MenuItem.CourseType.choices, required=False)
    course_name = forms.CharField(max_length=200,
                                  label=_("search, add or create course ..."),
                                  help_text=_("Search for existing courses or add a new one. "
                                              "<br><strong>Warning</strong>: When selecting an item from the dropdown "
                                              "menu, the form will be automatically filled, and any existing data will "
                                              "be replaced with the selected course's "
                                              "information from the database."))  # custom CharField to store and display the course name

    class Meta:
        model = MenuItem
        fields = '__all__'
        exclude = ('menu', 'course_position')
        widgets = {'course': forms.HiddenInput()}

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        # Get user from request, no need to pass separately
        self.user = self.request.user if self.request and hasattr(self.request, 'user') else None
        logger.debug('Menu item KWARGS', kwargs)
        logger.debug('MenuItemFrom Request: ', self.request)
        logger.debug('MenuItem args: ', args)
        logger.debug('MenuItem kwargs: ', kwargs)

        data = kwargs.get('data')
        initial = kwargs.get('initial', {})

        super().__init__(*args, **kwargs)
        self.fields['course'].required = False

        course_val = None

        if data:
            course_val = data.get('course')
        elif initial:
            course_val = initial.get('course')

        if course_val:
            self.fields['course_name'].required = False
        else:
            self.fields['course_name'].required = True


    def clean(self):
        logger.debug('MenuItem: Clean func')
        cleaned = super().clean()
        logger.debug('Cleaned: ', cleaned)
        course_val = cleaned.get('course')
        course_name = cleaned.get('course_name')
        logger.debug('COURSE_NAME:', course_name)
        logger.debug('CREATOR: ', self.user)


        # Check if we're trying to create a new Course
        if not course_val and course_name:
            # Check creator exists
            creator = self.user
            if not creator or not creator.is_authenticated:
                self.add_error('course_name', _("Can't create course: user not logged in."))
                return cleaned

            logger.debug('Before error course_name')
            # Check for uniqueness **before** creating
            if Course.objects.filter(name=course_name).exists():
                logger.debug('error course_name')
                self.add_error('course_name', _("This name is already in use. Please choose a different one."))
                return cleaned

            logger.debug('Before create new_course')
            # OK: create Course instance

            new_course = Course.objects.create(
                name=course_name,
                creator=creator,
                type=cleaned.get('course_type'),
                description=cleaned.get('description'),
                price=cleaned.get('price'),
            )
            logger.debug('Failed to create New course' if not new_course else 'All good')
            logger.debug('New course: ', new_course)
            logger.debug('After create new_course')
            if 'tags' in cleaned and cleaned['tags']:
                new_course.tags.set(cleaned['tags'])

            cleaned['course'] = new_course

        logger.debug(f'Cleaned data MenuItemForm {cleaned}')
        # Still required!
        if not cleaned.get('course'):
            self.add_error('course', _('You must select or create a course.'))
        return cleaned


class KwargsPassingBaseFormSet(BaseModelFormSet):
    def __init__(self, *args, **kwargs):
        logger.debug('ARGS - KwargsPassingBaseFormSet: ', args)
        logger.debug('KWARGS - KwargsPassingBaseFormSet: ', kwargs)
        self.request = kwargs.pop('request', None)
        logger.debug('KwargsPassingBaseFormSet Request: ', self.request)
        if self.request is None:
            import warnings
            warnings.warn("MenuItemForm instantiated without 'request'. Some logic will break!")

        logger.debug('After KwargsPassingBaseFromSet, : KWARGS', kwargs)
        super().__init__(*args, **kwargs)
        logger.debug('Before KwargsPassingBaseFromSet')


    def get_form_kwargs(self, index):
        logger.debug('GET_FROM_KWARGS:')
        kwargs = super().get_form_kwargs(index)
        kwargs['request'] = self.request
        return kwargs


MenuItemFormset = modelformset_factory(
    MenuItem,
    form=MenuItemForm,
    formset=KwargsPassingBaseFormSet,
    extra=0,
    can_order=True,
    can_delete=True,
    max_num=13,
)
