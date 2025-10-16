from django.test import TestCase
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile

from io import BytesIO
from PIL import Image

from menus.models import Menu, MenuPicture

User = get_user_model()


class ImageEditingTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        import tempfile
        cls._orig_media_root = settings.MEDIA_ROOT
        cls._tmp_media_root = tempfile.mkdtemp()
        settings.MEDIA_ROOT = cls._tmp_media_root

    @classmethod
    def tearDownClass(cls):
        import shutil
        settings.MEDIA_ROOT = cls._orig_media_root
        try:
            shutil.rmtree(cls._tmp_media_root)
        except Exception:
            pass
        super().tearDownClass()

    def setUp(self):
        self.user = User.objects.create_user(email='img@example.com', first_name='Img', last_name='Tester')
        self.menu = Menu.objects.create(name='Img Menu', creator=self.user)

    def _make_image_file(self, size=(120, 120), color=(255, 0, 0), format='JPEG', name='test.jpg'):
        file_io = BytesIO()
        image = Image.new('RGB', size, color)
        image.save(file_io, format)
        file_io.seek(0)
        content = ContentFile(file_io.read())
        content.name = name
        return content

    def test_crop_and_save_image_saves_resized_with_expected_size(self):
        from main.src.mixins.image_editing import ImageEditing

        mp = MenuPicture.objects.create(menu=self.menu)
        orig = self._make_image_file(size=(200, 200), name='orig.jpg')
        mp.pic_orig.save('orig.jpg', orig, save=True)

        ImageEditing.crop_and_save_image(
            mp,
            x=10, y=20, w=80, h=90,
            image_field_orig='pic_orig',
            image_field_resized='pic_1x1',
            resize_dimension=(64, 64)
        )

        # Ensure file exists and has expected dimensions
        self.assertTrue(bool(mp.pic_1x1))
        with Image.open(mp.pic_1x1.path) as im:
            self.assertEqual(im.size, (64, 64))

    def test_crop_and_save_image_missing_dimensions_raises(self):
        from main.src.mixins.image_editing import ImageEditing

        mp = MenuPicture.objects.create(menu=self.menu)
        orig = self._make_image_file(size=(200, 200), name='orig2.jpg')
        mp.pic_orig.save('orig2.jpg', orig, save=True)

        with self.assertRaises(ValueError):
            ImageEditing.crop_and_save_image(
                mp,
                x=None, y=0, w=50, h=50,
                image_field_orig='pic_orig',
                image_field_resized='pic_1x1',
                resize_dimension=(32, 32)
            )

    def test_crop_and_save_image_invalid_image_raises(self):
        from main.src.mixins.image_editing import ImageEditing

        mp = MenuPicture.objects.create(menu=self.menu)
        bad_content = ContentFile(b'not-an-image')
        bad_content.name = 'bad.jpg'
        mp.pic_orig.save('bad.jpg', bad_content, save=True)

        with self.assertRaises(ValueError):
            ImageEditing.crop_and_save_image(
                mp,
                x=0, y=0, w=10, h=10,
                image_field_orig='pic_orig',
                image_field_resized='pic_1x1',
                resize_dimension=(10, 10)
            )

    def test_save_form_crops_and_saves(self):
        from main.src.mixins.image_editing import ImageEditing

        mp = MenuPicture.objects.create(menu=self.menu)
        orig = self._make_image_file(size=(150, 120), name='orig3.jpg')
        mp.pic_orig.save('orig3.jpg', orig, save=True)

        class DummyForm:
            pass

        form = DummyForm()
        form.instance = mp
        form.cleaned_data = {'x': 5, 'y': 5, 'width': 60, 'height': 50}

        ImageEditing.save_form(
            form,
            image_field_orig='pic_orig',
            image_field_resized='pic_1x1',
            resize_dimension=(32, 32),
            fk=None,
            commit=True
        )

        self.assertTrue(bool(mp.pic_1x1))
        with Image.open(mp.pic_1x1.path) as im:
            self.assertEqual(im.size, (32, 32))
