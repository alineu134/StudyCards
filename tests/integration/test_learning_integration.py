import pytest


# Создание набора для тестирования знаний
@pytest.fixture
def learning_set(app):
    app.register('student', '123456')

    cards = [
        {'question': 'Cat', 'answer': 'Кошка'},
        {'question': 'Dog', 'answer': 'Собака'},
        {'question': 'Bird', 'answer': 'Птица'},
        {'question': 'Fish', 'answer': 'Рыба'}
    ]

    result = app.save_set('Животные', '', cards)

    assert result['ok'] is True

    return result['set_id']


# Проверка создания четырех вариантов ответа
def test_four_options(app, learning_set):
    result = app.start_test(learning_set)

    assert result['ok'] is True
    assert len(result['questions']) == 4

    for question in result['questions']:
        assert len(question['options']) == 4


# Проверка одного правильного и трех неправильных ответов
def test_correct_options(app, learning_set):
    result = app.start_test(learning_set)

    for question in result['questions']:
        rows = app.db.execute(
            'SELECT is_correct FROM answer_options WHERE card_id=?',
            (question['card_id'],)
        ).fetchall()

        values = [row['is_correct'] for row in rows]

        assert values.count(1) == 1
        assert values.count(0) == 3


# Проверка недостаточного количества карточек
def test_not_enough_cards(app, learning_set):
    cards = app.get_set(learning_set)['set']['cards'][:2]

    app.save_set('Животные', '', cards, learning_set)

    result = app.start_test(learning_set)

    assert result['ok'] is False


# Получение правильных вариантов ответов
def get_correct_answers(app, questions):
    answers = []

    for question in questions:
        row = app.db.execute(
            'SELECT id FROM answer_options '
            'WHERE card_id=? AND is_correct=1',
            (question['card_id'],)
        ).fetchone()

        answers.append(row['id'])

    return answers


# Проверка результата без ошибок
def test_all_correct(app, learning_set):
    test = app.start_test(learning_set)

    answers = get_correct_answers(app, test['questions'])

    result = app.finish_test(test['token'], answers)

    assert result['ok'] is True
    assert result['total'] == 4
    assert result['correct'] == 4
    assert result['percentage'] == 100
    assert result['mistakes'] == []


# Проверка результата с ошибкой
def test_mistakes(app, learning_set):
    test = app.start_test(learning_set)

    answers = get_correct_answers(app, test['questions'])

    wrong = app.db.execute(
        'SELECT id FROM answer_options '
        'WHERE card_id=? AND is_correct=0',
        (test['questions'][0]['card_id'],)
    ).fetchone()

    answers[0] = wrong['id']

    result = app.finish_test(test['token'], answers)

    assert result['ok'] is True
    assert result['correct'] == 3
    assert result['percentage'] == 75
    assert len(result['mistakes']) == 1


# Проверка сохранения результата в базе данных
def test_save_result(app, learning_set):
    test = app.start_test(learning_set)

    answers = get_correct_answers(app, test['questions'])

    result = app.finish_test(test['token'], answers)

    assert result['ok'] is True

    attempt = app.db.execute(
        'SELECT * FROM test_attempts WHERE set_id=?',
        (learning_set,)
    ).fetchone()

    assert attempt is not None
    assert attempt['total_questions'] == 4
    assert attempt['correct_answers'] == 4


# Проверка отмены тестирования
def test_cancel_test(app, learning_set):
    app.start_test(learning_set)

    result = app.cancel_test()

    assert result['ok'] is True
    assert app.active is None
