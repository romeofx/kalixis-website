DROP TABLE IF EXISTS contacts;

CREATE TABLE contacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    message TEXT NOT NULL,
    ip TEXT,                           -- Store visitor IP
    source TEXT DEFAULT 'contact',     -- Form or chatbot
    status TEXT DEFAULT 'new',         -- new / read / responded
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
