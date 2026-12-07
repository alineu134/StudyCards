from backend import StudyCards


# Проверка сохранения данных после перезапуска
def test_data_persistence(tmp_path):
    database = tmp_path / 'test.db'

    app = StudyCards(database=database)
    app.register('student', '123456')

    cards = [
        {'question': 'Cat', 'answer': 'Кошка'}
    ]

    result = app.save_set('Животные', '', cards)

    assert result['ok'] is True

    set_id = result['set_id']

    app.db.close()

    # Повторное открытие базы данных
    reopened = StudyCards(database=database)

    try:
        result = reopened.login('student', '123456')

        assert result['ok'] is True

        saved = reopened.get_set(set_id)

        assert saved['ok'] is True
        assert saved['set']['title'] == 'Животные'
        assert saved['set']['cards'][0]['answer'] == 'Кошка'

    finally:
        reopened.db.close()


# Проверка включения внешних ключей
def test_foreign_keys(app):
    result = app.db.execute(
        'PRAGMA foreign_keys'
    ).fetchone()

    assert result[0] == 1


# Проверка каскадного удаления
def test_cascade_delete(app):
    app.register('student', '123456')

    cards = [
        {'question': 'Cat', 'answer': 'Кошка'},
        {'question': 'Dog', 'answer': 'Собака'},
        {'question': 'Bird', 'answer': 'Птица'},
        {'question': 'Fish', 'answer': 'Рыба'}
    ]

    result = app.save_set('Животные', '', cards)

    assert result['ok'] is True

    set_id = result['set_id']

    assert app.start_test(set_id)['ok'] is True
    app.cancel_test()

    # Добавление результата тестирования
    with app.db:
        app.db.execute(
            'INSERT INTO test_attempts '
            '(set_id, total_questions, correct_answers, completed_at) '
            'VALUES (?, ?, ?, ?)',
            (set_id, 4, 3, '2026-12-08')
        )

    assert app.delete_set(set_id)['ok'] is True

    tables = [
        'study_sets',
        'cards',
        'answer_options',
        'test_attempts'
    ]

    for table in tables:
        count = app.db.execute(
            f'SELECT COUNT(*) FROM {table}'
        ).fetchone()[0]

        assert count == 0


# Проверка изоляции баз данных
def test_database_isolation(app, tmp_path):
    app.register('student', '123456')

    second = StudyCards(
        database=tmp_path / 'second.db'
    )

    try:
        count = second.db.execute(
            'SELECT COUNT(*) FROM users'
        ).fetchone()[0]

        assert count == 0

        result = second.login('student', '123456')

        assert result['ok'] is False

    finally:
        second.db.close()
