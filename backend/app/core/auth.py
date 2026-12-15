from fastapi import HTTPException, status, Header, Depends
from typing import Optional
from jose import JWTError, jwt
from .logging import get_logger
from ..utils.config import settings

logger = get_logger(__name__)

# Use standard HS256 algorithm for JWT
ALGORITHM = "HS256"

async def get_current_admin_user(authorization: Optional[str] = Header(None)) -> dict:
    """
    Decodes and validates the JWT token in the Authorization header.
    Requires a valid JWT token with 'admin' role.
    """
    if not authorization or not authorization.startswith("Bearer "):
        logger.warning("Unauthenticated access attempt")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = authorization.split(" ")[1]
    try:
        # Decode the token using the settings secret key
        secret_key = settings.SECRET_KEY.get_secret_value()
        payload = jwt.decode(token, secret_key, algorithms=[ALGORITHM])
        
        user_id: str = payload.get("sub")
        role: str = payload.get("role")
        
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing subject",
                headers={"WWW-Authenticate": "Bearer"},
            )
            
        if role != "admin":
            logger.warning(f"Unauthorized admin access attempt by user: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin privileges required",
            )
            
        return {"user_id": user_id, "role": role}
        
    except JWTError as e:
        logger.warning(f"JWT validation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

