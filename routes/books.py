from flask import Blueprint, request, jsonify
from sqlalchemy import text
from models import engine

books_bp = Blueprint("books", __name__)

@books_bp.get("/books")
def get_books():
    
    page = int(request.args.get("page", 1))
    limit = 25
    offset = (page - 1) * limit

    ids = request.args.get("id")
    languages = request.args.get("language")
    mime = request.args.get("mime")
    topic = request.args.get("topic")
    author = request.args.get("author")
    title = request.args.get("title")

    
    where_clauses = []
    params = {}

    if ids:
        id_list = [i.strip() for i in ids.split(",")]
        where_clauses.append(f"b.gutenberg_id IN ({', '.join([str(i) for i in id_list])})")

    if languages:
        lang_list = [f"'{l.strip()}'" for l in languages.split(",")]
        where_clauses.append(f"l.code IN ({', '.join(lang_list)})")

    if author:
        where_clauses.append("LOWER(a.name) LIKE :author")
        params["author"] = f"%{author.lower()}%"

    if title:
        where_clauses.append("LOWER(b.title) LIKE :title")
        params["title"] = f"%{title.lower()}%"

    if topic:
        where_clauses.append("(LOWER(s.name) LIKE :topic OR LOWER(bs.name) LIKE :topic)")
        params["topic"] = f"%{topic.lower()}%"

    
    query_text = """
        SELECT 
            b.id,
            b.gutenberg_id,
            b.title,
            b.download_count,
            COALESCE(GROUP_CONCAT(DISTINCT a.name SEPARATOR ', '), '') AS authors,
            COALESCE(GROUP_CONCAT(DISTINCT l.code SEPARATOR ', '), '') AS languages,
            COALESCE(GROUP_CONCAT(DISTINCT s.name SEPARATOR ', '), '') AS subjects,
            COALESCE(GROUP_CONCAT(DISTINCT bs.name SEPARATOR ', '), '') AS bookshelves
        FROM books_book b
        LEFT JOIN books_book_authors ba ON b.id = ba.book_id
        LEFT JOIN books_author a ON ba.author_id = a.id
        LEFT JOIN books_book_languages bl ON b.id = bl.book_id
        LEFT JOIN books_language l ON bl.language_id = l.id
        LEFT JOIN books_book_subjects bsj ON b.id = bsj.book_id
        LEFT JOIN books_subject s ON bsj.subject_id = s.id
        LEFT JOIN books_book_bookshelves bb ON b.id = bb.book_id
        LEFT JOIN books_bookshelf bs ON bb.bookshelf_id = bs.id
        LEFT JOIN books_format f ON b.id = f.book_id
    """

    if where_clauses:
        query_text += " WHERE " + " AND ".join(where_clauses)

    query_text += " GROUP BY b.id ORDER BY b.download_count DESC LIMIT :limit OFFSET :offset"
    params["limit"] = limit
    params["offset"] = offset

    query = text(query_text)

    with engine.connect() as conn:
        rows = conn.execute(query, params).mappings().all()

        books = []
        for r in rows:
            authors = r['authors'].split(', ') if r['authors'] else []
            languages = r['languages'].split(', ') if r['languages'] else []
            subjects = r['subjects'].split(', ') if r['subjects'] else []
            bookshelves = r['bookshelves'].split(', ') if r['bookshelves'] else []

            fmt_query = text("SELECT mime_type, url FROM books_format WHERE book_id = :book_id")
            formats = conn.execute(fmt_query, {"book_id": r["id"]}).mappings().all()
            if mime:
                mime_list = [m.strip().lower() for m in mime.split(",")]
                formats = [f for f in formats if f['mime_type'].lower() in mime_list]
            formats = [{"mime": f["mime_type"], "url": f["url"]} for f in formats]

           
            book = {
                "title": r['title'],
                "authors": authors,
                "genre": [],        
                "languages": languages,
                "subjects": subjects,
                "bookshelves": bookshelves,
                "formats": formats
            }

            books.append(book)


    return jsonify({
        "count": len(books),
        "page": page,
        "per_page": limit,
        "results": books
    })
