from rest_framework import authentication


class SessionAuthentication(authentication.SessionAuthentication):
    """Also checks the CSRF token of every request that changes something."""

    def authenticate_header(self, request):
        return "Session"  # without this, a signed-out visitor gets 403 instead of 401
