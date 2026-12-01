from common import timestamp
import sqlite3


# получение всех наборов текущего пользователя
def list_sets(self):
    try:
        self._guard()  # Проверяем вошёл ли пользователь в аккаунт

        # Получаем наборы, количество карточек и результаты последнего теста
        rows = self.db.execute('''
            SELECT s.id, s.title, s.description, s.created_at,
           COUNT(c.id) AS card_count,
           (SELECT correct_answers FROM test_attempts
            WHERE set_id = s.id
            ORDER BY id DESC LIMIT 1) AS last_correct,
           (SELECT total_questions FROM test_attempts
            WHERE set_id = s.id
            ORDER BY id DESC LIMIT 1) AS last_total
            FROM study_sets s
            LEFT JOIN cards c ON c.set_id = s.id
            WHERE s.user_id = ?
            GROUP BY s.id
            ORDER BY s.id DESC
        ''', (self.user_id,)).fetchall()
        # Формируем список наборов
        sets = []
        for row in rows:
            sets.append(dict(row))
        return self._ok(sets=sets)
    except ValueError as exc:
        return self._err(exc)


# Получение выбранного набора и его карточек
def get_set(self, set_id):
    try:
        s = self._owned(set_id)  # Проверяем принадлежность набора пользователю

        # Загружаем все карточки выбранного набора
        cards = self.db.execute('''
            SELECT id, question, answer
            FROM cards
            WHERE set_id = ?
            ORDER BY id
        ''', (set_id,)).fetchall()

        # Добавляем карточки к данным набора
        result = dict(s)
        result['cards'] = []
        for card in cards:
            result['cards'].append(dict(card))
        return self._ok(set=result)
    except ValueError as exc:
        return self._err(exc)


# Создание нового набора или редактирование существующего
def save_set(self, title, description, cards, set_id=None):
    try:
        self._guard() # Проверяем авторизацию пользователя
        # Проверяем наличие названия и хотя бы одной карточки
        title = title.strip()# Удаляем пробелы в начале и конце названия набора
        if not title: # Проверяем наличие названия набора
            raise ValueError('Укажите название набора.')
        if not isinstance(cards, list) or not cards: # Проверяем, что передан непустой список карточек
            raise ValueError('Добавьте хотя бы одну карточку.')

        # Проверяем заполненность вопросов и ответов
        clean = []
        for card in cards:
            question = str(card.get('question', '')).strip()# Получаем вопрос и ответ карточки, удаляем пробелы в начале и конце
            answer = str(card.get('answer', '')).strip()
            if not question or not answer:
                raise ValueError('Заполните вопрос и ответ каждой карточки.')
            clean.append((card.get('id') if set_id is not None else None, question, answer))# Добавляем проверенную карточку в список, сохраняя её ID при редактировании набора

        # Проверяем доступ к набору и запрещаем редактирование во время теста
        if set_id is not None: # Проверяем редактируется ли существующий набор
            self._owned(set_id) # принадлежит ли набор текущему пользователю
            if self.active and self.active['set_id'] == set_id: # проходит ли пользователь тест по этому набору
                raise ValueError('Нельзя изменять набор во время теста.')# запрет редактирования набора и вывол ошибки

        # Проверяем, существует ли у пользователя набор с таким названием
        existing = self.db.execute('''
            SELECT id
            FROM study_sets
            WHERE user_id = ? AND title = ?
        ''', (self.user_id, title)).fetchone()
        if existing and existing['id'] != set_id:# Проверяем, занято ли название другим набором
            raise ValueError('Набор с таким названием уже существует. Введите другое название.')

        # Сохраняем все изменения вместе или отменяем их при ошибке
        with self.db:
            if set_id is None:
                # Создаём новый набор и получаем его ID
                cur = self.db.execute('''
                    INSERT INTO study_sets (user_id, title, description, created_at)
                    VALUES (?, ?, ?, ?)
                ''', (self.user_id, title, description or '', timestamp()))
                set_id = cur.lastrowid
            else:
                # Обновляем название и описание существующего набора
                self.db.execute('''
                    UPDATE study_sets
                    SET title = ?, description = ?
                    WHERE id = ?
                ''', (title, description or '', set_id))

            # Получаем существующие карточки и их идентификаторы
            old = {}
            rows = self.db.execute('''
                SELECT *
                FROM cards
                WHERE set_id = ?
            ''', (set_id,))
            for row in rows:
                old[row['id']] = (row['question'], row['answer'])

            # Собираем ID карточек, которые остались в наборе
            kept = []
            for cid, q, a in clean:
                if cid is not None:
                    kept.append(cid)

            # Проверяем отсутствие повторяющихся и чужих ID карточек
            invalid = len(set(kept)) != len(kept)
            for cid in kept:
                if cid not in old:
                    invalid = True
            if invalid:
                raise ValueError('Некорректный идентификатор карточки.')

            # Определяем и удаляем карточки, которые убрал пользователь
            removed = []
            for cid in old:
                if cid not in kept:
                    removed.append(cid)
            for cid in removed:
                self.db.execute('''
                    DELETE FROM cards
                    WHERE id = ?
                ''', (cid,))

            # Добавляем новые карточки и обновляем изменённые
            for cid, q, a in clean:
                if cid is None:
                    self.db.execute('''
                        INSERT INTO cards (set_id, question, answer)
                        VALUES (?, ?, ?)
                    ''', (set_id, q, a))
                elif old[cid] != (q, a):
                    self.db.execute('''
                        UPDATE cards
                        SET question = ?, answer = ?
                        WHERE id = ?
                    ''', (q, a, cid))

            # Проверяем, изменились ли количество или содержимое карточек
            changed = len(old) != len(kept)
            for cid, q, a in clean:
                if cid is None or old[cid] != (q, a):
                    changed = True

            # Удаляем устаревшие варианты ответов для тестирования
            if changed:
                self.db.execute('''
                    DELETE FROM answer_options
                    WHERE card_id IN (
                        SELECT id
                        FROM cards
                        WHERE set_id = ?
                    )
                ''', (set_id,))

        return self._ok(set_id=set_id)
    except (ValueError, sqlite3.IntegrityError) as exc:
        return self._err(exc)


# Удаление учебного набора
def delete_set(self, set_id):
    try:
        self._owned(set_id)  # Проверяем принадлежность набора пользователю

        # Запрещаем удаление набора во время тестирования
        if self.active and self.active['set_id'] == set_id:# Проверяем, идёт ли тест по этому набору
            raise ValueError('Нельзя удалить набор во время теста.') # нельзя удалить и создание ошибки

        # Удаляем набор, связанные записи удаляются автоматически
        with self.db:
            self.db.execute('''
                DELETE FROM study_sets
                WHERE id = ?
            ''', (set_id,))

        return self._ok()
    except ValueError as exc: #возникшая ошибка сохраняется в переменную exc
        return self._err(exc)