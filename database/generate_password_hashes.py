"""
Helper script to generate bcrypt hashes for seed data.
Run: python generate_password_hashes.py
Then paste output into seed.sql.
"""
from passlib.context import CryptContext

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")

users = [
    ("admin",      "Admin@123"),
    ("nguyenvana", "User@123"),
    ("tranthib",   "User@123"),
    ("lehoangc",   "User@123"),
    ("phamthid",   "User@123"),
    ("hoangmine",  "User@123"),
]

print("-- Bcrypt password hashes (paste into seed.sql)")
for username, raw in users:
    h = pwd.hash(raw)
    print(f"-- {username}: {raw}")
    print(f"--   Hash: {h}")
