## **Document: Forking/Copying Template Logic — Frontend Requirements**

---

### **Overview**

Implement a user-friendly “fork/copy from template” workflow for **Dinner**, **Menu**, and **Course** objects. Users can start from curated templates and decide whether to make full copies (with ownership) or just reference shared content.

---

### **Core User Stories**

1. **As a user, I can browse global templates for Dinners, Menus, and Courses.**
2. **As a user, when I fork/copy a template, I am clearly informed what will be copied and what will remain linked.**
3. **As a user, I can choose to either:**

   * *Just copy the main object (e.g., Dinner),* and keep referenced Menus/Courses as shared.
   * *Or, copy the entire chain (Dinner → Menu → Courses),* so I can fully customize each part.
4. **As a user, I see clear attribution in my forked objects, indicating their origin.**
5. **As a user, I can personalize my fork (name, images, description, etc.) after copying.**

---

### **Functional Requirements**

#### **A. Browsing and Selecting Templates**

* Show public/global templates for Dinner, Menu, and Course (filterable/searchable).
* Clearly label which objects are templates (e.g., “Template by Supercook Nat”).
* Show attribution text for templates.

#### **B. Fork/Copy Workflow**

1. **User Action**

   * User clicks a “Use as template” / “Fork” button on a Dinner, Menu, or Course.
2. **Dialog/Modal**

   * Display a dialog explaining what will be copied.

     * Example:

       * “You are about to copy ‘Friday Night Dinner’ by Supercook Anna.”
       * “This Dinner uses Menu: ‘Italian Night’ and Courses: ‘Lasagna’, ‘Tiramisu’.”
       * “Would you like to…”

         * [x] Copy Dinner only (link to existing Menu/Courses)
         * [ ] Copy Dinner + Menu + all Courses (make fully personal copies)
   * (Default to "copy only Dinner", but let user check a box to copy deeper.)
3. **Confirmation**

   * After selection, show a loading indicator while the backend processes the copy.
   * On success, redirect to the edit page for the new Dinner/Menu/Course.

#### **C. Attribution Display**

* In edit and detail views, show:
  “Based on \[Template Name] by \[Original Creator]” (use `attribution_text` field from backend).

#### **D. Personalization Prompt**

* After forking, prompt user to:

  * Edit name/description
  * Change images (remind: “Make it yours! Upload a new photo.”)

#### **E. (Optional) Bulk Copy/Reference Choices**

* If a Menu or Dinner references several Courses, allow user to choose per Course:

  * “Copy this Course” or “Reference original”
* Otherwise, stick to the two global options (“copy all” or “reference all”).

---

### **API/Backend Assumptions**

* Backend provides endpoints for:

  * Listing templates (`is_template=True, public=True`)
  * Forking objects (`POST /api/menus/{id}/fork/` etc.) with a payload to specify what to copy:

    * `{ copy_menu: true, copy_courses: true }`
  * Returns new object ID(s) and attribution text.

---

### **UI Elements & Suggestions**

* **Fork Button:** Prominent on all template detail cards/pages.
* **Dialog:** Summarizes what will be copied, lets user choose depth of copy.
* **Attribution Banner:** After copy, and on detail/edit pages.
* **Personalization Prompt:** Modal, banner, or inline message after copy.

---

### **Sample UX Copy**

* **Fork button:**
  “Use as Template” / “Fork & Personalize”
* **Dialog title:**
  “Copy this Dinner/Menu/Course?”
* **Dialog content:**
  “You’re about to create your own copy of ‘Friday Night Dinner’ by Anna.
  This will let you customize all details.
  Do you want to copy the entire menu and courses, or just link to them?”
* **Confirmation button:**
  “Create my own version”

---

### **Out of Scope**

* Changing backend API logic
* Adding admin controls for template curation

---

## **Success Criteria**

* Users can easily fork/copy templates and understand what is copied vs. referenced.
* Attribution is always shown for forked content.
* Users are prompted to personalize after forking.
* No accidental template “spamming” or confusion between templates and regular content.

---

**Questions?**
Contact \[Your Name/Email] for clarification on backend expectations or UI copy.

---

Let me know if you want a Figma wireframe suggestion or API contract sketch!
