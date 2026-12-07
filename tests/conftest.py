import pytest
from backend import StudyCards


# Создаем временную базу данных для тестов
@pytest.fixture
def app(tmp_path):
    database = tmp_path / 'test.db'
    application = StudyCards(database=database)

    yield application

    # Закрываем соединение с базой данных
    application.db.close()
