from common import normalized


# Проверка удаления лишних пробелов
def test_remove_spaces():
    assert normalized('  Python  ') == 'python'


# Проверка регистра букв
def test_lowercase():
    assert normalized('PYTHON') == 'python'


# Проверка пробелов между словами
def test_multiple_spaces():
    assert normalized('Hello   World') == 'hello world'


# Проверка пустой строки
def test_empty_string():
    assert normalized('') == ''


# Проверка одинаковых ответов
def test_equal_answers():
    assert normalized('Москва') == normalized('МОСКВА')


# Проверка разных ответов
def test_different_answers():
    assert normalized('Москва') != normalized('Петербург')
