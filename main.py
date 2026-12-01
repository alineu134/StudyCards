# STUDYCARDS — ЗАПУСК ПРИЛОЖЕНИЯ
# Этот файл запускается командой python main.py (или через Запустить.bat).
# Порядок: создаётся объект StudyCards -> открывается index.html в pywebview ->
# JavaScript вызывает методы объекта через window.pywebview.api.
# База данных сохраняется отдельно в %LOCALAPPDATA%\StudyCards\studycards.db.
# Точка входа в настольное приложение StudyCards.
# Python запускает локальное окно, а HTML/CSS/JS отвечают за интерфейс.
from pathlib import Path  # Подключаем pathlib для использования в этом модуле.
import webview  # Подключаем webview для использования в этом модуле.
from backend import StudyCards  # Подключаем backend для использования в этом модуле.


def main():  # Объявляем функцию main; её тело выполняется при вызове.
    # Создаём объект с логикой приложения и подключением к SQLite.
    api = StudyCards()  # Задаём или обновляем значение api.
    # pywebview отображает локальный HTML без веб-сервера.
    # js_api делает методы Python доступными из JavaScript.
    window = webview.create_window(  # Задаём или обновляем значение window.
        'StudyCards',  # Выполняем указанный шаг текущей операции: 'StudyCards',.
        str(Path(__file__).with_name('index.html').resolve()),  # Выполняем указанный шаг текущей операции: str(Path(__file__).with_name('index.html').resolve()),.
        js_api=api,  # Задаём или обновляем значение js_api.
        width=1200,  # Задаём или обновляем значение width.
        height=800,  # Задаём или обновляем значение height.
        min_size=(850, 600),  # Задаём или обновляем значение min_size.
    )  # Завершаем текущий блок, список или вызов.
    # Сохраняем ссылку на окно для операций с файловыми диалогами.
    api.dialog = window  # Задаём или обновляем значение api.dialog.
    # Запускаем цикл обработки событий окна.
    webview.start(debug=False)  # Задаём или обновляем значение webview.start(debug.


if __name__ == '__main__':  # Проверяем условие: __name__ == '__main__'.
    # Этот блок выполняется только при прямом запуске main.py.
    main()  # Выполняем указанный шаг текущей операции: main().
