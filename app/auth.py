import os
from typing import Optional

import jwt
from fastapi import Header, HTTPException, status


JWT_ACCESS_SECRET = os.getenv("JWT_ACCESS_SECRET", "")
JWT_ISSUER = os.getenv("JWT_ISSUER", "Dartoo")
JWT_ALGORITHM = "HS256"


class AuthenticatedUser(dict):
    @property
    def user_id(self) -> str:
        return self["user_id"]

    @property
    def username(self) -> str:
        return self["username"]

    @property
    def email(self) -> str:
        return self["email"]


def require_authenticated_user(
    authorization: Optional[str] = Header(default=None),
) -> AuthenticatedUser:
    if not JWT_ACCESS_SECRET:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="JWT_ACCESS_SECRET is not configured",
        )

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token"
        )

    try:
        token = authorization.split(" ", 1)[1].strip()
        payload = jwt.decode(
            token,
            JWT_ACCESS_SECRET,
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            options={"require": ["sub", "exp", "iss"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired"
        ) from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token"
        ) from exc

    email = str(payload.get("sub") or "").strip()
    username = str(payload.get("nickname") or email).strip()
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing subject in token"
        )

    return AuthenticatedUser(user_id=email, username=username, email=email)
