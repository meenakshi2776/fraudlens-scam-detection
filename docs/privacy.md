# Privacy and security

## What is stored

| Data | When | Kept for |
| --- | --- | --- |
| Time, type, category, score, indicator titles, advice | every scan | 24 hours (`HISTORY_HOURS`) |
| Message excerpt, at most 120 characters, digits and email addresses masked, link paths removed | only with consent | 24 hours |
| Host name of a checked URL | only with consent | 24 hours |

The full message or address is never written to disk. Expired rows are deleted at startup and whenever history is read or written. SQLite's `secure_delete` overwrites removed rows.

## Streamlit version

This version writes nothing to disk. The current message, its result and the scan history stay in server memory until the session ends. Streamlit's usage statistics are turned off, though the host may keep its own visitor logs.

## Sessions

A random token in an `HttpOnly`, `SameSite=Strict` session cookie links a browser to its history. Only a SHA-256 hash of the token is stored. There are no accounts.

## Handling untrusted input

- Messages are limited to 5,000 characters, URLs to 2,048, and request bodies to 200 KB.
- Submitted links are parsed as text and never fetched. The only outbound request is a daily download of the public phishing list, which carries no user data.
- The browser inserts results as text nodes, never as HTML.
- A content security policy blocks inline scripts and third-party resources.
- Database queries are parameterised.

## Logging

Unexpected errors are logged by type and route, because exception text can contain what a user pasted. Uvicorn's access log is off in production, since history searches appear in query strings. The hosting provider may keep its own request logs.

## Known gaps

- Masking uses patterns and can miss names or addresses.
- There is no rate limiting.
- Model files use `joblib`, which can run code when loaded. Load only files you trained or trust.
