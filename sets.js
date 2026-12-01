// Отображение библиотеки учебных наборов
async function library() {
    const account = await api('profile'); // Получаем данные текущего пользователя
    if (!account) return; // Прекращаем выполнение при ошибке получения данных

    user = account.username; // Получаем логин пользователя

    let r = await api('list_sets'); // Загружаем учебные наборы из базы данных
    if (!r) return; // Прекращаем выполнение при ошибке загрузки наборов

    let sets = r.sets; // Получаем список учебных наборов
    let totalCards = sets.reduce((n, x) => n + Number(x.card_count || 0), 0); // Подсчитываем общее количество карточек

    // Формируем главный экран библиотеки
    shell(
        '<div class="library-top">' +
            '<div>' +
                '<h1>Привет, ' + esc(user) + '! <span class="wave">👋</span></h1>' +
                '<p class="lead">Готова учиться сегодня? Выбирай набор и начинай!</p>' +
            '</div>' +
            '<div class="library-search">' +
                '<input class="field" id="search" placeholder="⌕ Поиск наборов...">' +
            '</div>' +
        '</div>' +

        '<div class="stats-row">' +
            '<div class="stat-tile">' +
                '<span class="tile-icon purple">▱</span>' +
                '<div>' +
                    '<strong>' + sets.length + '</strong>' +
                    '<small>Наборов</small>' +
                '</div>' +
            '</div>' +

            '<div class="stat-tile">' +
                '<span class="tile-icon blue">▣</span>' +
                '<div>' +
                    '<strong>' + totalCards + '</strong>' +
                    '<small>Карточек</small>' +
                '</div>' +
            '</div>' +

            '<div class="stat-tile">' +
                '<span class="tile-icon green">✓</span>' +
                '<div>' +
                    '<strong>StudyCards</strong>' +
                    '<small>Учись в своём темпе</small>' +
                '</div>' +
            '</div>' +
        '</div>' +

        '<div class="section-header">' +
            '<h2>Мои наборы</h2>' +
            '<div class="row">' +
                '<button class="btn" id="new">＋ Создать набор</button>' +
                '<button class="btn secondary" id="quickimport">⇩ Импорт файла</button>' +
            '</div>' +
        '</div>' +

        '<div class="library-filters">' +
            '<button class="filter-chip active" data-filter="all">Все наборы</button>' +
            '<button class="filter-chip" data-filter="recent">Недавние</button>' +
        '</div>' +

        '<div class="grid library-grid" id="list"></div>'
    );

    document.getElementById('new').onclick = () => nav('create'); // Переходим к созданию набора
    document.getElementById('quickimport').onclick = () => nav('io'); // Переходим к импорту и экспорту

    let filter = 'all'; // По умолчанию отображаем все наборы

    // Отображение наборов с учётом поиска и выбранного фильтра
    function draw(q = '') {

        // Ищем наборы по названию и описанию без учёта регистра
        let arr = sets.filter(s =>
            (s.title + ' ' + (s.description || ''))
                .toLowerCase()
                .includes(q.toLowerCase())
        );

        if (filter === 'recent') arr = arr.slice(0, 5); // Оставляем пять последних наборов

        const art = ['📖', '🧮', '🧬', '🔬', '🌍', '💻', '📝', '🎨']; // Иконки для оформления наборов

        // Формируем карточки учебных наборов
        // Получаем область отображения наборов
        const list = document.getElementById('list');
        list.innerHTML = '';

        // Проверяем наличие учебных наборов
        if (arr.length === 0) {
            list.innerHTML = `
                <div class="panel empty">
                    Наборов пока нет. Создайте первый учебный набор.
                </div>
            `;
        } else {
            // Формируем каждый учебный набор
            for (let i = 0; i < arr.length; i++) {
                let s = arr[i]; // Получаем текущий набор

                let card = document.createElement('div'); // Создаём элемент набора
                card.className = 'panel setcard new-setcard';

                card.innerHTML = `
                    <div class="set-cover">
                        <span class="cover-icon"></span>
                    </div>

                    <div class="set-details">
                        <h3 class="set-title"></h3>
                        <p class="muted set-description"></p>
                        <div class="set-meta"></div>
                        <p class="muted test-result"></p>

                        <div class="row actions">
                            <button class="btn" data-study>▶ Изучать</button>
                            <button class="btn secondary" data-test>Тест</button>
                            <button class="icon-btn" data-edit title="Изменить набор">✎</button>
                            <button class="icon-btn delete-icon" data-delete title="Удалить набор">×</button>
                        </div>
                    </div>
                `;

                // Выбираем цвет обложки и иконку набора
                const covers = ['cover-0', 'cover-1', 'cover-2', 'cover-3', 'cover-4', 'cover-5'];
                card.querySelector('.set-cover').classList.add(covers[i % 6]);
                card.querySelector('.cover-icon').textContent = art[i % art.length];

                // Заполняем название и описание набора
                card.querySelector('.set-title').textContent = s.title;
                card.querySelector('.set-description').textContent = s.description || 'Учебный набор карточек';

                // Выводим количество карточек
                card.querySelector('.set-meta').textContent = ['▤', s.card_count, 'карточек'].join(' ');

                // Получаем элемент для отображения результата теста
                let testResult = card.querySelector('.test-result');

                if (s.last_total) {
                    let percent = Math.round(100 * s.last_correct / s.last_total); // Вычисляем процент правильных ответов
                    let score = [s.last_correct, s.last_total].join('/'); // Формируем результат теста

                    testResult.textContent = [
                        'Последний тест: ',
                        score,
                        ' (',
                        percent,
                        '%)'
                    ].join('');
                } else {
                    testResult.remove(); // Убираем результат, если тест ещё не проходили
                }

                // Записываем ID набора в атрибуты кнопок
                card.querySelector('[data-study]').dataset.study = s.id;
                card.querySelector('[data-test]').dataset.test = s.id;
                card.querySelector('[data-edit]').dataset.edit = s.id;
                card.querySelector('[data-delete]').dataset.delete = s.id;

                list.appendChild(card); // Добавляем набор в библиотеку
            }
        }

        // Назначаем кнопкам изучения запуск карточек выбранного набора
        document.querySelectorAll('[data-study]').forEach(b => b.onclick = () => {
            let id = Number(b.dataset.study); // Получаем ID набора для изучения
            startStudy(id); // Запускаем изучение выбранного набора
        });

        // Назначаем кнопкам тестирования запуск теста по выбранному набору
        document.querySelectorAll('[data-test]').forEach(b => b.onclick = () => {
            let id = Number(b.dataset.test); // Получаем ID набора для тестирования
            startQuiz(id); // Запускаем тест по выбранному набору
        });

        // Обрабатываем нажатие на кнопку редактирования набора
        document.querySelectorAll('[data-edit]').forEach(b => b.onclick = () => {
            let id = Number(b.dataset.edit); // Получаем ID выбранного набора
            setId = id; // Сохраняем ID редактируемого набора
            page = 'create'; // Выбираем экран редактирования
            render(); // Отображаем экран редактирования
        });

        // Обрабатываем нажатие на кнопку удаления набора
        document.querySelectorAll('[data-delete]').forEach(b => b.onclick = async () => {
            if (confirm('Удалить набор и его результаты тестирования?')) { // Запрашиваем подтверждение удаления

                let id = Number(b.dataset.delete); // Получаем ID удаляемого набора
                let r = await api('delete_set', id); // Передаём ID удаляемого набора в Python

                if (r) showMessage('Набор удалён'); // Сообщаем об успешном удалении
            }
        });
    }

    draw(); // Отображаем список учебных наборов

    // Обновляем список наборов при вводе текста в строку поиска
    document.getElementById('search').oninput = e => draw(e.target.value);

    // Обрабатываем переключение фильтров библиотеки
    document.querySelectorAll('[data-filter]').forEach(b => b.onclick = () => {
        filter = b.dataset.filter; // Получаем выбранный фильтр

        // Выделяем активный фильтр
        document.querySelectorAll('[data-filter]').forEach(x =>
            x.classList.toggle('active', x === b)
        );

        draw(document.getElementById('search').value); // Обновляем список с учётом поиска и фильтра
    });
}


// Создание и редактирование учебного набора
async function editor() {
    let s = null; // Данные редактируемого набора

    if (setId) { // Проверяем, выбран ли существующий набор
        let r = await api('get_set', setId); // Загружаем набор и его карточки из базы данных
        if (!r) return; // Прекращаем выполнение при ошибке загрузки
        s = r.set; // Сохраняем данные полученного набора
    }

    // Копируем карточки существующего набора или создаём одну пустую карточку
    let cards = s
        ? s.cards.map(x => ({
            ...x
        }))
        : [{
            question: '',
            answer: ''
        }];

    // Формируем экран создания или редактирования набора
    shell(
        '<h1>' + (s ? 'Редактировать набор' : 'Создать набор') + '</h1>' +
        '<p class="lead">Вопросы и правильные ответы</p>' +

        '<form id="form">' +
            '<div class="panel">' +
                '<div class="form-group">' +
                    '<label>Название</label>' +
                    '<input class="field" id="title" required value="' + esc(s?.title || '') + '">' +
                '</div>' +

                '<div class="form-group">' +
                    '<label>Описание</label>' +
                    '<textarea class="field" id="desc">' + esc(s?.description || '') + '</textarea>' +
                '</div>' +
            '</div>' +

            '<h2 style="margin-top:24px">Карточки</h2>' +

            '<div id="cards" class="stack"></div>' +

            '<div class="row" style="margin-top:16px">' +
                '<button class="btn secondary" id="add" type="button">' +
                    '＋ Добавить карточку' +
                '</button>' +

                '<button class="btn right">' +
                    (s ? 'Сохранить изменения' : 'Создать набор') +
                '</button>' +
            '</div>' +
        '</form>'
    );

    // Сохранение введённых вопросов и ответов в массив карточек
    function sync() {

        // Получаем вопросы из полей ввода и записываем их в соответствующие карточки
        document.querySelectorAll('[data-q]').forEach(el => {
            let index = Number(el.dataset.q); // Получаем индекс карточки
            cards[index].question = el.value; // Записываем введённый вопрос в карточку
        });

        // Получаем ответы из полей ввода и записываем их в соответствующие карточки
        document.querySelectorAll('[data-a]').forEach(el => {
            let index = Number(el.dataset.a); // Получаем индекс карточки
            cards[index].answer = el.value; // Записываем введённый ответ в карточку
        });
    }

    // Отображение карточек в форме редактирования
    function draw() {

        // Создаём поля для вопроса и ответа каждой карточки
        document.getElementById('cards').innerHTML = cards.map((c, i) =>
            '<div class="panel">' +
                '<div class="row between">' +
                    '<h3>Карточка ' + (i + 1) + '</h3>' +

                    '<button type="button" class="btn danger" data-remove="' + i + '">' +
                        'Удалить' +
                    '</button>' +
                '</div>' +

                '<div class="form-group">' +
                    '<label>Вопрос</label>' +
                    '<textarea class="field" data-q="' + i + '" required>' +
                        esc(c.question) +
                    '</textarea>' +
                '</div>' +

                '<div class="form-group">' +
                    '<label>Правильный ответ</label>' +
                    '<input class="field" data-a="' + i + '" required value="' + esc(c.answer) + '">' +
                '</div>' +
            '</div>'
        ).join('');

        // Обрабатываем нажатие на кнопку удаления карточки
        document.querySelectorAll('[data-remove]').forEach(b => b.onclick = () => {
            sync(); // Сохраняем введённые вопросы и ответы перед удалением
            let index = Number(b.dataset.remove); // Получаем индекс удаляемой карточки
            cards.splice(index, 1); // Удаляем выбранную карточку из массива
            draw(); // Обновляем отображение карточек
        });
    }

    draw(); // Отображаем карточки при открытии редактора

    // Обрабатываем нажатие на кнопку добавления карточки
    document.getElementById('add').onclick = () => {
        sync(); // Сохраняем содержимое существующих карточек

        cards.push({ // Добавляем новую пустую карточку в массив
            question: '', // Пустой вопрос
            answer: '' // Пустой ответ
        });

        draw(); // Обновляем отображение карточек
    };

    // Обрабатываем отправку формы создания или редактирования набора
    document.getElementById('form').onsubmit = async e => {
        e.preventDefault(); // Отменяем стандартную отправку HTML-формы
        sync(); // Сохраняем введённые вопросы и ответы

        // Передаём данные учебного набора в Python для сохранения в базе данных
        let r = await api(
            'save_set',
            document.getElementById('title').value, // Название набора
            document.getElementById('desc').value, // Описание набора
            cards, // Список карточек
            setId // ID редактируемого набора или null при создании
        );

        if (r) { // Проверяем успешность сохранения набора
            setId = null; // Сбрасываем ID редактируемого набора
            page = 'library'; // Выбираем экран библиотеки
            showMessage('Набор сохранён'); // Сообщаем об успешном сохранении набора
        }
    };
}