from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from database import get_db
import auth
import models

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = auth.decode_access_token(token)
    if payload is None:
        raise credentials_exception
    user_id: str = payload.get("sub")
    if user_id is None:
        raise credentials_exception
    
    user = db.query(models.User).filter(models.User.id == int(user_id)).first()
    if user is None:
        raise credentials_exception
    return user

def get_current_hr(current_user: models.User = Depends(get_current_user)):
    if current_user.role != models.RoleEnum.HR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operation permitted for HR only"
        )
    return current_user

def get_current_candidate(current_user: models.User = Depends(get_current_user)):
    if current_user.role != models.RoleEnum.CANDIDATE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operation permitted for CANDIDATE only"
        )
    return current_user

def get_current_employee(current_user: models.User = Depends(get_current_user)):
    if current_user.role != models.RoleEnum.EMPLOYEE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operation permitted for EMPLOYEE only"
        )
    return current_user

def get_current_manager(current_user: models.User = Depends(get_current_user)):
    if current_user.role != models.RoleEnum.MANAGER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operation permitted for MANAGER only"
        )
    return current_user
