from flask import request


def init_cors(app) -> None:
    """Allow a separate browser frontend to call the API with credentials.

    Only origins listed in CORS_ORIGINS are allowed. When the list is empty,
    the API stays same-origin only (the built-in web client needs no CORS).
    """
    allowed = set(app.config.get("CORS_ORIGINS") or [])
    if not allowed:
        return

    def origin_allowed(origin: str | None) -> bool:
        return origin is not None and ("*" in allowed or origin in allowed)

    @app.before_request
    def handle_preflight():
        if request.method == "OPTIONS" and origin_allowed(request.headers.get("Origin")):
            return "", 204
        return None

    @app.after_request
    def add_cors_headers(response):
        origin = request.headers.get("Origin")
        if not origin_allowed(origin):
            return response

        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        response.headers["Access-Control-Allow-Methods"] = (
            "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        )
        existing = response.headers.get("Vary")
        if existing:
            if "Origin" not in existing:
                response.headers["Vary"] = f"{existing}, Origin"
        else:
            response.headers["Vary"] = "Origin"
        return response
