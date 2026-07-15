import re
import os
from typing import Optional

def is_superadmin(email: str) -> bool:
    """Helper untuk mengecek apakah email user adalah Superadmin yang didefinisikan di .env"""
    return email == os.getenv("SUPERADMIN_EMAIL")

def validate_password_strength(password: str) -> Optional[str]:
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password):
        return "Password must contain at least one letter."
    if not re.search(r"[0-9]", password):
        return "Password must contain at least one number (not letters only)."
    return Nones