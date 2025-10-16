from django.core.signing import TimestampSigner, BadSignature, SignatureExpired
from django.shortcuts import reverse


def generate_expiring_token(pk=None):
    signed_data = f"{pk}"
    signer = TimestampSigner()
    token = signer.sign(signed_data)

    return token


def generate_secure_link(pk=None, view_name=None):

    return f'{reverse(view_name).strip("/")}?token={generate_expiring_token(pk=pk)}'


def verify_token(token=None, max_age=None):
    """
    max_age: seconds
    token: string
    """
    data = None
    signer = TimestampSigner()
    try:
        data = signer.unsign(token, max_age=max_age)
        return data
    except (BadSignature, SignatureExpired):
        return False
