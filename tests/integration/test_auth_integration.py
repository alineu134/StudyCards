# Проверка регистрации и сохранения пользователя в БД
def test_registration(app):
    result = app.register('student', '123456')

    assert result['ok'] is True

    user = app.db.execute(
        'SELECT * FROM users WHERE username=?',
        ('student',)
    ).fetchone()

    assert user is not None
    assert user['username'] == 'student'
    assert user['password_hash'] != '123456'


# Проверка повторной регистрации
def test_duplicate_registration(app):
    app.register('student', '123456')

    result = app.register('student', '123456')

    assert result['ok'] is False


# Проверка входа в аккаунт
def test_login(app):
    app.register('student', '123456')
    app.logout()

    result = app.login('student', '123456')

    assert result['ok'] is True
    assert app.user_id is not None


# Проверка входа с неправильным паролем
def test_wrong_password(app):
    app.register('student', '123456')
    app.logout()

    result = app.login('student', '654321')

    assert result['ok'] is False
    assert app.user_id is None


# Проверка входа несуществующего пользователя
def test_unknown_user(app):
    result = app.login('unknown', '123456')

    assert result['ok'] is False


# Проверка выхода из аккаунта
def test_logout(app):
    app.register('student', '123456')

    result = app.logout()

    assert result['ok'] is True
    assert app.user_id is None
    assert app.active is None
    assert app.pending_import is None
