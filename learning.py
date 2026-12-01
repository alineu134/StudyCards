from common import normalized, timestamp  # Вспомогательные функции: нормализация текста и текущее время
import sqlite3  # Работа с базой данных SQLite
import random  # Случайный выбор и перемешивание
import secrets  # Генерация случайного токена для теста
import hmac  # Безопасное сравнение токенов


# Готовит тест: создаёт вопросы и по 4 варианта ответа на каждый.
# Варианты сохраняются в базу, а вопросы перемешиваются.
def start_test(self, set_id):
    try:
        # Проверяем, что набор принадлежит пользователю
        self._owned(set_id)

        # Нельзя начать новый тест, пока не завершён предыдущий
        if self.active:
            raise ValueError('Сначала завершите или отмените текущий тест.')

        # Загружаем все карточки набора
        cards = []
        rows = self.db.execute(
            'SELECT id, question, answer FROM cards WHERE set_id=? ORDER BY id',
            (set_id,)
        )
        for row in rows:
            cards.append(dict(row))

        # Собираем уникальные ответы (без учёта регистра и лишних пробелов)
        unique = set()
        for card in cards:
            unique.add(normalized(card['answer']))

        # Для 4 вариантов ответа нужно минимум 4 карточки с разными ответами
        if len(cards) < 4 or len(unique) < 4:
            raise ValueError('Для теста нужны минимум четыре карточки с разными ответами.')

        questions = []

        # Всё сохраняем в одной транзакции: при ошибке изменения откатятся
        with self.db:
            # Удаляем старые варианты ответов для этого набора
            self.db.execute(
                'DELETE FROM answer_options WHERE card_id IN (SELECT id FROM cards WHERE set_id=?)',
                (set_id,)
            )

            for card in cards:
                # Собираем ответы других карточек как неправильные варианты
                different = {}
                for other in cards:
                    key = normalized(other['answer'])
                    if key != normalized(card['answer']):
                        different[key] = other['answer']
                alternatives = list(different.values())

                # Правильный ответ + 3 случайных неправильных
                options = [(card['answer'], 1)]
                for answer in random.sample(alternatives, 3):
                    options.append((answer, 0))

                # Перемешиваем, чтобы правильный ответ не был всегда первым
                random.shuffle(options)

                # Сохраняем варианты в базу и запоминаем их id
                saved = []
                for option_text, is_correct in options:
                    cur = self.db.execute(
                        'INSERT INTO answer_options(card_id, option_text, is_correct) VALUES (?, ?, ?)',
                        (card['id'], option_text, is_correct)
                    )
                    saved.append({'id': cur.lastrowid, 'text': option_text})

                questions.append({
                    'card_id': card['id'],
                    'question': card['question'],
                    'options': saved,
                })

        # Перемешиваем порядок вопросов
        random.shuffle(questions)

        # Запоминаем активный тест (с токеном для проверки при завершении)
        self.active = {
            'set_id': set_id,
            'questions': questions,
            'answers': {},
            'token': secrets.token_urlsafe(24),
        }

        return self._ok(token=self.active['token'], questions=questions)

    except (ValueError, sqlite3.Error) as exc:
        return self._err(exc)


# Отменяет текущий незавершённый тест.
def cancel_test(self):
    self.active = None
    return self._ok()


# Проверяет ответы, считает результат и сохраняет попытку в базу.
def finish_test(self, token, answers):
    try:
        # Проверяем, что тест существует и токен совпадает
        if not self.active or not hmac.compare_digest(str(token), self.active['token']):
            raise ValueError('Тест не найден или уже завершён.')

        questions = self.active['questions']

        # Ответов должно быть столько же, сколько вопросов
        if not isinstance(answers, list) or len(answers) != len(questions):
            raise ValueError('Ответьте на все вопросы.')

        mistakes = []
        correct_count = 0

        # Сверяем каждый ответ с базой — данным из интерфейса не доверяем
        for q, option_id in zip(questions, answers):
            row = self.db.execute(
                'SELECT card_id, option_text, is_correct FROM answer_options WHERE id=?',
                (option_id,)
            ).fetchone()

            # Вариант должен существовать и относиться к нужной карточке
            if row is None or row['card_id'] != q['card_id']:
                raise ValueError('Некорректный вариант ответа.')

            if row['is_correct']:
                correct_count += 1
            else:
                # Нашли ошибку — достаём правильный ответ для разбора
                correct = self.db.execute(
                    'SELECT option_text FROM answer_options WHERE card_id=? AND is_correct=1',
                    (q['card_id'],)
                ).fetchone()
                mistakes.append({
                    'question': q['question'],
                    'selected': row['option_text'],
                    'correct': correct['option_text'],
                })

        # Сохраняем попытку в базу
        with self.db:
            self.db.execute(
                'INSERT INTO test_attempts(set_id, total_questions, correct_answers, completed_at) '
                'VALUES (?, ?, ?, ?)',
                (self.active['set_id'], len(questions), correct_count, timestamp())
            )

        self.active = None

        return self._ok(
            total=len(questions),
            correct=correct_count,
            percentage=round(100 * correct_count / len(questions)),
            mistakes=mistakes,
        )

    except (ValueError, sqlite3.Error) as exc:
        return self._err(exc)