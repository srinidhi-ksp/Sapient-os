"""
Sapient OS — Supabase Client
Single source of truth for the database connection.
Import `supabase` from this file everywhere in the project.
"""

from supabase import create_client, Client
from app.config.settings import settings

supabase: Client = create_client(
    settings.SUPABASE_URL,
    settings.SUPABASE_KEY
)