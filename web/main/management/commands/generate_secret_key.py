import secrets
import string


def generate_secret_key():
    secret_key = "".join(secrets.choice(string.digits + string.ascii_letters + string.punctuation) for i in range(100))

    return secret_key
