# CompositeFormSetManager

Orchestrates a parent model form and multiple (possibly nested) child formsets.  
Supports arbitrarily deep nesting for complex form data relationships.

---

## What is it?

`CompositeFormSetManager` lets you create/edit a parent Django model (e.g., `Menu`) along with child formsets (e.g., `MenuPictureFormset`, `MenuItemFormset`) and **nested/grandchild** formsets (e.g., `CoursePictureFormset`) in a single, atomic operation—**even if none of the objects exist yet**.

---

## Basic Usage

```python
manager = CompositeFormSetManager(
    data=request.POST or None,
    files=request.FILES or None,
    instance=my_menu_instance,  # or None for creation
    parent_form_class=MenuForm,
    child_formsets={
        "menu_pictures": {
            "formset_class": MenuPictureFormset,
            "fk_field": "menu"
        },
        "menu_items": {
            "formset_class": MenuItemFormset,
            "fk_field": "menu",
            "order_field": "course_position",
            "nested": {
                "course_pictures": {
                    "formset_class": CoursePictureFormset,
                    "fk_field": "course"
                }
            }
        }
    },
    request=request,  # pass the request for user context in forms if needed
)
```

## Formset Config Structure
A `child_formsets` dict looks like:

```python
child_formsets = {
    "menu_pictures": {
        "formset_class": MenuPictureFormset,
        "fk_field": "menu",
    },
    "menu_items": {
        "formset_class": MenuItemFormset,
        "fk_field": "menu",
        "order_field": "course_position",
        "nested": {
            "course_pictures": {
                "formset_class": CoursePictureFormset,
                "fk_field": "course"
            }
        }
    }
}
```
### Required Keys
- formset_class (class): The `ModelFormSet` or `InlineFormSet` class you want to use for this child.
- fk_field (string): The name of the `ForeignKey` on the child model that links to the parent model.
(e.g., `menu` if each `MenuItem` has a `menu = models.ForeignKey(Menu, ...)`)

### Optional Keys

- order_field (string): Field to use for ordering children, when FormSet is set to `can_order = True`
- nested (dict): A dictionary of nested (grandchild) formset configs. Each key is a label for the nested set, and each value is another config dict (same schema as above), e.g.:

```python
"nested": {
    "course_pictures": {
        "formset_class": CoursePictureFormset,
        "fk_field": "course"
    }
}
```

- related_fk_actions (dict):
Special config for handling related objects via a ForeignKey (e.g., for allowing “add or update course from menu item form” patterns).
Keys are ForeignKey names; values are config dicts with these keys:

    - action: What to do with the related object? Options:
      - auto: Create new or update based on form flag/pk.
      - always_update: Always create or update child instances.
      - use_existing: Read only. Never create or update child instances.
      - always_create: Always create child instances.

- form_flag_field: Name of boolean form field to use for per-form "should update" logic.
- creation_field: Name of field to use as the creation trigger (usually "name" or similar).
- form_data_prefix: Prefix for related object fields in the form (default: fk_field + "_")


## Creating FormSets in `forms.py`
Django’s `modelformset_factory` and `inlineformset_factory` are the most common ways to create `ModelFormSets` for use with `CompositeFormSetManager`.

When using `CompositeFormSetManager`, you typically need:

- ModelForm (for per-form logic, like custom fields and clean methods)
- A modelformset_factory call to create the actual formset class
- optional: BaseModelFormSet (for passing additional context such as request to each form)

Example:

```python
class MenuItemForm(forms.ModelForm):
    extra_field_1 = forms.BooleanField(initial=False, required=False)
    extra_field_2 = forms.ChoiceField(choices=MenuItem.CourseType.choices, required=False)
    extra_field_3 = forms.CharField(max_length=200, required=False)

    class Meta:
        model = MenuItem
        fields = '__all__'
        exclude = ('menu', 'course_position')
        widgets = {'fk_field_1': forms.HiddenInput()}

    def __init__(self, *args, **kwargs):
       # when passing arguments to the form, Custom BaseModelFormSet is needed!
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)
        self.fields['course'].required = False

    def clean(self):
        cleaned = super().clean()
        # ... (your validation logic for course creation)
        return cleaned
```

Custom `BaseModelFormSet` to add extra arguments.
```python
class KwargsPassingBaseFormSet(BaseModelFormSet):
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)

    def get_form_kwargs(self, index):
        kwargs = super().get_form_kwargs(index)
        kwargs['request'] = self.request
        return kwargs
```
Building the formset for the `CompositeFormSetManager`:
```python
MenuItemFormset = modelformset_factory(
    MenuItem,
    form=MenuItemForm,
    formset=KwargsPassingBaseFormSet,
    extra=0,
    can_order=True,
    can_delete=True,
    max_num=13,
)
```

## Example: Typical Workflow

```python
if request.method == "POST":
    manager = CompositeFormSetManager(...)
    if manager.is_valid():
        menu = manager.save()
        return redirect('menus:detail', pk=menu.pk)
else:
    manager = CompositeFormSetManager(...)
```

Then in your template, render:
- manager.parent_form
- Each formset in manager.child_formsets.values()
- Any nested formsets via form.nested_formsets

## Validation & Saving

- is_valid() – Checks parent form and all (nested) child formsets recursively.
- save() – Saves everything in a single transaction (using @transaction.atomic).
- Handles creating new parent/children/grandchildren in the correct order.

## Advanced: Related FK Actions

Supports complex logic for ForeignKey relationships.
You can configure related_fk_actions for things like:

- auto-create related objects
- update if a flag is set in the form
- use existing by PK

Example:
```python
"related_fk_actions": {
    "course": {
        "action": "auto",  # or "always_update", "always_create", "use_existing"
        "form_flag_field": "update_course",
        "creation_field": "course_name"
    }
}
```

See the method docstring for `_handle_related_fk_actions` for more details.

Error Handling

- All validation and save are atomic—no partial DB changes.
- `manager.errors` returns a recursive error dict for displaying errors per form and formset.

## Debugging

Call `manager.debug_structure()` to print the current nested formset structure, prefixes, and form states for troubleshooting complex forms.

## Design Notes & Best Practices
- All business logic is in the manager—keeps your views clean.
- Handles both create and edit flows (instance or no instance).
- Only passes a queryset or instance to a formset when required by its API.
- Recursion for validation, saving, and error collection—arbitrary depth supported.

## Important Notes
- All fk_field, order_field, and related_fk_actions must match your actual model fields.
- For nested formsets, make sure each intermediate object (parent, child, grandchild) can be constructed from the provided data or defaults.

## See Also

[Django’s Inline Formsets](https://docs.djangoproject.com/en/dev/topics/forms/modelforms/#inline-formsets) 
[Django ModelFormSet Docs](https://docs.djangoproject.com/en/dev/topics/forms/modelforms/#model-formsets) 


    

---
**Author:** Adrian Nagy

