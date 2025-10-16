# Django Custom Management Commands

## Initial Setup

### 1. `populate_review_attributes`

* **Module:** `rating_system`
* **Description:**
  Populates default review attributes for the rating system.
* **Usage:**

  ```bash
  python manage.py populate_review_attributes
  ```

### 2. `seed_mock_data`

* **Module:** `main`
* **Description:**
  Seeds the database with mock users, menus, dinners, addresses, and related data for development & testing.
* **Usage:**

  ```bash
  python manage.py seed_mock_data
  ```

---

## Security

### 1. `generate_secret_key`

* **Module:** `main`
* **Description:**
  Generates a random Django `SECRET_KEY` (100 chars, letters, digits, punctuation) for use in environment variables or settings.
* **Usage:**
  *Not a Django management command, but a utility function.*
  Use in Python shell:

  ```python
  from main.management.commands.generate_secret_key import generate_secret_key
  print(generate_secret_key())
  ```

  *Or refactor as a management command for direct CLI use if desired.*

---

## Internationalization (i18n)

### 1. `migrate_translatable_fields`

* **Module:** `main`
* **Description:**
  For all models using `__translatable_fields__`, copies the value from the original field to the default language translation field (e.g., copies `name` to `name_en`).
* **Usage:**

  ```bash
  python manage.py migrate_translatable_fields
  ```

### 2. `translate_translatable_fields`

* **Module:** `main`
* **Description:**
  Uses DeepL to auto-translate all empty translation fields for all models using `__translatable_fields__`.
  Only translates if the field is empty.
* **Usage:**

  ```bash
  python manage.py translate_translatable_fields
  ```

---

## System

### 1. `wait_for_db`

* **Module:** `main`
* **Description:**
  Blocks until the database is available. Useful for Docker Compose or CI/CD startup.
* **Usage:**

  ```bash
  python manage.py wait_for_db
  ```

---

## Quick Reference Table

| Command                          | Module         | Purpose                                        |
| -------------------------------- | -------------- | ---------------------------------------------- |
| populate\_review\_attributes     | rating\_system | Populate review attributes for ratings         |
| seed\_mock\_data                 | main           | Seed database with test data                   |
| generate\_secret\_key (function) | main           | Generate random Django SECRET\_KEY (utility)   |
| migrate\_translatable\_fields    | main           | Migrate fields to default language translation |
| translate\_translatable\_fields  | main           | Auto-translate fields with DeepL               |
| wait\_for\_db                    | main           | Wait until database is ready (bootstrapping)   |

---

### Tips

* To see all available commands:

  ```bash
  python manage.py help
  ```

* For help on any command:

  ```bash
  python manage.py <command_name> --help
  ```
