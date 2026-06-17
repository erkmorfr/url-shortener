# URL Shortener with LRU Cache

A REST API for shortening URLs, built with FastAPI and SQLite, featuring a custom-built LRU (Least Recently Used) cache with TTL-based expiry to reduce database load on frequently accessed URLs.

## Architecture

```
Client → FastAPI → LRU Cache (in-memory) → SQLite (persistent storage)
```
On a `GET /{code}` request, the cache is checked first. On a cache hit, the response is served immediately without touching the database. On a cache miss, the database is queried, and the result is stored in the cache (with a 60-second TTL) for subsequent requests. Writes (`DELETE`) invalidate the corresponding cache entry to prevent stale data.

## Why a custom cache?

The LRU cache is implemented from scratch using a hashmap (for O(1) lookups) combined with a doubly linked list (for O(1) reordering on access), rather than relying on Python's built-in `OrderedDict` or `functools.lru_cache`. This was a deliberate choice to demonstrate the underlying data structure mechanics rather than abstracting them away.

- **Get/Put/Evict**: O(1) time complexity
- **TTL support**: lazy expiry — checked on access, not via a background sweep (a documented tradeoff; see Limitations)

## Endpoints

| Method | Endpoint | Description |
|--------|----------|--------------|
| POST | `/shorten` | Create a short code for a given URL |
| GET | `/{code}` | Retrieve the original URL (cache-first) |
| GET | `/urls` | List all shortened URLs |
| DELETE | `/{code}` | Delete a shortened URL |

## Setup & Run

```bash
python3 -m venv venv
source venv/bin/activate
pip install fastapi "uvicorn[standard]" sqlalchemy pytest httpx
uvicorn main:app --reload
```

Visit `http://127.0.0.1:8000/docs` for interactive API documentation.

## Running Tests

```bash
pytest -v
```

Tests use a separate SQLite database (`test.db`) via FastAPI dependency overriding, isolated from the main application database.

## Limitations

- TTL expiry is lazy (checked only on access), so expired-but-unaccessed entries are not actively cleaned up. A production system would pair this with a periodic background sweep.
- Cache is in-process and single-instance; would need to be replaced with a shared external cache (e.g., Redis) in a multi-server deployment.
