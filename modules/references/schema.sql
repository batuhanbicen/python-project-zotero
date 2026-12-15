-- Person 1 owns this schema. "refs" is used because REFERENCES is a SQL keyword.
CREATE TABLE IF NOT EXISTS refs (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    authors TEXT NOT NULL DEFAULT '[]',
    year INTEGER CHECK (year IS NULL OR year > 0),
    source_type TEXT NOT NULL DEFAULT 'article' CHECK (source_type IN ('article', 'book')),
    doi TEXT COLLATE NOCASE UNIQUE CHECK (doi IS NULL OR length(trim(doi)) > 0),
    journal TEXT NOT NULL DEFAULT '',
    publisher TEXT NOT NULL DEFAULT '',
    volume TEXT NOT NULL DEFAULT '',
    issue TEXT NOT NULL DEFAULT '',
    pages TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL DEFAULT '',
    abstract TEXT NOT NULL DEFAULT '',
    is_favorite INTEGER NOT NULL DEFAULT 0 CHECK (is_favorite IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
