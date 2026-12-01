# STUDYCARDS — СЕРВЕРНАЯ ЛОГИКА (backend.py)
# Этот файл отвечает за данные и правила работы приложения.
# Путь действия: кнопка в app.js -> метод этого класса -> запрос SQL -> ответ интерфейсу.
# SQLite — локальная база, поэтому сервер и интернет для работы не нужны.
#
# ПАМЯТКА ДЛЯ ЗАЩИТЫ:
# 1) users — учётные записи, пароль хранится в виде хеша.
# 2) study_sets — наборы, каждый принадлежит одному пользователю.
# 3) cards — карточки с вопросом и ответом.
# 4) answer_options — четыре варианта для тестового вопроса.
# 5) test_attempts — сохранённые результаты прохождения тестов.
# В SQL знак ? означает параметр запроса, чтобы не вставлять текст напрямую.
# FOREIGN KEY связывает таблицы, ON DELETE CASCADE удаляет зависимые записи.
# PRIMARY KEY — уникальный идентификатор строки; UNIQUE запрещает повторы.
#
# Подключаем стандартные библиотеки Python для паролей, JSON, дат и SQLite.
import hashlib  # Подключаем hashlib для использования в этом модуле.
import hmac  # Подключаем hmac для использования в этом модуле.
import json  # Подключаем json для использования в этом модуле.
import os  # Подключаем os для использования в этом модуле.
import random  # Подключаем random для использования в этом модуле.
import re  # Подключаем re для использования в этом модуле.
import secrets  # Подключаем secrets для использования в этом модуле.
import sqlite3  # Подключаем sqlite3 для использования в этом модуле.
from datetime import datetime, timezone  # Подключаем datetime для использования в этом модуле.
from pathlib import Path  # Подключаем pathlib для использования в этом модуле.


from common import timestamp  # Подключаем common для использования в этом модуле.
import sets  # Подключаем sets для использования в этом модуле.
import learning  # Подключаем learning для использования в этом модуле.
import transfer  # Подключаем transfer для использования в этом модуле.

# Основной класс: все методы вызываются из интерфейса через pywebview.
class StudyCards:  # Объявляем класс, объединяющий методы этого модуля.
    # Создаёт подключение к SQLite, включает внешние ключи и при необходимости создаёт пять таблиц.
    def __init__(self, database=None, dialog=None):  # Объявляем функцию __init__; её тело выполняется при вызове.
        # В Windows данные хранятся в AppData/Local, отдельно от исходников приложения.
        folder = Path(os.getenv('LOCALAPPDATA') or Path.home()) / 'StudyCards'  # Задаём или обновляем значение folder.
        folder.mkdir(parents=True, exist_ok=True)  # Задаём или обновляем значение folder.mkdir(parents.
        self.path = str(database or folder / 'studycards.db')  # Задаём или обновляем значение self.path.
        self.dialog = dialog  # Задаём или обновляем значение self.dialog.
        self.user_id = None  # Задаём или обновляем значение self.user_id.
        self.active = None  # Задаём или обновляем значение self.active.
        self.pending_import = None  # Задаём или обновляем значение self.pending_import.
        # Открываем файл БД. check_same_thread=False нужен, поскольку pywebview
        # может вызывать методы API из других потоков.
        self.db = sqlite3.connect(self.path, check_same_thread=False)  # Задаём или обновляем значение self.db.
        # sqlite3.Row позволяет обращаться к столбцам по имени: row['title'].
        self.db.row_factory = sqlite3.Row  # Задаём или обновляем значение self.db.row_factory.
        # Включаем ограничения внешних ключей, чтобы связи и каскадное удаление работали.
        self.db.execute('PRAGMA foreign_keys=ON')  # Выполняем параметризованный SQL-запрос к локальной базе.
        # CREATE TABLE IF NOT EXISTS безопасен при повторном запуске: таблицы не пересоздаются.
        # Связи: users → study_sets → cards → answer_options; study_sets → test_attempts.
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS users ( -- Определяем структуру таблицы или индекс.
          id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE CHECK(length(trim(username))>0), -- Задаём поля, ограничения или условия SQL-запроса.
          password_hash TEXT NOT NULL CHECK(length(trim(password_hash))>0)); -- Задаём поля, ограничения или условия SQL-запроса.
        CREATE TABLE IF NOT EXISTS study_sets ( -- Определяем структуру таблицы или индекс.
          id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, -- Задаём поля, ограничения или условия SQL-запроса.
          title TEXT NOT NULL CHECK(length(trim(title))>0), description TEXT NOT NULL DEFAULT '', -- Задаём поля, ограничения или условия SQL-запроса.
          created_at TEXT NOT NULL, UNIQUE(user_id,title)); -- Задаём поля, ограничения или условия SQL-запроса.
        CREATE TABLE IF NOT EXISTS cards ( -- Определяем структуру таблицы или индекс.
          id INTEGER PRIMARY KEY, set_id INTEGER NOT NULL REFERENCES study_sets(id) ON DELETE CASCADE, -- Задаём поля, ограничения или условия SQL-запроса.
          question TEXT NOT NULL CHECK(length(trim(question))>0), -- Задаём поля, ограничения или условия SQL-запроса.
          answer TEXT NOT NULL CHECK(length(trim(answer))>0)); -- Задаём поля, ограничения или условия SQL-запроса.
        CREATE TABLE IF NOT EXISTS answer_options ( -- Определяем структуру таблицы или индекс.
          id INTEGER PRIMARY KEY, card_id INTEGER NOT NULL REFERENCES cards(id) ON DELETE CASCADE, -- Задаём поля, ограничения или условия SQL-запроса.
          option_text TEXT NOT NULL CHECK(length(trim(option_text))>0), -- Задаём поля, ограничения или условия SQL-запроса.
          is_correct INTEGER NOT NULL CHECK(is_correct IN (0,1)), UNIQUE(card_id,option_text)); -- Задаём поля, ограничения или условия SQL-запроса.
        CREATE UNIQUE INDEX IF NOT EXISTS one_correct_option_per_card -- Определяем структуру таблицы или индекс.
          ON answer_options(card_id) WHERE is_correct=1; -- Задаём поля, ограничения или условия SQL-запроса.
        CREATE TABLE IF NOT EXISTS test_attempts ( -- Определяем структуру таблицы или индекс.
          id INTEGER PRIMARY KEY, set_id INTEGER NOT NULL REFERENCES study_sets(id) ON DELETE CASCADE, -- Задаём поля, ограничения или условия SQL-запроса.
          total_questions INTEGER NOT NULL CHECK(total_questions>0), -- Задаём поля, ограничения или условия SQL-запроса.
          correct_answers INTEGER NOT NULL CHECK(correct_answers BETWEEN 0 AND total_questions), -- Задаём поля, ограничения или условия SQL-запроса.
          completed_at TEXT NOT NULL); -- Задаём поля, ограничения или условия SQL-запроса.
        ''')

    # Формирует успешный ответ для интерфейса. Поле ok показывает, что операция прошла.
    def _ok(self, **values):  # Объявляем функцию _ok; её тело выполняется при вызове.
        return {'ok': True, **values}  # Возвращаем результат вызывающему коду.

    # Формирует ответ об ошибке, который интерфейс покажет пользователю.
    def _err(self, message):  # Объявляем функцию _err; её тело выполняется при вызове.
        return {'ok': False, 'error': str(message)}  # Возвращаем результат вызывающему коду.

    # Проверяет, что пользователь авторизован, прежде чем работать с его данными.
    def _guard(self):  # Объявляем функцию _guard; её тело выполняется при вызове.
        if self.user_id is None:  # Проверяем условие: self.user_id is None.
            raise ValueError('Сначала войдите в аккаунт.')  # Прерываем операцию и передаём сообщение об ошибке.

    # Проверяет, что выбранный учебный набор принадлежит вошедшему пользователю.
    def _owned(self, set_id):  # Объявляем функцию _owned; её тело выполняется при вызове.
        self._guard()  # Выполняем указанный шаг текущей операции: self._guard().
        row = self.db.execute('SELECT * FROM study_sets WHERE id=? AND user_id=?', (set_id, self.user_id)).fetchone()  # Выполняем параметризованный SQL-запрос к локальной базе.
        if row is None:  # Проверяем условие: row is None.
            raise ValueError('Набор не найден.')  # Прерываем операцию и передаём сообщение об ошибке.
        return row  # Возвращаем результат вызывающему коду.

    # Создаёт криптографический хеш пароля с индивидуальной солью.
    def _hash(self, password, salt):  # Объявляем функцию _hash; её тело выполняется при вызове.
        return hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), bytes.fromhex(salt), 220000).hex()  # Возвращаем результат вызывающему коду.

    # Проверяет данные регистрации, создаёт пользователя и сразу выполняет вход.
    # Пользователь вводит логин и пароль в форме регистрации.
    # Перед записью проверяем длину и уникальность логина; пароль не записываем открытым текстом.
    def register(self, username, password):  # Объявляем функцию register; её тело выполняется при вызове.
        try:  # Выполняем операцию с обработкой возможных ошибок.
            username = username.strip()  # Задаём или обновляем значение username.
            if len(username) < 3 or len(username) > 40:  # Проверяем условие: len(username) < 3 or len(username) > 40.
                raise ValueError('Логин должен содержать от 3 до 40 символов.')  # Прерываем операцию и передаём сообщение об ошибке.
            if len(password) < 6:  # Проверяем условие: len(password) < 6.
                raise ValueError('Пароль должен содержать минимум 6 символов.')  # Прерываем операцию и передаём сообщение об ошибке.
            if self.db.execute('SELECT 1 FROM users WHERE username=? COLLATE NOCASE', (username,)).fetchone():  # Проверяем условие: self.db.execute('SELECT 1 FROM users WHERE username=? COLLATE NOCASE', (username,)).fetchone().
                raise ValueError('Такой логин уже занят.')  # Прерываем операцию и передаём сообщение об ошибке.
            salt = secrets.token_hex(16)  # Задаём или обновляем значение salt.
            with self.db:  # Открываем транзакцию SQLite: при исключении изменения откатываются.
                cur = self.db.execute('INSERT INTO users(username,password_hash) VALUES (?,?)', (username, salt + '$' + self._hash(password, salt)))  # Выполняем параметризованный SQL-запрос к локальной базе.
            self.user_id = cur.lastrowid  # Задаём или обновляем значение self.user_id.
            return self._ok(username=username)  # Возвращаем результат вызывающему коду.
        except (ValueError, sqlite3.IntegrityError) as exc:  # Обрабатываем указанное исключение.
            return self._err(exc)  # Возвращаем результат вызывающему коду.

    # Ищет пользователя и безопасно сравнивает хеш введённого пароля с сохранённым.
    # Сначала ищем пользователя по логину, затем сверяем введённый пароль с хешем.
    # При успешном входе сохраняем user_id только в текущем сеансе приложения.
    def login(self, username, password):  # Объявляем функцию login; её тело выполняется при вызове.
        row = self.db.execute('SELECT * FROM users WHERE username=? COLLATE NOCASE', (username.strip(),)).fetchone()  # Выполняем параметризованный SQL-запрос к локальной базе.
        if row is None:  # Проверяем условие: row is None.
            return self._err('Неверный логин или пароль.')  # Возвращаем результат вызывающему коду.
        try:  # Выполняем операцию с обработкой возможных ошибок.
            salt, digest = row['password_hash'].split('$', 1)  # Задаём или обновляем значение salt, digest.
            valid = hmac.compare_digest(digest, self._hash(password, salt))  # Задаём или обновляем значение valid.
        except (ValueError, TypeError):  # Обрабатываем указанное исключение.
            valid = False  # Задаём или обновляем значение valid.
        if not valid:  # Проверяем условие: not valid.
            return self._err('Неверный логин или пароль.')  # Возвращаем результат вызывающему коду.
        self.user_id = row['id']  # Задаём или обновляем значение self.user_id.
        self.active = None  # Задаём или обновляем значение self.active.
        return self._ok(username=row['username'])  # Возвращаем результат вызывающему коду.

    # Завершает текущий сеанс пользователя и сбрасывает активный тест.
    def logout(self):  # Объявляем функцию logout; её тело выполняется при вызове.
        self.active = None  # Задаём или обновляем значение self.active.
        self.pending_import = None  # Задаём или обновляем значение self.pending_import.
        self.user_id = None  # Задаём или обновляем значение self.user_id.
        return self._ok()  # Возвращаем результат вызывающему коду.

    # Возвращает настоящий логин пользователя и количество его учебных наборов.
    # Данные профиля берутся из БД, а не из фиксированной строки в интерфейсе.
    # Поэтому приветствие соответствует логину пользователя.
    def profile(self):  # Объявляем функцию profile; её тело выполняется при вызове.
        try:  # Выполняем операцию с обработкой возможных ошибок.
            self._guard()  # Выполняем указанный шаг текущей операции: self._guard().
            row = self.db.execute('SELECT username FROM users WHERE id=?', (self.user_id,)).fetchone()  # Выполняем параметризованный SQL-запрос к локальной базе.
            count = self.db.execute('SELECT COUNT(*) FROM study_sets WHERE user_id=?', (self.user_id,)).fetchone()[0]  # Выполняем параметризованный SQL-запрос к локальной базе.
            return self._ok(username=row['username'], sets=count)  # Возвращаем результат вызывающему коду.
        except ValueError as exc:  # Обрабатываем указанное исключение.
            return self._err(exc)  # Возвращаем результат вызывающему коду.

    def list_sets(self):  # Передаём вызов в модуль sets.
        return sets.list_sets(self)  # Возвращаем результат вызывающему коду.

    def get_set(self, set_id):  # Передаём вызов в модуль sets.
        return sets.get_set(self, set_id)  # Возвращаем результат вызывающему коду.

    def save_set(self, title, description, cards, set_id=None):  # Передаём вызов в модуль sets.
        return sets.save_set(self, title, description, cards, set_id)  # Возвращаем результат вызывающему коду.

    def delete_set(self, set_id):  # Передаём вызов в модуль sets.
        return sets.delete_set(self, set_id)  # Возвращаем результат вызывающему коду.

    def start_test(self, set_id):  # Передаём вызов в модуль learning.
        return learning.start_test(self, set_id)  # Возвращаем результат вызывающему коду.

    def cancel_test(self):  # Передаём вызов в модуль learning.
        return learning.cancel_test(self)  # Возвращаем результат вызывающему коду.

    def finish_test(self, token, answers):  # Передаём вызов в модуль learning.
        return learning.finish_test(self, token, answers)  # Возвращаем результат вызывающему коду.

    def _file_path(self, mode):  # Передаём вызов в модуль transfer.
        return transfer._file_path(self, mode)  # Возвращаем результат вызывающему коду.

    def export_set(self, set_id):  # Передаём вызов в модуль transfer.
        return transfer.export_set(self, set_id)  # Возвращаем результат вызывающему коду.

    def preview_import(self):  # Передаём вызов в модуль transfer.
        return transfer.preview_import(self)  # Возвращаем результат вызывающему коду.

    def import_set(self, new_title=None):  # Передаём вызов в модуль transfer.
        return transfer.import_set(self, new_title)  # Возвращаем результат вызывающему коду.

    def cancel_import(self):  # Передаём вызов в модуль transfer.
        return transfer.cancel_import(self)  # Возвращаем результат вызывающему коду.

    def import_text(self, raw, title=None):  # Передаём вызов в модуль transfer.
        return transfer.import_text(self, raw, title)  # Возвращаем результат вызывающему коду.
