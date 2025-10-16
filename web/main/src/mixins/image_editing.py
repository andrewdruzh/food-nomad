"""
file: main/src/image_editing.py

resources:
https://stackoverflow.com/questions/25767787/django-cannot-create-migrations-for-imagefield-with-dynamic-upload-to-value?noredirect=1&lq=1
"""

import copy
import os
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.utils.deconstruct import deconstructible
from io import BytesIO
from PIL import Image, ImageOps
from uuid import uuid4


class ImageEditing:
    """
    based upon: https://gist.github.com/valberg/2429288
    """
    @staticmethod
    def crop_and_save_image(instance, x: float, y: float, w: float, h: float, image_field_orig: str, image_field_resized: str, resize_dimension: tuple):
        # todo: rename 'image_field_orig' -> 'field_name_image_orig' &
        # todo: rename 'image_field_resized' -> 'field_name_image_resized'
        pic_orig = getattr(instance, image_field_orig)
        pic_resized = getattr(instance, image_field_resized)

        if any([x is None, y is None, w is None, h is None]):
            # Handle case where cropping dimensions are missing
            raise ValueError(f"Missing cropping dimensions x: {x}, y: {y}, width: {w}, height: {h}")

        file_extension = pic_orig.name.split("/")[-1].split(".")[-1]
        file_name = f'{instance.id}_{uuid4().hex}_resized.{file_extension}'
        print(f"crop_and_save_image: {file_name}")

        # Reset file pointer to ensure we read from the beginning
        try:
            try:
                pic_orig.open('rb')
            except Exception:
                pass
            try:
                pic_orig.seek(0)
            except Exception:
                pass
            image = Image.open(BytesIO(pic_orig.read()))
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
            print(f"TypeError: {err}\n{ImageEditing.get_file_type(image=image, thumb_extension=file_extension)}\n{image}\n{file_extension}")

        try:
            cropped_image = image.crop((x, y, w + x, h + y))
            resized_image = cropped_image.resize(resize_dimension, Image.LANCZOS)
        except Exception as e:
            # Handle case where cropping or resizing fails
            raise ValueError(f"Image cropping or resizing failed: {e}")

        buffer = BytesIO()

        try:
            resized_image.save(fp=buffer, format=FTYPE)
            pillow_img = ContentFile(buffer.getvalue())
        except Exception as err:
            # Handle case where saving the resized image fails
            print(f"error: {err}")
            raise ValueError(f"Image saving failed: {err}")
        finally:
            buffer.close()

        pic_resized.save(file_name,
                         InMemoryUploadedFile(
                             pillow_img,  # file
                             None,  # field_name
                             file_name,  # file name
                             FTYPE,  # content_type
                             pillow_img.tell,  # size
                             None),  # content_type_extra
                         save=False)

    @staticmethod
    def save_form(form, image_field_orig, image_field_resized, resize_dimension, fk=None, commit=True):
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

        ImageEditing.crop_and_save_image(instance, x, y, w, h, image_field_orig, image_field_resized, resize_dimension)

        if commit:
            instance.save()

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


    @staticmethod
    def crop_center_to_aspect(image: Image.Image, target_aspect_ratio: float) -> Image.Image:
        """
        Crop the image to the target aspect ratio using a centered box.

        target_aspect_ratio: width / height (e.g. 1.0 for 1:1, 4/3 for 4:3, 16/9 for 16:9)
        Returns a new PIL.Image cropped to that aspect ratio.
        """
        width, height = image.size
        current_aspect_ratio = width / height if height else 1.0

        if abs(current_aspect_ratio - target_aspect_ratio) < 1e-6:
            return image

        if current_aspect_ratio > target_aspect_ratio:
            # Image is wider than target; reduce width
            new_width = int(height * target_aspect_ratio)
            x_offset = (width - new_width) // 2
            box = (x_offset, 0, x_offset + new_width, height)
        else:
            # Image is taller than target; reduce height
            new_height = int(width / target_aspect_ratio)
            y_offset = (height - new_height) // 2
            box = (0, y_offset, width, y_offset + new_height)

        return image.crop(box)


    @staticmethod
    def resize_image(image: Image.Image, target_size: tuple) -> Image.Image:
        """
        Resize image to an exact target size using high-quality downsampling.
        target_size: (width, height)
        """
        return image.resize(target_size, Image.LANCZOS)


    @staticmethod
    def save_pillow_image_to_field(instance, image: Image.Image, dest_field_name: str, source_filename: str, filetype: str):
        """
        Save a PIL image to a Django ImageField on the instance.
        The final filename is derived from the instance id and a UUID to avoid collisions.
        """
        from io import BytesIO
        from django.core.files.base import ContentFile
        from django.core.files.uploadedfile import InMemoryUploadedFile
        from uuid import uuid4

        file_extension = source_filename.split("/")[-1].split(".")[-1]
        filename_base = f"{getattr(instance, 'id', 'img')}_{uuid4().hex}"
        file_name = f"{filename_base}.{file_extension}"

        buffer = BytesIO()
        image.save(fp=buffer, format=filetype)
        content = ContentFile(buffer.getvalue())
        buffer.close()

        dest_field = getattr(instance, dest_field_name)
        dest_field.save(file_name,
                        InMemoryUploadedFile(
                            content,
                            None,
                            file_name,
                            filetype,
                            content.tell,
                            None
                        ),
                        save=False)

    @staticmethod
    def open_image_correct_orientation(file_field):
        """
        Open an image from a Django FileField, correcting EXIF orientation.
        Returns: (image, filetype_string) where filetype_string is compatible with PIL save format.
        """
        from io import BytesIO
        from PIL import Image

        # Ensure we read from the beginning of the file field
        try:
            try:
                file_field.open('rb')
            except Exception:
                pass
            try:
                file_field.seek(0)
            except Exception:
                pass
        except Exception:
            pass
        image = Image.open(BytesIO(file_field.read()))

        # correct orientation
        exif_data = image.getexif()
        if exif_data is not None and 0x0112 in exif_data:
            orientation = exif_data[0x0112]
            orientation_methods = {
                1: None,
                2: Image.FLIP_LEFT_RIGHT,
                3: Image.ROTATE_180,
                4: Image.FLIP_TOP_BOTTOM,
                5: Image.ROTATE_90,
                6: Image.ROTATE_270,
                7: Image.ROTATE_270,
                8: Image.ROTATE_90,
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

        # determine file type
        _, ext = os.path.splitext(file_field.name)
        image, filetype = ImageEditing.get_file_type(image=image, thumb_extension=ext)
        return image, filetype

    @staticmethod
    def generate_and_save_aspect_crops(instance, source_field_name: str, ratio_to_field: dict):
        """
        Generate centered aspect crops from the original image and save to the specified ImageFields.

        ratio_to_field: dict where keys are tuples like (1,1), (4,3), (16,9), values are destination field names.
        """
        source_field = getattr(instance, source_field_name)
        if not source_field:
            return

        # Open once and reuse
        image, ftype = ImageEditing.open_image_correct_orientation(source_field)

        for ratio, dest_field_name in ratio_to_field.items():
            try:
                assert isinstance(ratio, (tuple, list)) and len(ratio) == 2
                target_aspect = float(ratio[0]) / float(ratio[1])
            except Exception:
                print(f"Invalid ratio key: {ratio}")
                continue

            try:
                cropped = ImageEditing.crop_center_to_aspect(image, target_aspect)
                ImageEditing.save_pillow_image_to_field(
                    instance=instance,
                    image=cropped,
                    dest_field_name=dest_field_name,
                    source_filename=source_field.name,
                    filetype=ftype,
                )
            except Exception as err:
                print(f"Failed to generate/save aspect crop {ratio} -> {dest_field_name}: {err}")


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
