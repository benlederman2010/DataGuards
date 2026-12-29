from sqlalchemy import create_engine

from user_operations import create_user, authenticate


def register(username: str, password: str):
    # 1. לבדוק ששם המשתמש והסיסמה תקינים
    try:
        create_user(username, password)
        return True, "OK"
    except ValueError as e:
        if str(e) == "Username already exists":
            return False, "USERNAME_EXISTS"
        else:
            return False, "INVALID_REQUEST"

def login(username: str, password: str):
    user_id = authenticate(username, password)
    if user_id is None:
        return False, "INVALID_CREDENTIALS"
    else:
        return True, user_id
