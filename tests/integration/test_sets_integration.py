import pytest


# Создание набора для каждого теста
@pytest.fixture
def study_set(app):
    app.register('student', '123456')

    cards = [
        {'question': 'Cat', 'answer': 'Кошка'},
        {'question': 'Dog', 'answer': 'Собака'}
    ]

    result = app.save_set('Животные', 'Английский язык', cards)

    assert result['ok'] is True

    return result['set_id']


# Проверка создания набора
def test_create_set(app, study_set):
    result = app.get_set(study_set)

    assert result['ok'] is True
    assert result['set']['title'] == 'Животные'
    assert result['set']['description'] == 'Английский язык'
    assert len(result['set']['cards']) == 2


# Проверка отображения своих наборов
def test_list_sets(app, study_set):
    app.logout()
    app.register('student2', '123456')

    result = app.list_sets()

    assert result['ok'] is True
    assert result['sets'] == []


# Проверка редактирования набора
def test_edit_set(app, study_set):
    cards = app.get_set(study_set)['set']['cards']

    result = app.save_set(
        'Новое название', 'Новое описание', cards, study_set
    )

    assert result['ok'] is True

    updated = app.get_set(study_set)['set']

    assert updated['title'] == 'Новое название'
    assert updated['description'] == 'Новое описание'


# Проверка добавления карточки
def test_add_card(app, study_set):
    cards = app.get_set(study_set)['set']['cards']

    cards.append({
        'question': 'Bird',
        'answer': 'Птица'
    })

    result = app.save_set(
        'Животные', 'Английский язык', cards, study_set
    )

    assert result['ok'] is True

    updated = app.get_set(study_set)['set']['cards']

    assert len(updated) == 3
    assert updated[-1]['question'] == 'Bird'
    assert updated[-1]['answer'] == 'Птица'


# Проверка редактирования карточки
def test_edit_card(app, study_set):
    cards = app.get_set(study_set)['set']['cards']

    cards[0]['answer'] = 'Кот'

    result = app.save_set(
        'Животные', 'Английский язык', cards, study_set
    )

    assert result['ok'] is True

    updated = app.get_set(study_set)['set']['cards']

    assert updated[0]['answer'] == 'Кот'


# Проверка удаления карточки
def test_delete_card(app, study_set):
    cards = app.get_set(study_set)['set']['cards']

    removed = cards.pop(0)

    result = app.save_set(
        'Животные', 'Английский язык', cards, study_set
    )

    assert result['ok'] is True

    row = app.db.execute(
        'SELECT * FROM cards WHERE id=?',
        (removed['id'],)
    ).fetchone()

    assert row is None


# Проверка удаления набора и его карточек
def test_delete_set(app, study_set):
    result = app.delete_set(study_set)

    assert result['ok'] is True
    assert app.get_set(study_set)['ok'] is False

    cards = app.db.execute(
        'SELECT * FROM cards WHERE set_id=?',
        (study_set,)
    ).fetchall()

    assert len(cards) == 0
