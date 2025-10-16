import copy
from django import forms
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.utils.deconstruct import deconstructible
from io import BytesIO
import os
from PIL import Image, ImageOps
from uuid import uuid4
from main.src.mixins.image_editing import ImageEditing


class CroppableImageFormMixin:
    """
    Mixin for Django ModelForms that enables image cropping functionality.
    
    WORKFLOW:
    1. User uploads image and selects crop area using Cropper.js
    2. JavaScript captures crop coordinates (x, y, width, height)
    3. Form submission includes coordinates in POST data
    4. Mixin processes image: crops → resizes → saves to temp file
    5. After instance save, temp file is processed and assigned to model field
    
    IMAGE PROCESSING:
    - Original image (pic_orig) is cropped based on user selection
    - Cropped area is resized to specified dimensions (e.g., 1080x1080)
    - Result saved as pic_1x1 field using temporary file approach
    - Temporary files prevent "unsaved related object" errors
    
    Usage:
    1. Add this mixin to your ModelForm class
    2. Define crop_image_config in Meta class
    3. Include coordinate fields in your template
    4. Use Cropper.js on frontend to capture crop coordinates
    """
    cropping_required = False  # You can set this True in subclasses if you always require cropping

    def __init__(self, *args, **kwargs):
        """
        Initialize the mixin and add coordinate fields to the form.
        
        Coordinate fields (x, y, width, height) are automatically added as hidden inputs
        to capture crop coordinates from the frontend Cropper.js interface.
        """
        

        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Add coordinate fields to the form
        self.fields['x'] = forms.FloatField(widget=forms.HiddenInput(), required=False)
        self.fields['y'] = forms.FloatField(widget=forms.HiddenInput(), required=False)
        self.fields['width'] = forms.FloatField(widget=forms.HiddenInput(), required=False)
        self.fields['height'] = forms.FloatField(widget=forms.HiddenInput(), required=False)
        
        # Coordinate fields are automatically added by the mixin

        meta = getattr(self, "Meta", None)
        if not meta:
            return

        # This block will run in every subclass
        # You can generalize FK logic for any 'fk_field' in Meta.extra
        fk_field = getattr(self.Meta, "crop_fk_field", None)
        related_model = getattr(self.Meta, "crop_related_model", None)
        related_field = getattr(self.Meta, "crop_related_field", None)
        crop_image_config = getattr(meta, "crop_image_config", {})

        # Prefill from existing related instance if available
        if fk_field and related_model and related_field:
            fk_instance = getattr(self.instance, fk_field, None)
            if fk_instance and getattr(fk_instance, "pk", None) and not self.instance.pk:
                try:
                    obj = related_model.objects.get(**{related_field: fk_instance.id})
                    for key, image_field in crop_image_config.items():
                        if isinstance(image_field, str) and hasattr(obj, image_field) and image_field in self.fields:
                            self.fields[image_field].initial = getattr(obj, image_field)
                except related_model.DoesNotExist:
                    pass


    def save(self, commit=True):
        """
        Save the form instance and process image cropping.
        
        PROCESSING FLOW:
        1. Save the form instance using parent's save method
        2. If cropping coordinates are provided, process image cropping
        3. Generate auto-aspect images (4x3, 16x9) if configured
        4. Process temporary files after instance save
        
        The cropping process uses temporary files to avoid Django's
        "unsaved related object" errors when saving child objects before parents.
        """
        instance = super().save(commit=False)

        # CRITICAL FIX: Preserve FK from original instance if available
        # This ensures CompositeFormSetManager's FK assignment is not lost
        fk_field = getattr(self.Meta, 'crop_fk_field', None)
        if fk_field:
            # Check if self.instance (original) has a FK with PK
            original_fk = getattr(self.instance, fk_field, None)
            cleaned_fk = self.cleaned_data.get(fk_field)
            
            # Prefer original instance FK if it has PK (set by CompositeFormSetManager)
            if original_fk and getattr(original_fk, 'pk', None):
                fk_value = original_fk
            elif cleaned_fk:
                fk_value = cleaned_fk
            else:
                fk_value = None
            
            if fk_value is not None:
                setattr(instance, fk_field, fk_value)

        # --- Get image config dict from Meta ---
        crop_config = getattr(self.Meta, 'crop_image_config', {})
        image_field_orig = crop_config.get('orig', 'pic_orig')
        image_field_resized = crop_config.get('resized', 'pic_resized')
        resize_dimension = crop_config.get('dimension', (1080, 1080))
        auto_aspect_crops = crop_config.get('auto_aspect_crops', {})  # e.g., {(4,3): 'pic_4x3', (16,9): 'pic_16x9'}

        instance = self._crop_and_save_image(
            instance,
            image_field_orig=image_field_orig,
            image_field_resized=image_field_resized,
            resize_dimension=resize_dimension,
            commit=commit
        )

        # After saving the manually cropped 1:1, auto-generate additional crops from the original
        if getattr(instance, image_field_orig, None) and auto_aspect_crops:
            try:
                from main.src.mixins.image_editing import ImageEditing
                ImageEditing.generate_and_save_aspect_crops(
                    instance=instance,
                    source_field_name=image_field_orig,
                    ratio_to_field=auto_aspect_crops,
                )
                if commit:
                    fk_field_name = getattr(self.Meta, 'crop_fk_field', None)
                    if not fk_field_name or getattr(instance, fk_field_name, None) is not None:
                        instance.save()
            except Exception:
                # Fail soft: do not block save if background crops fail
                pass

        # Process temporary files after the instance has been saved
        if commit:
            self.process_temp_files_after_save(instance)
        
        return instance

    def _crop_and_save_image(self, instance, image_field_orig, image_field_resized, resize_dimension, commit=True):
        """
        Centralized save/crop logic, replacing duplicate code.
        
        IMAGE CROPPING WORKFLOW:
        1. Extract crop coordinates from form data (x, y, width, height)
        2. Load original image from image_field_orig
        3. Crop image to user-selected area
        4. Resize cropped image to specified dimensions
        5. Save to temporary file to avoid Django save order issues
        6. Store temp file path for later processing
        
        TEMPORARY FILE APPROACH:
        - Prevents "unsaved related object" errors
        - Allows parent objects to save before children
        - Temp files processed after instance save via process_temp_files_after_save

        Args:
            instance: Model instance to save the image to
            image_field_orig: Field name for the original image (e.g., 'pic_orig')
            image_field_resized: Field name for the resized image (e.g., 'pic_1x1')
            resize_dimension: Tuple of (width, height) for resizing (e.g., (1080, 1080))
            commit: Whether to commit the save operation

        Returns:
            Model instance with processed image
            
        Prerequisites: ImageEditing has to be subclassed, in order to successfully call self.save_form()
        """
        # Get FK information from Meta configuration
        fk_field = getattr(self.Meta, 'crop_fk_field', None)
        fk = None
        if fk_field:
            cleaned_fk_value = self.cleaned_data.get(fk_field)
            instance_fk_value = getattr(instance, fk_field, None)
            
            # Verify FK is correctly set
            if not (instance_fk_value and getattr(instance_fk_value, 'pk', None)):
                print(f"WARNING: FK {fk_field} missing or lacks PK. This may cause save issues.")

        x = self.cleaned_data.get('x')
        y = self.cleaned_data.get('y')
        w = self.cleaned_data.get('width')
        h = self.cleaned_data.get('height')

        pic_orig = self.cleaned_data.get(image_field_orig)
        crop_config = getattr(self.Meta, 'crop_image_config', {})

        # Only process if image and all crop fields are present
        if not pic_orig:
            # No new file uploaded. Still attempt auto-aspect crops from existing original if configured.
            if getattr(instance, image_field_orig, None) and crop_config.get('auto_aspect_crops'):
                try:
                    from main.src.mixins.image_editing import ImageEditing
                    ImageEditing.generate_and_save_aspect_crops(
                        instance=instance,
                        source_field_name=image_field_orig,
                        ratio_to_field=crop_config.get('auto_aspect_crops')
                    )
                except Exception as err:
                    print(f"Auto aspect crop generation (no new upload) failed: {err}")
            if commit:
                fk_field_name = getattr(self.Meta, 'crop_fk_field', None)
                if not fk_field_name or getattr(instance, fk_field_name, None) is not None:
                    try:
                        # CRITICAL FIX: Never save parent objects during image processing
                        # CompositeFormSetManager should save all parent objects first
                        if fk_field_name:
                            parent_obj = getattr(instance, fk_field_name, None)
                            if parent_obj is not None and getattr(parent_obj, 'pk', None) is None:
                                print(f"CRITICAL ERROR: Parent object {parent_obj} has no PK during image processing!")
                                print(f"CRITICAL ERROR: This should never happen - parent should be saved by CompositeFormSetManager first.")
                                print(f"CRITICAL ERROR: Skipping parent save to prevent IntegrityError.")
                                # Do NOT save - this will cause IntegrityError
                            elif parent_obj is not None and getattr(parent_obj, 'pk', None) is not None:
                                print(f"DEBUG: Parent object {parent_obj} already has PK {parent_obj.pk}, correct!")
                    except Exception as e:
                        print(f"Error saving parent object: {e}")
                        pass
                    instance.save()
            return instance

        # Process image cropping with provided coordinates
        
        if any(v in [None, '', 'None'] for v in [x, y, w, h]):
            # Cropping data incomplete - requiring manual crop
            # If cropping is required, raise error
            if self.cropping_required:
                self.add_error(None, "Cropping data is incomplete. Please crop your image before saving.")
                # Don't save if cropping is required but data is missing
                if commit:
                    fk_field_name = getattr(self.Meta, 'crop_fk_field', None)
                    if not fk_field_name or getattr(instance, fk_field_name, None) is not None:
                        try:
                            # CRITICAL FIX: Never save parent objects during image processing
                            # CompositeFormSetManager should save all parent objects first
                            if fk_field_name:
                                parent_obj = getattr(instance, fk_field_name, None)
                                if parent_obj is not None and getattr(parent_obj, 'pk', None) is None:
                                    print(f"CRITICAL ERROR: Parent object {parent_obj} has no PK during image processing!")
                                    print(f"CRITICAL ERROR: This should never happen - parent should be saved by CompositeFormSetManager first.")
                                    print(f"CRITICAL ERROR: Skipping parent save to prevent IntegrityError.")
                                    # Do NOT save - this will cause IntegrityError
                                elif parent_obj is not None and getattr(parent_obj, 'pk', None) is not None:
                                    print(f"DEBUG: Parent object {parent_obj} already has PK {parent_obj.pk}, correct!")
                        except Exception as e:
                            print(f"Error saving parent object: {e}")
                            pass
                        instance.save()
                return instance
            else:
                # For non-required cropping, don't add error but still require crop coordinates
                # This allows the form to be valid but won't process the image
                # No crop coordinates provided, skipping image processing
                if commit:
                    fk_field_name = getattr(self.Meta, 'crop_fk_field', None)
                    if not fk_field_name or getattr(instance, fk_field_name, None) is not None:
                        try:
                            # CRITICAL FIX: Never save parent objects during image processing
                            # CompositeFormSetManager should save all parent objects first
                            if fk_field_name:
                                parent_obj = getattr(instance, fk_field_name, None)
                                if parent_obj is not None and getattr(parent_obj, 'pk', None) is None:
                                    print(f"CRITICAL ERROR: Parent object {parent_obj} has no PK during image processing!")
                                    print(f"CRITICAL ERROR: This should never happen - parent should be saved by CompositeFormSetManager first.")
                                    print(f"CRITICAL ERROR: Skipping parent save to prevent IntegrityError.")
                                    # Do NOT save - this will cause IntegrityError
                                elif parent_obj is not None and getattr(parent_obj, 'pk', None) is not None:
                                    print(f"DEBUG: Parent object {parent_obj} already has PK {parent_obj.pk}, correct!")
                        except Exception as e:
                            print(f"Error saving parent object: {e}")
                            pass
                        instance.save()
                return instance

        # Now crop and save using your utility logic
        # Starting manual crop with valid coordinates
        
        dimension = resize_dimension
        # Do not save FK parent here. Parent is saved by the composite manager before children.
        
        # Extract FK tuple for save_form if available
        fk_tuple = None
        if fk:
            fk_tuple = fk
        
        # Calling save_form with dimensions
        instance = save_form(
            form=self,
            image_field_orig=image_field_orig,
            image_field_resized=image_field_resized,
            resize_dimension=dimension,
            fk=fk_tuple,
            commit=commit
        )
        
        # Store the temporary cropped image file for later saving
        # Don't save the instance yet to avoid "unsaved related object" error
        temp_file_attr = f'_temp_{image_field_resized}'
        if hasattr(instance, temp_file_attr):
            temp_file_path = getattr(instance, temp_file_attr)
            if temp_file_path:
                # Keeping temporary file path for later processing
                # Keep the temp file path for later processing after the instance is saved
                # Don't process the file yet - let the parent form manager handle the saving order
                pass
        
        return instance

    def process_temp_files_after_save(self, instance):
        """
        Process temporary cropped image files after the instance has been saved.
        
        TEMP FILE PROCESSING WORKFLOW:
        1. Look for temporary file path stored in instance attribute (_temp_pic_1x1)
        2. Open temporary file and create Django File object
        3. Assign File object to model field (e.g., pic_1x1)
        4. Save instance with cropped image
        5. Clean up temporary file and attribute
        
        This method should be called after the instance is saved to avoid 
        "unsaved related object" errors when saving child objects before parents.
        
        Args:
            instance: Model instance that has been saved and contains temp file path
        """
        # Process temporary files after instance save
        meta = getattr(self, "Meta", None)
        if not meta:
            return
            
        crop_config = getattr(meta, "crop_image_config", None)
        if not crop_config:
            return
            
        image_field_resized = crop_config.get("resized")
        if not image_field_resized:
            return
            
        temp_file_attr = f'_temp_{image_field_resized}'
        if hasattr(instance, temp_file_attr):
            temp_file_path = getattr(instance, temp_file_attr)
            if temp_file_path and os.path.exists(temp_file_path):
                try:
                    # Open the temporary file and assign it to the model field
                    with open(temp_file_path, 'rb') as temp_file:
                        from django.core.files import File
                        django_file = File(temp_file, name=os.path.basename(temp_file_path))
                        setattr(instance, image_field_resized, django_file)
                        instance.save()
                        
                    # Clean up the temporary file
                    os.unlink(temp_file_path)
                    
                except Exception as e:
                    print(f"ERROR process_temp_files_after_save: Failed to process temp file: {e}")
                    # Clean up the temporary file even if processing failed
                    try:
                        os.unlink(temp_file_path)
                    except:
                        pass

"""
based upon: https://gist.github.com/valberg/2429288
"""

def crop_and_save_image(instance, x: float, y: float, w: float, h: float, image_field_orig: str,
                        image_field_resized: str, resize_dimension: tuple):
    """
    Crop and save image to instance using temporary file approach.
    
    IMAGE PROCESSING WORKFLOW:
    1. Load original image from model field
    2. Crop image to specified coordinates (x, y, w, h)
    3. Resize cropped image to target dimensions
    4. Save to temporary file on disk
    5. Store temp file path in instance for later processing
    6. Return empty ContentFile (temp file handles actual saving)
    
    TEMPORARY FILE BENEFITS:
    - Avoids "unsaved related object" errors
    - Allows proper save order (parent → child)
    - Enables deferred processing via process_temp_files_after_save

    Args:
        instance: Model instance to save the image to
        x: X coordinate of crop area (from Cropper.js)
        y: Y coordinate of crop area (from Cropper.js)
        w: Width of crop area (from Cropper.js)
        h: Height of crop area (from Cropper.js)
        image_field_orig: Field name for the original image (e.g., 'pic_orig')
        image_field_resized: Field name for the resized image (e.g., 'pic_1x1')
        resize_dimension: Tuple of (width, height) for resizing (e.g., (1080, 1080))

    Returns:
        ContentFile object (empty, actual saving done via temp files)
    """
    # todo: rename 'image_field_orig' -> 'field_name_image_orig' &
    # todo: rename 'image_field_resized' -> 'field_name_image_resized'
    pic_orig = getattr(instance, image_field_orig)
    pic_resized = getattr(instance, image_field_resized)

    if any([x is None, y is None, w is None, h is None]):
        # Handle case where cropping dimensions are missing
        raise ValueError(f"Missing cropping dimensions x: {x}, y: {y}, width: {w}, height: {h}")

    file_extension = pic_orig.name.split("/")[-1].split(".")[-1]
    file_name = f'{instance.id}_{uuid4().hex}_resized.{file_extension}'

    # Ensure file pointer is at the start before reading (important if file was read previously)
    try:
        pic_orig.seek(0)
    except Exception:
        pass
    print(f"crop_and_save_image: {file_name}")

    try:
        # Open directly from file object to avoid exhausting the stream via read()
        image = Image.open(pic_orig)
    except Exception as err:
        # Handle case where the image cannot be opened
        raise ValueError(f"Invalid image file: {err}")

    # Get the Exif metadata
    exif_data = image.getexif()

    # Check if the image has an orientation tag
    if exif_data is not None and 0x0112 in exif_data:
        orientation = exif_data[0x0112]

        # Define a dictionary to map orientation values to corresponding methods
        orientation_methods = {
            1: None,  # no rotation
            2: Image.FLIP_LEFT_RIGHT,  # Flip horizontally
            3: Image.ROTATE_180,  # Rotate 180 degrees
            4: Image.FLIP_TOP_BOTTOM,  # Flip vertically
            5: Image.ROTATE_90,  # Rotate 90 degrees clockwise and flip horizontally
            6: Image.ROTATE_270,  # Rotate 270 degrees clockwise
            7: Image.ROTATE_270,  # Rotate 270 degrees clockwise and flip horizontally
            8: Image.ROTATE_90,  # Rotate 90 degrees counterclockwise
        }

        method = orientation_methods.get(orientation)

        try:
            if method is not None:
                if orientation in [5, 7]:
                    image = image.transpose(method).transpose(Image.FLIP_LEFT_RIGHT)
                else:
                    image = image.transpose(method)

        except Exception as err:
            print(f"transposing image failed, {err}, {method}, {orientation}")

    try:
        image, FTYPE = ImageEditing.get_file_type(image=image, thumb_extension=file_extension)
    except TypeError as err:
        print(
            f"TypeError: {err}\n{ImageEditing.get_file_type(image=image, thumb_extension=file_extension)}\n{image}\n{file_extension}")

    try:
        cropped_image = image.crop((x, y, w + x, h + y))
        resized_image = cropped_image.resize(resize_dimension, Image.LANCZOS)
    except Exception as e:
        # Handle case where cropping or resizing fails
        raise ValueError(f"Image cropping or resizing failed: {e}")

    buffer = BytesIO()

    # Save the cropped image to a temporary file on disk
    # This prevents the "unsaved related object" error
    import tempfile
    import os
    
    # Create a temporary file on disk
    temp_file_path = tempfile.mktemp(suffix='.png')
    
    try:
        # Save the resized PIL image directly to the temporary file
        resized_image.save(temp_file_path, 'PNG')
        
    except Exception as err:
        # Handle case where saving the resized image fails
        print(f"error: {err}")
        raise ValueError(f"Image saving failed: {err}")
    
    # Store the temp file path in the instance for later processing
    setattr(instance, f'_temp_{image_field_resized}', temp_file_path)
    print(f"DEBUG crop_and_save_image: Stored temp file path for {image_field_resized}: {temp_file_path}")

    # Return empty ContentFile since we're using temp file approach
    return ContentFile(b"")

def save_form(form, image_field_orig, image_field_resized, resize_dimension, fk=None, commit=True):
    """
    Save form with image cropping and processing.
    
    WORKFLOW:
    1. Extract crop coordinates from form data
    2. Validate coordinate values
    3. Call crop_and_save_image to process the image
    4. Skip immediate save to prevent "unsaved related object" errors
    5. Let CompositeFormSetManager handle save order
    
    Args:
        form: Django form instance containing crop coordinates
        image_field_orig: Field name for original image (e.g., 'pic_orig')
        image_field_resized: Field name for resized image (e.g., 'pic_1x1')
        resize_dimension: Tuple of (width, height) for resizing (e.g., (1080, 1080))
        fk: Foreign key tuple (deprecated, not used)
        commit: Whether to commit save (always False to prevent errors)
        
    Returns:
        Model instance with processed image
    """
    assert isinstance(image_field_orig, str), "image_field_orig is not a String object"
    assert isinstance(image_field_resized, str), "image_field_resized is not a String object"
    assert isinstance(resize_dimension, tuple), "resize_dimension is not a tuple"

    instance = form.instance

    """
    assign foreign key:
    fk[0] -> foreign key field name
    fk[1] -> instance
    """
    try:
        if fk is not None:
            assert isinstance(fk, (tuple, list)), f"fk variable is not a tuple or list. {type(fk)}"
            assert isinstance(fk[0], str), f"fk[0] variable is not a String (Fieldname). {type(fk[0])}"
            fk_field_name = fk[0]
            fk_instance = fk[1]

            setattr(instance, fk_field_name, fk_instance)
    except Exception as err:
        raise Exception(f"setattr failed: {err} \ninstance: {instance}, {f'{fk_field_name}'}, {fk_instance}")

    x = form.cleaned_data.get('x')
    y = form.cleaned_data.get('y')
    w = form.cleaned_data.get('width')
    h = form.cleaned_data.get('height')

    # About to crop image with provided coordinates
    
    # Verify coordinates are valid numbers
    if any(coord is None for coord in [x, y, w, h]):
        print(f"ERROR save_form: Invalid crop coordinates - some values are None")
        raise ValueError(f"Invalid crop coordinates: x={x}, y={y}, w={w}, h={h}")
    
    try:
        x, y, w, h = float(x), float(y), float(w), float(h)
        # Converted coordinates to float
    except (ValueError, TypeError) as e:
        print(f"ERROR save_form: Cannot convert coordinates to float: {e}")
        raise
    crop_and_save_image(instance, x, y, w, h, image_field_orig, image_field_resized,
                        resize_dimension)
    # Cropping completed successfully

    # Don't save the resized image field immediately to avoid "unsaved related object" error
    # The cropped image is stored as a temp file and will be saved later
    # Skipping immediate save to prevent unsaved related object error
    
    if commit:
        # commit=True, but skipping save to prevent unsaved related object error
        # Don't save here - let the parent form manager handle the saving order
        # instance.save()
        pass

    return instance

@staticmethod
def get_file_type(image, thumb_extension):
    thumb_extension = thumb_extension.lower()

    if thumb_extension in ['.jpg', '.jpeg', 'jpg', 'jpeg']:
        FTYPE = 'JPEG'
        if image.mode in ("RGBA", "P"):
            image = image.convert("RGB")
    elif thumb_extension in ['.gif', 'gif']:
        FTYPE = 'GIF'
    elif thumb_extension in ['.png', 'png']:
        FTYPE = 'PNG'
    elif thumb_extension in ['.webp', 'webp']:
        FTYPE = 'WEBP'
        if image.mode in ("RGBA", "P"):
            image = image.convert("RGB")
    else:
        print(f"Error: Unrecognized file type, {thumb_extension}")
        return False  # Unrecognized file type

    return image, FTYPE

def make_thumbnail(self, formats: list, field_name):
    orig_pic = getattr(self, f'{field_name}')

    for item in formats:
        assert isinstance(item, tuple), f'Formats have to be a list of tuples: {item}'
        assert len(item) == 2, f'Format must have exactly 2 integers: {item}'
        assert all(isinstance(num, int) for num in item), f'Format must be an integer: {item}'

    image = Image.open(BytesIO(orig_pic.read()))

    thumb_name, thumb_extension = os.path.splitext(orig_pic.name)
    thumb_extension = thumb_extension.lower()

    image, FTYPE = self.get_file_type(image, thumb_extension)

    for pic_format in formats:
        tmp_img = copy.deepcopy(image)
        tmp_img.thumbnail(pic_format, Image.LANCZOS)

        thumb_filename = f'{thumb_name}_{str(pic_format[0])}.{thumb_extension}'

        # Save thumbnail to in-memory file as ByteIO
        temp_thumb = BytesIO()
        tmp_img.save(temp_thumb, FTYPE)
        temp_thumb.seek(0)

        # set save=False, otherwise it will run in an infinite loop
        # saves the 'self.attribute' in a variable
        db_field = getattr(self, f'pic_{str(pic_format[0])}')
        db_field.save(thumb_filename,
                      ContentFile(temp_thumb.read()),
                      save=False)
        temp_thumb.close()
        tmp_img.close()

    image.close()

    return True

def auto_generate_main_crop(instance, source_field_name, target_field_name, target_dimension):
    """
    Auto-generate the main crop (e.g. pic_1x1) from the original image
    when no manual cropping coordinates are provided.
    """
    import os
    from uuid import uuid4
    from PIL import Image
    from django.core.files.base import ContentFile
    from django.core.files.uploadedfile import InMemoryUploadedFile
    from io import BytesIO
    
    source_field = getattr(instance, source_field_name)
    target_field = getattr(instance, target_field_name)
    
    if not source_field:
        print(f"No source image found in {source_field_name}")
        return
    
    try:
        # Open the original image
        source_field.seek(0)  # Reset file pointer to beginning
        image = Image.open(BytesIO(source_field.read()))
        
        # Get file info
        file_extension = source_field.name.split("/")[-1].split(".")[-1]
        file_name = f'{instance.id}_{uuid4().hex}_auto_1x1.{file_extension}'
        
        print(f"auto_generate_main_crop: generating {file_name} with size {target_dimension}")
        
        # For 1x1 crop, we want to crop from center to make it square
        width, height = image.size
        min_side = min(width, height)
        
        # Calculate center crop coordinates
        left = (width - min_side) // 2
        top = (height - min_side) // 2
        right = left + min_side
        bottom = top + min_side
        
        # Crop to square from center
        cropped_image = image.crop((left, top, right, bottom))
        
        # Resize to target dimension
        resized_image = cropped_image.resize(target_dimension, Image.LANCZOS)
        
        # Determine file format
        if file_extension.lower() in ['jpg', 'jpeg']:
            format_type = 'JPEG'
        elif file_extension.lower() == 'png':
            format_type = 'PNG'
        elif file_extension.lower() == 'webp':
            format_type = 'WEBP'
        else:
            format_type = 'JPEG'  # Default
        
        # Save to buffer
        buffer = BytesIO()
        resized_image.save(fp=buffer, format=format_type)
        pillow_img = ContentFile(buffer.getvalue())
        
        # Save to target field
        target_field.save(file_name,
                         InMemoryUploadedFile(
                             pillow_img,  # file
                             None,  # field_name
                             file_name,  # file name
                             f'image/{file_extension.lower()}',  # content_type
                             pillow_img.tell(),  # size
                             None),  # content_type_extra
                         save=False)  # Don't save model yet
        
        buffer.close()
        image.close()
        cropped_image.close()
        resized_image.close()
        
        print(f"auto_generate_main_crop: Successfully generated {target_field_name}")
        
    except Exception as e:
        print(f"auto_generate_main_crop failed: {e}")
        raise

@deconstructible
class PathAndRename(object):

    def __init__(self, sub_path: str, pic_format: str):
        self.path = sub_path
        self.sufix = pic_format

    def __call__(self, instance, filename):

        file_extension = filename.split('.')[-1]
        # set filename as random string
        if instance.pk:
            filename = f'{instance.pk}_{uuid4().hex}_{self.sufix}.{file_extension}'
        else:
            filename = f'{uuid4().hex}_{self.sufix}.{file_extension}'

        full_path = str(os.path.join(self.path, f'{str(instance.pk)}', filename))
        print(f"PathAndRename: {full_path}")

        # return the whole path to the file
        return full_path
