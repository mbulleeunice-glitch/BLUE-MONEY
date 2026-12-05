from app.utils.errors import ApiError


def test_health_endpoint_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_unknown_route_returns_json_error(client):
    response = client.get("/unknown")

    assert response.status_code == 404
    assert response.get_json() == {
        "error": {
            "code": "NOT_FOUND",
            "message": "Ressource introuvable.",
        }
    }


def test_method_not_allowed_returns_json_error(client):
    response = client.post("/health")

    assert response.status_code == 405
    assert response.get_json() == {
        "error": {
            "code": "METHOD_NOT_ALLOWED",
            "message": "Methode HTTP non autorisee.",
        }
    }


def test_application_error_returns_json_error(app, client):
    @app.get("/test-api-error")
    def test_api_error():
        raise ApiError("VALIDATION_ERROR", "Donnees invalides.", 422)

    response = client.get("/test-api-error")

    assert response.status_code == 422
    assert response.get_json() == {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Donnees invalides.",
        }
    }
