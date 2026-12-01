import hashlib  # Для хеширования паролей
import hmac  # Для безопасного сравнения хешей паролей.
import os  # Для работы с файлами и папками системы
import secrets  # Для генерации случайных данных при защите паролей.
import sqlite3  # Для работы с базой данных SQLite
from pathlib import Path  # Для работы с путями к файлам и базе данных

import sets  # Подключаем управление наборами и карточками
import learning  # Изучение карточек и тестирование
import transfer  # импорт и экспорт наборов

class StudyCards:  #Класс, объединяющий методы этого модуля.
    def __init__(self, database=None, dialog=None):  
        folder = Path(os.getenv('LOCALAPPDATA') or Path.home()) / 'StudyCards'  # Определяем путь к папке для хранения базы данных.
        folder.mkdir(parents=True, exist_ok=True)   # Создаём папку для хранения базы данных при первом запуске приложения
        self.path = str(database or folder / 'studycards.db')  # Указываем, где будет храниться файл базы данных.
        self.dialog = dialog  # Подключаем окна выбора и сохранения файлов.
        self.user_id = None  # При запуске приложения пользователь ещё не вошёл в аккаунт.
        self.active = None  # При запуске приложения ни один тест не начат.
        self.pending_import = None  # Пока нет набора, выбранного для импорта.

        self.db = sqlite3.connect(self.path, check_same_thread=False)  # Подключаемся к базе данных и разрешаем работу с ней из разных потоков.
        self.db.row_factory = sqlite3.Row  # Позволяем получать данные из таблиц по названиям столбцов.
        self.db.execute('PRAGMA foreign_keys=ON')  # Включаем работу связей между таблицами и автоматическое удаление связанных записей.

        # Связи между таблицами:
        # users → study_sets — пользователи и их учебные наборы.
        # study_sets → cards — наборы и содержащиеся в них карточки.
        # cards → answer_options — карточки и варианты ответов.
        # study_sets → test_attempts — наборы и результаты тестирования.
        self.db.executescript('''
                    -- Таблица пользователей
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY, -- Уникальный номер пользователя
                username TEXT NOT NULL UNIQUE CHECK(length(trim(username))>0), -- Уникальный непустой логин
                password_hash TEXT NOT NULL CHECK(length(trim(password_hash))>0) -- Хеш пароля
            );

            -- Таблица учебных наборов
            CREATE TABLE IF NOT EXISTS study_sets (
                id INTEGER PRIMARY KEY, -- Уникальный номер набора
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, -- Владелец набора
                title TEXT NOT NULL CHECK(length(trim(title))>0), -- Название набора
                description TEXT NOT NULL DEFAULT '', -- Описание набора
                created_at TEXT NOT NULL, -- Дата и время создания
                UNIQUE(user_id,title) -- Запрет одинаковых названий у одного пользователя
            );

            -- Таблица карточек
            CREATE TABLE IF NOT EXISTS cards (
                id INTEGER PRIMARY KEY, -- Уникальный номер карточки
                set_id INTEGER NOT NULL REFERENCES study_sets(id) ON DELETE CASCADE, -- Набор, которому принадлежит карточка
                question TEXT NOT NULL CHECK(length(trim(question))>0), -- Вопрос карточки
                answer TEXT NOT NULL CHECK(length(trim(answer))>0) -- Ответ карточки
            );

            -- Таблица вариантов ответов для тестирования
            CREATE TABLE IF NOT EXISTS answer_options (
                id INTEGER PRIMARY KEY, -- Уникальный номер варианта ответа
                card_id INTEGER NOT NULL REFERENCES cards(id) ON DELETE CASCADE, -- Карточка, к которой относится ответ
                option_text TEXT NOT NULL CHECK(length(trim(option_text))>0), -- Текст варианта ответа
                is_correct INTEGER NOT NULL CHECK(is_correct IN (0,1)), -- 1 — правильный ответ, 0 — неправильный
                UNIQUE(card_id,option_text) -- Запрет одинаковых вариантов ответа
            );

            -- Запрещаем наличие нескольких правильных ответов у одной карточки
            CREATE UNIQUE INDEX IF NOT EXISTS one_correct_option_per_card
                ON answer_options(card_id) WHERE is_correct=1;

            -- Таблица результатов тестирования
            CREATE TABLE IF NOT EXISTS test_attempts (
                id INTEGER PRIMARY KEY, -- Уникальный номер попытки
                set_id INTEGER NOT NULL REFERENCES study_sets(id) ON DELETE CASCADE, -- Набор, по которому пройден тест
                total_questions INTEGER NOT NULL CHECK(total_questions>0), -- Общее количество вопросов
                correct_answers INTEGER NOT NULL CHECK(correct_answers BETWEEN 0 AND total_questions), -- Количество правильных ответов
                completed_at TEXT NOT NULL -- Дата и время завершения теста
            );

        ''')
         # Формируем ответ об успешном выполнении операции.
    def _ok(self, **values):  # Принимаем дополнительные данные для интерфейса.
        return {'ok': True, **values}  # Передаём интерфейсу результат успешной операции.

    # Формируем сообщение об ошибке.
    def _err(self, message):  # Принимаем текст ошибки.
        return {'ok': False, 'error': str(message)}  # Передаём ошибку в интерфейс.

    # Проверяем, вошёл ли пользователь в аккаунт.
    def _guard(self):
        if self.user_id is None:  # Если пользователь не авторизован.
            raise ValueError('Сначала войдите в аккаунт.')  # Запрещаем выполнение операции.

    # Проверяем, принадлежит ли набор текущему пользователю.
    def _owned(self, set_id):  # Принимаем идентификатор набора.
        self._guard()  # Проверяем авторизацию пользователя.
        row = self.db.execute('SELECT * FROM study_sets WHERE id=? AND user_id=?', (set_id, self.user_id)).fetchone()  # Ищем набор по его ID и ID владельца.
        if row is None:  # Если набор не найден или принадлежит другому пользователю.
            raise ValueError('Набор не найден.')  # Выводим сообщение об ошибке.
        return row  # Возвращаем данные найденного набора.
# Преобразуем пароль в защищённый хеш.
    def _hash(self, password, salt):  # Принимаем пароль и случайные данные для его защиты.
        return hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), bytes.fromhex(salt), 220000).hex()  # Создаём хеш пароля с помощью алгоритма SHA-256 и 220000 повторений.

    # Регистрация нового пользователя.
    def register(self, username, password):  # Принимаем логин и пароль из формы регистрации.
        try:  # Выполняем регистрацию с проверкой возможных ошибок.
            username = username.strip()  # Убираем лишние пробелы по краям логина.

            if len(username) < 3 or len(username) > 40:  # Проверяем длину логина.
                raise ValueError('Логин должен содержать от 3 до 40 символов.')  # Сообщаем о неправильной длине логина.

            if len(password) < 6:  # Проверяем длину пароля.
                raise ValueError('Пароль должен содержать минимум 6 символов.')  # Сообщаем, что пароль слишком короткий.

            if self.db.execute('SELECT 1 FROM users WHERE username=? COLLATE NOCASE', (username,)).fetchone():  # Проверяем, существует ли такой логин без учёта регистра латинских букв.
                raise ValueError('Такой логин уже занят.')  # Запрещаем регистрацию с занятым логином.

            salt = secrets.token_hex(16)  # Генерируем случайные данные для защиты пароля.

            with self.db:  # Сохраняем изменения в базе данных при успешном выполнении операции.
                cur = self.db.execute('INSERT INTO users(username,password_hash) VALUES (?,?)', (username, salt + '$' + self._hash(password, salt)))  # Добавляем пользователя и хеш его пароля в таблицу users.

            self.user_id = cur.lastrowid  # Запоминаем ID нового пользователя для автоматического входа.
            return self._ok(username=username)  # Сообщаем интерфейсу об успешной регистрации.

        except (ValueError, sqlite3.IntegrityError) as exc:  # Перехватываем ошибки регистрации и нарушения ограничений базы данных.
            return self._err(exc)  # Передаём сообщение об ошибке в интерфейс.
 # Вход пользователя в аккаунт.
    def login(self, username, password):  # Принимаем введённые логин и пароль.
        row = self.db.execute('SELECT * FROM users WHERE username=? COLLATE NOCASE', (username.strip(),)).fetchone()  # Ищем пользователя в базе данных по логину.

        if row is None:  # Если пользователь с таким логином не найден.
            return self._err('Неверный логин или пароль.')  # Сообщаем об ошибке входа.

        try:  # Проверяем введённый пароль.
            salt, digest = row['password_hash'].split('$', 1)  # Разделяем сохранённые случайные данные и хеш пароля.
            valid = hmac.compare_digest(digest, self._hash(password, salt))  # Сравниваем хеш введённого пароля с сохранённым хешем.

        except (ValueError, TypeError):  # Если сохранённые данные пароля имеют неправильный формат.
            valid = False  # Считаем пароль неверным.

        if not valid:  # Если хеши паролей не совпали.
            return self._err('Неверный логин или пароль.')  # Сообщаем об ошибке входа.

        self.user_id = row['id']  # Запоминаем ID вошедшего пользователя.
        self.active = None  # Сбрасываем ранее начатый тест.
        return self._ok(username=row['username'])  # Передаём логин пользователя в интерфейс.
# Выход пользователя из аккаунта.
    def logout(self):
        self.active = None  # Сбрасываем текущий тест.
        self.pending_import = None  # Отменяем незавершённый импорт набора.
        self.user_id = None  # Удаляем ID пользователя из текущего сеанса.
        return self._ok()  # Сообщаем об успешном выходе из аккаунта.

    # Получение информации о профиле пользователя.
    def profile(self):
        try:  # Получаем данные профиля с проверкой возможных ошибок.
            self._guard()  # Проверяем, вошёл ли пользователь в аккаунт.
            row = self.db.execute('SELECT username FROM users WHERE id=?', (self.user_id,)).fetchone()  # Получаем логин текущего пользователя.
            count = self.db.execute('SELECT COUNT(*) FROM study_sets WHERE user_id=?', (self.user_id,)).fetchone()[0]  # Подсчитываем количество его учебных наборов.
            return self._ok(username=row['username'], sets=count)  # Передаём логин и количество наборов в интерфейс.

        except ValueError as exc:  # Перехватываем ошибку авторизации.
            return self._err(exc)  # Передаём сообщение об ошибке в интерфейс.


    # Первая бизнес-функция: управление учебными наборами.

    def list_sets(self):  # Получение списка учебных наборов.
        return sets.list_sets(self)  # Вызываем функцию получения списка наборов из sets.py.

    def get_set(self, set_id):  # Получение выбранного набора по его ID.
        return sets.get_set(self, set_id)  # Получаем данные набора и его карточек.

    def save_set(self, title, description, cards, set_id=None):  # Принимаем название, описание, карточки и ID набора.
        return sets.save_set(self, title, description, cards, set_id)  # Создаём новый набор или сохраняем изменения существующего.

    def delete_set(self, set_id):  # Принимаем ID удаляемого набора.
        return sets.delete_set(self, set_id)  # Вызываем функцию удаления набора.


    # Третья бизнес-функция: изучение и тестирование.

    def start_test(self, set_id):  # Принимаем ID набора для тестирования.
        return learning.start_test(self, set_id)  # Создаём и запускаем тест по выбранному набору.

    def cancel_test(self):  # Отмена текущего тестирования.
        return learning.cancel_test(self)  # Вызываем функцию отмены теста.

    def finish_test(self, token, answers):  # Принимаем идентификатор теста и ответы пользователя.
        return learning.finish_test(self, token, answers)  # Проверяем ответы, подсчитываем и сохраняем результат.
# Вторая бизнес-функция: импорт и экспорт учебных наборов.

    def _file_path(self, mode):  # Принимаем режим работы с файлом.
        return transfer._file_path(self, mode)  # Открываем окно выбора или сохранения файла.

    def export_set(self, set_id):  # Принимаем ID экспортируемого набора.
        return transfer.export_set(self, set_id)  # Сохраняем выбранный набор в JSON-файл.

    def preview_import(self):  # Предварительный просмотр импортируемого набора.
        return transfer.preview_import(self)  # Загружаем и проверяем файл перед импортом.

    def import_set(self, new_title=None):  # Принимаем новое название набора при необходимости.
        return transfer.import_set(self, new_title)  # Сохраняем импортируемый набор в базе данных.

    def cancel_import(self):  # Отмена импорта набора.
        return transfer.cancel_import(self)  # Сбрасываем данные незавершённого импорта.

    def import_text(self, raw, title=None):  # Принимаем содержимое JSON и название набора.
        return transfer.import_text(self, raw, title)  # Импортируем набор из переданных данных.
