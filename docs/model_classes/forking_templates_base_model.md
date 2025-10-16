# Forkable Models

## **1. Core Principles**

* **Template/Instance Separation:**
  Distinguish between *public templates* (global, reusable) and *user-owned instances* (copied/forked from templates).
* **Attribution:**
  Track origins for all forked/derived instances.
* **Customizable Assets:**
  Allow user to personalize (images/text).
* **Reusable Logic:**
  Base abstract models/mixins for "forkable" and "picture-attachable" content.
* **Ownership/Visibility:**
  Always know who owns the instance and whether it’s public/private.

---

## **2. Key Fields & Relationships**

### **AbstractForkableModel**

* `template` (FK, self, nullable): Reference to the “source” template (if forked), or null for originals.
* `is_template` (bool): Is this a public template?
* `creator` (FK to User): Who “owns” this instance.
* `public` (bool): Is this public/discoverable?
* `attribution_text` (auto-filled): E.g. “Based on Fondue by Sanji”.

### **PictureAttachableModel**

* Generic FK to picture model (for MenuPicture, CoursePicture, etc.)
* If using one image model, use a `content_type` + `object_id` generic relation.

---

## **3. Menu Example**

```python
    from django.db import models
    from django.contrib.auth import get_user_model
    from django.conf import settings
    
    User = get_user_model()
    
    class AbstractForkableModel(models.Model):
        template = models.ForeignKey(
            'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='forks'
        )
        is_template = models.BooleanField(default=False)
        creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
        public = models.BooleanField(default=False)
        attribution_text = models.CharField(max_length=255, blank=True, default='')
    
        class Meta:
            abstract = True
    
        def save(self, *args, **kwargs):
            if self.template and not self.attribution_text:
                self.attribution_text = f"Based on {self.template}"
            super().save(*args, **kwargs)
    
        def fork(self, user):
            # Creates a forked copy for a given user (ownership transferred)
            clone = copy.copy(self)
            clone.pk = None
            clone.creator = user
            clone.template = self
            clone.is_template = False
            clone.public = False
            clone.attribution_text = f"Based on {self}"
            clone.save()
            return clone
    
    class PictureAttachableModel(models.Model):
        # Example: Attach any number of pictures
        # You can use a generic relation or explicit FKs as needed
        class Meta:
            abstract = True
    
    class Menu(AbstractForkableModel, PictureAttachableModel):
        name = models.CharField(max_length=100)
        description = models.TextField(blank=True, default='')
        # ... other menu fields ...
    
    class MenuPicture(models.Model):
        menu = models.ForeignKey(Menu, on_delete=models.CASCADE, related_name="pictures")
        image = models.ImageField(upload_to="menu_pics/")
        creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
        # ... other fields ...
```

---

## **4. Fork Workflow (Pseudocode/Views)**

* **User picks a template:**

  * Call `template.fork(request.user)` → returns user’s private copy.
* **User customizes fields, uploads picture:**

  * Any custom images override template images.
* **Show attribution:**

  * In UI: “Based on Fondue by Natschi.”

---

## **5. This Pattern Can Be Used For:**

* `Menu`, `Course`, `Dinner`, etc. (all forkable)
* `MenuPicture`, `CoursePicture`, etc. (attachable)

---

## **6. Advantages**

* **Centralizes forking logic:** One pattern for all models.
* **Easy attribution, duplicate management:** Know what was forked from what.
* **Personalization:** Every user can fully own their copy.
* **Extensible:** Add ratings, tags, etc., per fork or template.

---

## **7. (Optional) Admin/UX**

* Templates are curated and can be updated centrally.
* Users are prompted to customize after forking.
* Bulk actions possible: admin can notify, merge, or de-duplicate.

---

## **8. Example Usage**

```python
# Forking a menu for a new user
template_menu = Menu.objects.get(pk=template_id, is_template=True)
user_menu = template_menu.fork(user=request.user)
```

---

**Let me know if you want:**

* Sample admin tools (to see forks per template)
* Example for Course/CoursePicture
* Advanced: soft-deletion of user forks if the template is removed

---

> This design gives you the best mix of onboarding, user flexibility, and database quality!
