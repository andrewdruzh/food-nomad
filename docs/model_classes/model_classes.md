# UUIDBaseModel

Base model that uses a UUID as the primary key instead of an auto-incrementing integer.

---

## Usage

Subclass `UUIDBaseModel` when defining a new model:

```python
    from main.models import UUIDBaseModel
    
    class MyNewModel(UUIDBaseModel):
        name = models.CharField(max_length=100)
```

## Notes

- The id field is automatically set using uuid4().
- The model is abstract; no table will be created for UUIDBaseModel.
- Ensures unique, non-sequential IDs for better security and merging across databases.

---
**Author:** Adrian Nagy