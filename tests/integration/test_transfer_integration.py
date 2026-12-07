import json
import pytest


# Подготовка набора и файла для тестирования
@pytest.fixture
def transfer_data(app, tmp_path, monkeypatch):
    app.register('student', '123456')

    cards = [
        {'question': 'Cat', 'answer': 'Кошка'},
        {'question': 'Dog', 'answer': 'Собака'}
    ]

    result = app.save_set('Животные', 'Английский язык', cards)

    assert result['ok'] is True

    path = tmp_path / 'animals.json'

    monkeypatch.setattr(app, '_file_path', lambda mode: str(path))

    return result['set_id'], path


# Проверка экспорта набора
def test_export_set(app, transfer_data):
    set_id, path = transfer_data

    result = app.export_set(set_id)

    assert result['ok'] is True
    assert path.exists()

    data = json.loads(path.read_text(encoding='utf-8'))

    assert data['title'] == 'Животные'
    assert data['description'] == 'Английский язык'
    assert len(data['cards']) == 2


# Проверка импорта набора
def test_import_set(app, transfer_data):
    set_id, path = transfer_data

    app.export_set(set_id)
    app.delete_set(set_id)

    result = app.import_set()

    assert result['ok'] is True

    imported = app.get_set(result['set_id'])['set']

    assert imported['title'] == 'Животные'
    assert len(imported['cards']) == 2


# Проверка неправильной структуры файла
def test_invalid_file(app, transfer_data):
    set_id, path = transfer_data

    path.write_text('{}', encoding='utf-8')

    result = app.import_set()

    assert result['ok'] is False


# Проверка превышения размера файла
def test_large_file(app, transfer_data):
    set_id, path = transfer_data

    path.write_text('a' * 3000001, encoding='utf-8')

    result = app.import_set()

    assert result['ok'] is False


# Проверка совпадения названий наборов
def test_duplicate_title(app, transfer_data):
    set_id, path = transfer_data

    app.export_set(set_id)

    result = app.import_set()

    assert result['ok'] is True
    assert result['conflict'] is True


# Проверка повторного совпадения названий
def test_repeated_duplicate(app, transfer_data):
    set_id, path = transfer_data

    app.export_set(set_id)
    app.import_set()

    result = app.import_set('Животные')

    assert result['conflict'] is True


# Проверка отмены импорта
def test_cancel_import(app, transfer_data):
    set_id, path = transfer_data

    app.export_set(set_id)
    app.import_set()

    result = app.cancel_import()

    assert result['cancelled'] is True
    assert app.pending_import is None
    assert len(app.list_sets()['sets']) == 1


# Проверка независимости импортированной копии
def test_independent_copy(app, transfer_data):
    set_id, path = transfer_data

    app.export_set(set_id)
    app.import_set()

    result = app.import_set('Копия животных')

    assert result['ok'] is True

    copy_id = result['set_id']

    assert copy_id != set_id

    app.delete_set(set_id)

    copied = app.get_set(copy_id)

    assert copied['ok'] is True
    assert len(copied['set']['cards']) == 2
