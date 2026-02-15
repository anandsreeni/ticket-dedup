import hashlib

# simple user database (for demo / academic project)
# password is stored as hash
USERS = {
    "admin": {
        "password": "admin123",
        "role": "admin"
    },
    "jio": {
        "password": "jio123",
        "role": "jio"
    },
    "airtel": {
        "password": "airtel123",
        "role": "airtel"
    },
    "bsnl": {
        "password": "bsnl123",
        "role": "bsnl"
    }
}


def authenticate(username: str, password: str):
    if username not in USERS:
        return None

    if USERS[username]["password"] == password:
        return USERS[username]["role"]

    return None
