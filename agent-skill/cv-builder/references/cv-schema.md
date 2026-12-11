# CV JSON schema

Every field is optional except `personal.full_name`. Empty sections are left out of the CV.
Dates are free text (`"2021-03"`, `"Mar 2021"`, `"2021"`); they are printed as given.

```json
{
  "personal": {
    "full_name": "string (required)",
    "title": "Job title shown under the name",
    "email": "", "phone": "", "city": "", "linkedin": "", "github": "", "website": "",
    "summary": "2-4 sentence professional summary",
    "photo": "path or URL to a photo (optional)",
    "birth_year": "", "nationality": "", "military_status": "", "driving_license": ""
  },
  "experience": [
    {
      "job_title": "", "company": "", "location": "",
      "start_date": "", "end_date": "", "is_current": false,
      "bullets": ["Achievement starting with an action verb", "..."]
    }
  ],
  "projects": [
    { "name": "", "technologies": "", "url": "", "description": "" }
  ],
  "education": [
    { "school": "", "degree": "", "field_of_study": "", "start_date": "", "end_date": "", "grade": "" }
  ],
  "skills": [
    { "category": "Backend", "items": ["PHP", "MySQL"] }
  ],
  "languages": [
    { "name": "English", "level": "Advanced" }
  ],
  "certifications": [
    { "name": "", "issuer": "", "date": "" }
  ],
  "interests": ["string"]
}
```

`experience[].description` (a plain string) is accepted instead of `bullets`; each line
becomes a bullet.
