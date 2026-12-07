import json
import pytest
from unittest.mock import Mock
from transfer import preview_import


# Подготовка данных для проверки импорта
@pytest.fixture
def check_import(tmp_path):
    def check(data):
        path = tmp_path / 'test.json'
        path.write_text(
            json.dumps(data),
            encoding='utf-8'
        )

        app = Mock()
        app._file_path.return_value = str(path)
        app._ok.side_effect = lambda **values: {
            'ok': True, **values
        }
        app._err.side_effect = lambda error: {
            'ok': False, 'error': str(error)
        }

        return preview_import(app)

    return check


# Проверка правильного набора
def test_valid_import(check_import):
    result = check_import({
        'title': 'Английский язык',
        'cards': [
            {'question': 'Cat', 'answer': 'Кошка'}
        ]
    })

    assert result['ok'] is True


# Проверка пустого названия
def test_empty_title(check_import):
    result = check_import({
        'title': '',
        'cards': [
            {'question': 'Cat', 'answer': 'Кошка'}
        ]
    })

    assert result['ok'] is False


# Проверка отсутствия карточек
def test_empty_cards(check_import):
    result = check_import({
        'title': 'Английский язык',
        'cards': []
    })

    assert result['ok'] is False


# Проверка пустого вопроса
def test_empty_question(check_import):
    result = check_import({
        'title': 'Английский язык',
        'cards': [
            {'question': '', 'answer': 'Кошка'}
        ]
    })

    assert result['ok'] is False


# Проверка пустого ответа
def test_empty_answer(check_import):
    result = check_import({
        'title': 'Английский язык',
        'cards': [
            {'question': 'Cat', 'answer': ''}
        ]
    })

    assert result['ok'] is False


# Проверка отсутствия названия
def test_missing_title(check_import):
    result = check_import({
        'cards': [
            {'question': 'Cat', 'answer': 'Кошка'}
        ]
    })

    assert result['ok'] is False
