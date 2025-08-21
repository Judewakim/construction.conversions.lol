import httpx
import json
from datetime import datetime, timedelta
from typing import Dict, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from core.config import settings

security = HTTPBearer()

# Cache for JWKS
_jwks_cache: Optional[Dict] = None
_jwks_cache_expiry: Optional[datetime] = None


async def get_jwks() -> Dict:
    global _jwks_cache, _jwks_cache_expiry
    
    now = datetime.utcnow()
    if _jwks_cache and _jwks_cache_expiry and now < _jwks_cache_expiry:
        return _jwks_cache
    
    async with httpx.AsyncClient() as client:
        response = await client.get(settings.cognito_jwks_url)
        response.raise_for_status()
        
    _jwks_cache = response.json()
    _jwks_cache_expiry = now + timedelta(hours=1)
    return _jwks_cache


def get_signing_key(token: str, jwks: Dict) -> str:
    unverified_header = jwt.get_unverified_header(token)
    kid = unverified_header.get("kid")
    
    for key in jwks["keys"]:
        if key["kid"] == kid:
            return json.dumps(key)
    
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Unable to find appropriate key"
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, str]:
    try:
        print(f"DEBUG: Starting authentication")
        token = credentials.credentials
        print(f"DEBUG: Token received, length: {len(token)}")
        jwks = await get_jwks()
        signing_key = get_signing_key(token, jwks)
        
        print(f"DEBUG: audience={settings.cognito_audience}, issuer={settings.cognito_issuer}")
        payload = jwt.decode(
            token,
            signing_key,
            algorithms=[settings.jwt_algorithms],
            audience=settings.cognito_audience,
            issuer=settings.cognito_issuer,
            options={"verify_at_hash": False}
        )
        
        return {
            "user_id": payload["sub"],
            "email": payload.get("email", ""),
            "tenant_id": payload.get("custom:tenant_id", ""),  # placeholder
        }
        
    except JWTError as e:
        print(f"DEBUG: JWTError: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token validation failed: {str(e)}"
        )
    except Exception as e:
        print(f"DEBUG: Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token validation failed: {str(e)}"
        )