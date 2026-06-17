from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
import random
import string

from database import engine, Base, get_db
from cache import LRUCache
import models

Base.metadata.create_all(bind=engine)

app = FastAPI()

url_cache = LRUCache(capacity=100)

class URLRequest(BaseModel):
    url: str

def generate_short_code(length: int = 6) -> str:
    chars = string.ascii_letters + string.digits
    return "".join(random.choices(chars, k=length))

@app.post("/shorten")
def shorten_url(request: URLRequest, db: Session = Depends(get_db)):
    code = generate_short_code()
    while db.query(models.URL).filter(models.URL.short_code == code).first():
        code = generate_short_code()

    new_url = models.URL(short_code=code, original_url=request.url)
    db.add(new_url)
    db.commit()
    db.refresh(new_url)

    return {"short_code": code, "original_url": request.url}

@app.get("/urls")
def list_urls(db: Session = Depends(get_db)):
    return db.query(models.URL).all()

@app.get("/{code}")
def redirect_url(code: str, db: Session = Depends(get_db)):
    cached_url = url_cache.get(code)
    if cached_url != -1:
        return {"original_url": cached_url, "source": "cache"}

    url_entry = db.query(models.URL).filter(models.URL.short_code == code).first()
    if not url_entry:
        raise HTTPException(status_code=404, detail="Short code not found")

    url_cache.put(code, url_entry.original_url, ttl=60)
    return {"original_url": url_entry.original_url, "source": "db"}

@app.delete("/{code}")
def delete_url(code: str, db: Session = Depends(get_db)):
    url_entry = db.query(models.URL).filter(models.URL.short_code == code).first()
    if not url_entry:
        raise HTTPException(status_code=404, detail="Short code not found")
    db.delete(url_entry)
    db.commit()
    url_cache.delete(code)
    return {"detail": "Deleted"}