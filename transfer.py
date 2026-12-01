import json  # Нужен для чтения и записи JSON-файлов
from pathlib import Path  # Удобный способ работать с путями и файлами


# Эта функция открывает стандартное окно Windows:
# - для импорта — «Выберите файл»
# - для экспорта — «Сохранить как»
# Возвращает путь к файлу или None, если пользователь нажал «Отмена».
def _file_path(self, mode):
    import tkinter as tk  # tkinter — стандартная библиотека для окон
    from tkinter import filedialog  # filedialog умеет показывать диалоги выбора файла

    # Создаём невидимое окно. Оно нужно только как «родитель» для диалога,
    # чтобы окно выбора файла появилось поверх остальных.
    root = tk.Tk()
    root.withdraw()  # Скрываем само окно — оно нам не нужно
    root.attributes('-topmost', True)  # Чтобы диалог был поверх всех окон

    try:
        if mode == 'open':
            # Режим «открыть» — показываем окно выбора файла
            path = filedialog.askopenfilename(
                parent=root,
                title='Импорт набора StudyCards',
                filetypes=[('Наборы JSON', '*.json'), ('Все файлы', '*.*')],
            )
        else:
            # Режим «сохранить» — показываем окно сохранения файла
            path = filedialog.asksaveasfilename(
                parent=root,
                title='Экспорт набора StudyCards',
                defaultextension='.json',          # По умолчанию добавит .json
                initialfile='StudyCards.json',     # Имя файла по умолчанию
                filetypes=[('Наборы JSON', '*.json')],
            )
        # Если пользователь закрыл окно или нажал «Отмена» — путь будет пустой,
        # поэтому возвращаем None
        return path or None
    finally:
        # В любом случае (даже если была ошибка) закрываем скрытое окно,
        # чтобы оно не висело в памяти
        root.destroy()


# Берёт набор из базы и сохраняет его в JSON-файл на диск.
# В файл попадают только название, описание и карточки —
# без id из базы и без паролей, чтобы файл можно было передать другому.
def export_set(self, set_id):
    try:
        # Загружаем набор из базы по его id
        s = self.get_set(set_id)
        if not s['ok']:
            return s  # Если набора нет — возвращаем ошибку

        # Спрашиваем у пользователя, куда сохранить файл
        path = self._file_path('save')
        if not path:
            return self._ok(cancelled=True)  # Пользователь нажал «Отмена»

        # Если пользователь не написал расширение — добавляем .json сами
        if not path.lower().endswith('.json'):
            path += '.json'

        # Готовим объект, который запишем в файл
        data = {
            'format': 'StudyCards',   # Чтобы при импорте понять, что это наш формат
            'version': 1,             # Версия формата — пригодится в будущем
            'title': s['set']['title'],
            'description': s['set']['description'],
            'cards': [],
        }
        
        # Копируем только вопрос и ответ — лишние поля из базы не нужны
        for card in s['set']['cards']:
            data['cards'].append({
                'question': card['question'],
                'answer': card['answer'],
            })

        # Записываем файл в UTF-8 (чтобы русские буквы не ломались)
        # indent=2 — чтобы файл был красиво отформатирован и читался глазами
        Path(path).write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding='utf-8',
        )

        # Возвращаем путь — JS покажет его пользователю
        return self._ok(path=path)

    except (ValueError, OSError, RuntimeError, AttributeError) as exc:
        # Если что-то пошло не так — возвращаем понятную ошибку
        return self._err(exc)


# Читает JSON-файл и возвращает его содержимое для показа пользователю.
# В базу ничего не пишет — только проверяет, что файл корректный.
# Пользователь сначала смотрит предпросмотр и решает: импортировать или нет.
def preview_import(self):
    try:
        self._guard()  # Проверяем, что пользователь авторизован

        # Забываем путь от прошлого импорта (если он был)
        self.pending_import = None

        # Спрашиваем, какой файл открыть
        path = self._file_path('open')
        if not path:
            return self._ok(cancelled=True)  # Пользователь нажал «Отмена»

        # Не даём открыть слишком большой файл — больше 3 МБ
        if Path(path).stat().st_size > 3_000_000:
            raise ValueError('Размер файла не должен превышать 3 МБ.')

        # Читаем файл и превращаем JSON-текст в словарь Python
        # utf-8-sig — чтобы не сломаться, если в файле есть BOM
        data = json.loads(Path(path).read_text(encoding='utf-8-sig'))

        # Проверяем, что в файле есть название и оно не пустое
        if (
            not isinstance(data, dict) 
            or not isinstance(data.get('title'), str) 
            or not data['title'].strip()
        ):
            raise ValueError('Некорректное название набора.')

        # Проверяем, что карточек от 1 до 5000 (защита от пустых и огромных файлов)
        cards = data.get('cards')
        if not isinstance(cards, list) or not 1 <= len(cards) <= 5000:
            raise ValueError('Некорректное количество карточек.')

        # Проверяем каждую карточку: должна быть словарём,
        # а question и answer — непустыми строками
        valid = True
        for card in cards:
            if not isinstance(card, dict):
                valid = False
                break
            for key in ('question', 'answer'):
                if not isinstance(card.get(key), str) or not card[key].strip():
                    valid = False
                    
        if not valid:
            raise ValueError('Файл содержит неправильные карточки.')

        # Запоминаем путь к файлу: если пользователь согласится,
        # import_set не будет снова открывать окно выбора, а прочитает этот же файл
        self.pending_import = path

        # Возвращаем данные для предпросмотра
        return self._ok(
            title=data['title'],
            description=str(data.get('description', '')),
            cards=cards,
        )

    except (ValueError, OSError, RuntimeError) as exc:
        return self._err(exc)


# Сохраняет набор в базу из ранее прочитанного JSON-файла.
# Если название уже занято — возвращает conflict=True,
# чтобы JS спросил у пользователя новое имя и вызвал функцию снова.
def import_set(self, new_title=None):
    try:
        self._guard()  # Проверяем, что пользователь авторизован

        # Если пришло новое имя — используем уже прочитанный файл (pending_import),
        # чтобы не открывать окно выбора повторно.
        # Если новое имя не пришло — значит это первый вызов, открываем файл.
        if new_title is not None and self.pending_import:
            path = self.pending_import
        else:
            path = self._file_path('open')
            
        if not path:
            return self._ok(cancelled=True)  # Пользователь нажал «Отмена»

        # Снова проверяем размер — на случай, если файл подменили
        if Path(path).stat().st_size > 3_000_000:
            raise ValueError('Размер файла не должен превышать 3 МБ.')

        # Читаем JSON и превращаем в словарь Python
        data = json.loads(Path(path).read_text(encoding='utf-8-sig'))

        # Проверяем базовую структуру: это словарь, в нём есть карточки (1–5000)
        if (
            not isinstance(data, dict) 
            or not isinstance(data.get('cards'), list) 
            or not data['cards'] 
            or len(data['cards']) > 5000
        ):
            raise ValueError('Неверный формат файла StudyCards.')

        # Название берём либо переданное (новое, свободное),
        # либо из файла, если пользователь его не менял
        if new_title is not None:
            title = str(new_title).strip()
        else:
            title = str(data.get('title', '')).strip()
            
        cards = data['cards']

        # Проверяем, что все карточки имеют строковые question и answer
        valid = True
        for card in cards:
            if (
                not isinstance(card, dict) 
                or not isinstance(card.get('question'), str) 
                or not isinstance(card.get('answer'), str)
            ):
                valid = False
                
        if not valid:
            raise ValueError('Файл содержит неправильные карточки.')

        # Пробуем сохранить набор в базу через save_set
        result = self.save_set(title, str(data.get('description', '')), cards)

        if result['ok']:
            # Всё сохранилось — импорт завершён, путь к файлу больше не нужен
            self.pending_import = None
            result['title'] = title
        elif 'названием' in result.get('error', ''):
            # Название уже занято — запоминаем путь и просим JS спросить новое имя.
            # JS вызовет import_set('Новое имя'), и мы повторим с этим же файлом.
            self.pending_import = path
            return self._ok(conflict=True, title=title)

        return result

    except (ValueError, OSError, RuntimeError, AttributeError, json.JSONDecodeError) as exc:
        return self._err(exc)


# Отменяет незавершённый импорт: забывает путь к выбранному файлу.
# Вызывается, если пользователь передумал на этапе ввода нового названия.
def cancel_import(self):
    self.pending_import = None
    return self._ok(cancelled=True)


# Импортирует набор из готового JSON-текста (не из файла).
# Удобно для тестов: можно передать строку и проверить результат.
def import_text(self, raw, title=None):
    try:
        data = json.loads(raw)  # Превращаем строку в словарь
        if not isinstance(data, dict) or not isinstance(data.get('cards'), list):
            raise ValueError('Неверный формат файла.')
            
        return self.save_set(
            title or data.get('title', ''),
            data.get('description', ''),
            data['cards'],
        )
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        return self._err(exc)