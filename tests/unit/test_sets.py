from unittest.mock import Mock
from sets import save_set


# Подготовка объекта для проверки
def create_app():
    app = Mock()
    app._err.side_effect = lambda error: {
        'ok': False, 'error': str(error)
    }
    return app


# Проверка пустого названия набора
def test_empty_title():
    app = create_app()
    result = save_set(app, '', '', [])

    assert result['ok'] is False
    app.db.execute.assert_not_called()


# Проверка названия из пробелов
def test_spaces_title():
    app = create_app()
    result = save_set(app, '   ', '', [])

    assert result['ok'] is False


# Проверка отсутствия карточек
def test_empty_cards():
    app = create_app()
    result = save_set(app, 'Английский язык', '', [])

    assert result['ok'] is False


# Проверка неправильного типа карточек
def test_invalid_cards():
    app = create_app()
    result = save_set(app, 'Английский язык', '', None)

    assert result['ok'] is False


# Проверка пустого вопроса
def test_empty_question():
    app = create_app()
    cards = [{'question': '', 'answer': 'Кошка'}]

    result = save_set(app, 'Животные', '', cards)

    assert result['ok'] is False


# Проверка пустого ответа
def test_empty_answer():
    app = create_app()
    cards = [{'question': 'Cat', 'answer': ''}]

    result = save_set(app, 'Животные', '', cards)

    assert result['ok'] is False
