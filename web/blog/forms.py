from django import forms
from ckeditor_uploader.widgets import CKEditorUploadingWidget
from main.src.mixins.image_editing import ImageEditing

from blog.models import BlogPost


class BlogPostForm(forms.ModelForm, ImageEditing):
    content = forms.CharField(widget=CKEditorUploadingWidget())

    x = forms.FloatField(widget=forms.HiddenInput(), required=False)  # for image cropping
    y = forms.FloatField(widget=forms.HiddenInput(), required=False)  # for image cropping
    width = forms.FloatField(widget=forms.HiddenInput(), required=False)  # for image cropping
    height = forms.FloatField(widget=forms.HiddenInput(), required=False)  # for image cropping

    class Meta:
        model = BlogPost
        fields = (
            'author',
            'title',
            'subtitle',
            'header_image_orig',
            'header_image_resized',
            'content',
            'status',
            'meta_description',
            'tags',
            'language',
            'x',
            'y',
            'width',
            'height',
        )

        exclude = ('header_image_resized',)
        widgets = {
            'header_image_orig': forms.FileInput,
        }

    def save(self, commit=True):
        instance = super(BlogPostForm, self).save(commit=False)

        if self.has_changed() and all(
                str(value) not in ['', None, 'None'] for value in [
                    self.cleaned_data.get('x'),
                    self.cleaned_data.get('y'),
                    self.cleaned_data.get('width'),
                    self.cleaned_data.get('height')
                ]
        ):
            dimension = (1920, 1440)
            image_field_orig = 'header_image_orig'
            image_field_resized = 'header_image_resized'

            return self.save_form(self,
                                  commit=commit,
                                  image_field_orig=image_field_orig,
                                  image_field_resized=image_field_resized,
                                  resize_dimension=dimension)

        if commit:
            instance.save()

        return instance
