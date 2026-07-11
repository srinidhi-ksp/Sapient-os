"""
Sapient OS — Authentication Dependency
Verifies Supabase JWT tokens using JWKS (ES256 / ECC P-256).

Your Supabase project uses ECC (P-256) signing keys.
This means tokens are signed with a private key inside Supabase
and verified using a public key fetched from the JWKS endpoint.

JWKS endpoint:
  https://your-project.supabase.co/auth/v1/.well-known/jwks.json

Flow:
  1. Client sends: Authorization: Bearer <token>
  2. We read the token header to get the key ID (kid)
  3. We fetch the public key from JWKS that matches this kid
  4. We verify the token signature using that public key
  5. We extract user_id (sub) and email from the token payload
  6. We return { user_id, email } to the route handler

Usage in any protected route:
  @router.get("/something")
  def my_route(current_user: dict = Depends(get_current_user)):
      user_id = current_user["user_id"]
      email   = current_user["email"]
"""

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from app.config.settings import settings

# Tells FastAPI to read "Authorization: Bearer <token>" from headers
bearer_scheme = HTTPBearer()

# Module-level cache for JWKS keys
# Fetched once on first request, reused for all subsequent requests
# This avoids a network call on every single API request
_jwks_cache: dict | None = None


def _fetch_jwks() -> dict:
    """
    Fetches the JSON Web Key Set from your Supabase project.

    The JWKS contains the public key that corresponds to
    the private key Supabase uses to sign JWT tokens.

    We cache the result so we only fetch it once per
    server lifetime, not on every request.
    """
    global _jwks_cache

    if _jwks_cache is not None:
        return _jwks_cache

    jwks_url = f"{settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json"

    try:
        response = httpx.get(jwks_url, timeout=10.0)
        response.raise_for_status()
        _jwks_cache = response.json()
        return _jwks_cache

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service timeout. Please try again."
        )
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Authentication service error: {e.response.status_code}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to load authentication keys."
        )


def _get_public_key_for_token(token: str) -> dict:
    """
    Reads the key ID (kid) from the token header,
    then finds the matching public key in JWKS.

    Every JWT has a header that says which key was used to sign it.
    We use the kid to find the exact public key to verify with.
    """
    try:
        # Read the header WITHOUT verifying the signature yet
        # We need the kid to know which public key to use
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")
        alg = unverified_header.get("alg")

        if not kid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing key identifier.",
                headers={"WWW-Authenticate": "Bearer"}
            )

        # Fetch the JWKS (from cache after first request)
        jwks = _fetch_jwks()

        # Find the public key that matches this token's kid
        for key in jwks.get("keys", []):
            if key.get("kid") == kid:
                return key, alg

        # If we get here, no matching key was found
        # This could mean the token is from a rotated key
        # Clear the cache and try fetching fresh JWKS once
        global _jwks_cache
        _jwks_cache = None
        jwks = _fetch_jwks()

        for key in jwks.get("keys", []):
            if key.get("kid") == kid:
                return key, alg

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token. Please login again.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token. Please login again.",
            headers={"WWW-Authenticate": "Bearer"}
        )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
) -> dict:
    """
    Main dependency function used by all protected routes.

    Verifies the JWT token and returns the authenticated user's info.

    Returns:
        dict with keys:
          - user_id : str  (Supabase auth.users UUID)
          - email   : str  (user's email address)

    Raises:
        401 — if token is missing, invalid, or expired
        403 — if Authorization header is not provided at all
    """
    token = credentials.credentials

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token. Please login again.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        # Get the correct public key for this token
        public_key, alg = _get_public_key_for_token(token)

        # Determine algorithm — default to ES256 for ECC keys
        algorithm = alg if alg else "ES256"

        # Verify and decode the token
        payload = jwt.decode(
            token,
            public_key,
            algorithms=[algorithm],
            options={"verify_aud": False}
        )

        # Extract user identity from token payload
        user_id: str = payload.get("sub")
        email: str = payload.get("email")

        if user_id is None:
            raise credentials_exception

        return {
            "user_id": user_id,
            "email": email
        }

    except JWTError:
        raise credentials_exception
    except HTTPException:
        raise
    except Exception:
        raise credentials_exception