from datetime import datetime, timezone  # Подключаем datetime для использования в этом модуле

# Приводит текст к единому виду: убирает лишние пробелы и игнорирует регистр. Нужно для сравнения ответов
def normalized(value):  
    return ' '.join(str(value).split()).casefold()  # Возвращаем результат вызывающему коду.
#Получает текущую дату и время в UTC для записи в базу данных.
def timestamp():  
    return datetime.now(timezone.utc).isoformat(timespec='seconds')  
