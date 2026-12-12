import pytest

from app import create_app
from app.extensions import db
from app.services.reference_data import ensure_reference_data


@pytest.fixture
def app(tmp_path):
    database_path = tmp_path / "blue_money_test.db"
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database_path.as_posix()}",
        }
    )

    with application.app_context():
        db.create_all()
        ensure_reference_data()
        db.session.commit()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()
