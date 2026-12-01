from datetime import datetime, timezone  # Подключаем datetime для использования в этом модуле.

# Приводит текст к единому виду: убирает лишние пробелы и игнорирует регистр. Нужно для сравнения ответов.
def normalized(value):  # Объявляем функцию normalized; её тело выполняется при вызове.
    return ' '.join(str(value).split()).casefold()  # Возвращаем результат вызывающему коду.


# Возвращает текущую дату и время в UTC для записи в базу.
def timestamp():  # Объявляем функцию timestamp; её тело выполняется при вызове.
    return datetime.now(timezone.utc).isoformat(timespec='seconds')  # Возвращаем результат вызывающему коду.


