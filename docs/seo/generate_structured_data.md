# Search Engine Optimization: Structured Data

## Overview

This document describes two methods for generating [JSON-LD](https://developers.google.com/search/docs/appearance/structured-data/intro-structured-data) structured data:

* **Blog Posts:** Uses [schema.org BlogPosting](https://schema.org/BlogPosting).
* **Dinners (Events):** Uses [schema.org Event](https://schema.org/Event).

Structured data enhances content’s visibility in search engines and enables rich results.

---

## 1. Blog Post Structured Data

**Method:** `get_structured_data()`

**Purpose:**
Generates a JSON-LD object describing a blog post, including key SEO fields for Google and other search engines.

**Example Usage:**

```python
json_ld = blog_instance.get_structured_data()
```

**Output fields:**

| Field            | Description                       | Example Value                                                    |
| ---------------- | --------------------------------- | ---------------------------------------------------------------- |
| @context         | Schema.org context                | "[https://schema.org/](https://schema.org/)"                     |
| @type            | Content type                      | "blogPosting"                                                    |
| headline         | Blog post title                   | "How to Cook the Perfect Pasta"                                  |
| author           | Author’s first name               | {"@type": "Person", "name": "Alice"}                             |
| image            | Header image URL                  | "[https://example.com/image.jpg](https://example.com/image.jpg)" |
| dateModified     | Last updated date (ISO)           | "2024-07-29T12:00:00"                                            |
| description      | Meta description (HTML-escaped)   | "Tips for making pasta..."                                       |
| articleBody      | Main content (HTML-escaped)       | "Step 1: Boil water..."                                          |
| readingTime      | Estimated reading time in minutes | "3 Minutes"                                                      |
| publisher        | Organization publishing the post  | {"@type": "Organization", "name": "Food Nomad"}                  |
| mainEntityOfPage | Canonical URL for the blog post   | {"@type": "WebPage", "@id": "/post/1"}                           |
| keywords         | List of keywords/tags             | "cooking, pasta, recipes"                                        |
| articleSection   | Section of the site               | "Blog"                                                           |
| inLanguage       | Language code                     | "en"                                                             |

**Sample output:**

```json
{
  "@context": "https://schema.org/",
  "@type": "blogPosting",
  "headline": "How to Cook the Perfect Pasta",
  "author": { "@type": "Person", "name": "Alice" },
  "image": "https://example.com/image.jpg",
  "dateModified": "2024-07-29T12:00:00",
  "description": "Tips for making pasta...",
  "articleBody": "Step 1: Boil water...",
  "readingTime": "3 Minutes",
  "publisher": { "@type": "Organization", "name": "Food Nomad" },
  "mainEntityOfPage": { "@type": "WebPage", "@id": "/post/1" },
  "keywords": "cooking, pasta, recipes",
  "articleSection": "Blog",
  "inLanguage": "en"
}
```

---

## 2. Dinner (Event) Structured Data

**Method:** `get_structured_data()`

**Purpose:**
Generates a JSON-LD object describing a dinner event with recurring schedules and location, ready for embedding in event-rich snippets.

**Example Usage:**

```python
json_ld = dinner_instance.get_structured_data()
```

**Output fields:**

| Field         | Description                                  | Example Value                              |
| ------------- | -------------------------------------------- | ------------------------------------------ |
| @context      | Schema.org context                           | "[https://schema.org](https://schema.org)" |
| @type         | Content type                                 | "Event"                                    |
| name          | Name of the dinner event                     | "Italian Night"                            |
| startDate     | Start date (UTC, ISO format)                 | "2024-07-30"                               |
| endDate       | End date (UTC, ISO format) (3 months ahead)  | "2024-10-28"                               |
| eventSchedule | Schedule info with recurring days/times      | see below                                  |
| location      | Place and address details                    | see below                                  |
| description   | Description of the dinner                    | "An Italian feast..."                      |
| image         | List of dinner-related image URLs            | \[ ... ]                                   |
| organizer     | Host/organizer info with profile image & URL | see below                                  |

**Sample output:**

```json
{
  "@context": "https://schema.org",
  "@type": "Event",
  "name": "Italian Night",
  "startDate": "2024-07-30",
  "endDate": "2024-10-28",
  "eventSchedule": [
    {
      "@type": "Schedule",
      "repeatFrequency": "P1W",
      "byDay": [
        {
          "@type": "DayOfWeek",
          "name": "Monday",
          "startTime": "18:00"
        },
        {
          "@type": "DayOfWeek",
          "name": "Wednesday",
          "startTime": "19:00"
        }
      ]
    }
  ],
  "location": {
    "@type": "Place",
    "name": "Alice's dining venue",
    "address": {
      "@type": "PostalAddress",
      "addressLocality": "Berlin",
      "addressRegion": "Berlin",
      "postalCode": "10115",
      "addressCountry": "DE"
    }
  },
  "description": "A multi-course Italian feast with wine pairing.",
  "image": [
    "https://example.com/dinner1.jpg",
    "https://example.com/dinner2.jpg"
  ],
  "organizer": {
    "@type": "Person",
    "name": "Alice",
    "image": "https://example.com/profile.jpg",
    "url": "/users/42"
  }
}
```

**Notes on fields:**

* `eventSchedule.byDay`: Dynamically generated based on all dinner schedules, including day name and start time.
* `location.address`: Uses venue details (city, country, ZIP).
* `image`: Lists all related dinner/menu/course images.
* `organizer.url`: Uses Django `reverse` for the user profile.
* Dates use UTC, ISO format.
* `repeatFrequency` is set to weekly ("P1W"); adjust if you support different intervals.

---

## Integration

To embed the structured data, insert the JSON-LD output in your template:

```html
<script type="application/ld+json">
{{ json_ld|safe }}
</script>
```

---

## Future Improvements

* **Dynamic repeatFrequency:**
  Make the `repeatFrequency` field in the event schema dynamic based on the actual event schedule.

* **Add capacity and ticketing:**
  Include `maximumAttendeeCapacity` and `offers` (e.g., ticket price, reservation URL, availability) to support events with booking/ticket sales.

* **Menu details for dinners:**
  Add featured dishes or a link to the menu in the dinner schema for more informative rich results.

* **Support publisher logos and additional branding:**
  Add a `logo` property to the `publisher` in blog schema for improved branding and rich card display.

* **Author/organizer profile links:**
  Add author and organizer profile URLs where available (`author.url`, `organizer.url`).

* **Reviews and ratings:**
  Include `review` or `aggregateRating` in event or blog schema if guest or reader reviews are collected.

* **Geo coordinates:**
  Add `latitude` and `longitude` in the event location for better local search results.

* **Event status:**
  Support the `eventStatus` property (e.g., Scheduled, Cancelled, Postponed).

* **Language and internationalization:**
  Ensure `inLanguage` is set appropriately for multilingual content.

* **Date published (blogs):**
  Add a `datePublished` property to the blog schema.

* **Breadcrumbs:**
  Add a [BreadcrumbList](https://schema.org/BreadcrumbList) schema to support enhanced navigation in search results.

* **Category/tags:**
  Use `articleSection`, custom tags, or event category fields for richer context.

* **Schema validation & automated tests:**
  Create unit tests to ensure all structured data outputs are:

  * Valid JSON
  * Contain required schema fields
  * Compatible with [schema.org](https://schema.org) specifications
  * Optionally validated with Google’s Rich Results Test
