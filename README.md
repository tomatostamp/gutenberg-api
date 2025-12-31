## Gutenberg API
A simple API to query and access books from the Project Gutenberg data dump.
The API supports filtering, pagination, sorting by popularity and returns JSON responses.

### Response details: 
+ title
+ author
+ genre (can be substituted by subjects)
+ language
+ subjects
+ bookshelves
+ download links for available formats (MIME types)

### Dependencies
+ Python (Flask, SQLAlchemy)
+ MySQL (Project Gutenberg dump)

### Run
```bash
python app.py
```
