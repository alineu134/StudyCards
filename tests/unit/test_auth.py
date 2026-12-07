import pytest


# Проверка успешного ответа
def test_ok(app):
    assert app._ok() == {'ok': True}


# Проверка сообщения об ошибке
def test_error(app):
    assert app._err('Ошибка') == {
        'ok': False,
        'error': 'Ошибка'
    }


# Проверка хеширования пароля
def test_password_hash(app):
    password = '123456'
    salt = '00112233445566778899aabbccddeeff'

    result = app._hash(password, salt)

    assert result != password
    assert len(result) == 64


# Проверка одинаковых паролей
def test_same_password(app):
    salt = '00112233445566778899aabbccddeeff'

    assert app._hash('123456', salt) == app._hash('123456', salt)


# Проверка разных паролей
def test_different_passwords(app):
    salt = '00112233445566778899aabbccddeeff'

    assert app._hash('123456', salt) != app._hash('654321', salt)


# Проверка отсутствия авторизации
def test_guard(app):
    with pytest.raises(ValueError):
        app._guard()
