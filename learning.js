// Универсальная функция: показывает список наборов и просит выбрать один.
// title  — заголовок экрана (например, "Изучение")
// action — текст на кнопке (например, "Изучать")
// fn     — функция, которая запустится после выбора (получит id набора)
async function choose(title, action, fn) {
    // 1. Запрашиваем у Python список всех наборов
    let r = await api('list_sets');
    if (!r) return;

    // 2. Рисуем экран: заголовок и сетку с панелями наборов.
    // Если наборов нет — показываем заглушку "Создайте учебный набор"
    shell(`
        <h1>${title}</h1>
        <p class="lead">Выберите набор</p>
        <div class="grid">
            ${r.sets.map(s => `
                <div class="panel">
                    <h3>${esc(s.title)}</h3>
                    <p class="muted">${s.card_count} карточек</p>
                    <button class="btn" data-pick="${s.id}">${action}</button>
                </div>
            `).join('') || '<div class="panel empty">Создайте учебный набор</div>'}
        </div>
    `);

    // 3. Навешиваем обработчики на все кнопки "Выбрать".
    // При клике берём id из data-pick и передаём в fn (приводим к числу через +).
    document.querySelectorAll('[data-pick]').forEach(b => {
        b.onclick = () => fn(+b.dataset.pick);
    });
}

// Загружает карточки выбранного набора и запускает режим изучения.
async function startStudy(id) {
    // 1. Загружаем набор по id из Python
    let r = await api('get_set', id);
    if (!r) return;

    // 2. Если в наборе нет карточек — сообщаем и выходим
    if (!r.set.cards.length) {
        alert('В наборе нет карточек.');
        return;
    }

    // 3. Создаём объект study с начальным состоянием:
    //    set     — сам набор с карточками
    //    index   — номер текущей карточки (начинаем с 0)
    //    flipped — показан ли ответ
    //    done    — завершено ли изучение
    study = {
        set: r.set,
        index: 0,
        flipped: false,
        done: false
    };

    // 4. Переключаемся на страницу изучения и перерисовываем экран
    page = 'study';
    render();
}

// Режим изучения: показывает текущую карточку, вопрос/ответ и кнопки.
async function studying() {
    // 1. Если набор не выбран — показываем список для выбора
    if (!study) return choose('Изучение', 'Изучать', startStudy);

    let { set: s, index: i, flipped, done } = study;

    // 2. Если изучение уже завершено — показываем финальный экран
    if (done) {
        shell(`
            <div class="panel" style="text-align:center">
                <h1>Изучение завершено</h1>
                <p class="lead">Изучено ${s.cards.length} карточек</p>
                <button class="btn" id="again">Повторить набор</button>
                <button class="btn secondary" id="back">Вернуться в библиотеку</button>
            </div>
        `);

        document.getElementById('again').onclick = () => startStudy(s.id);
        document.getElementById('back').onclick = () => nav('library');
        return;
    }

    // 3. Берём текущую карточку
    let c = s.cards[i];

    // 4. Рисуем экран изучения:
    //    - заголовок и прогресс-бар
    //    - вопрос
    //    - ответ (только если flipped === true)
    //    - кнопки Назад / Показать ответ / Далее
    shell(`
        <h1>Изучение: ${esc(s.title)}</h1>
        <p class="lead">Карточка ${i + 1} из ${s.cards.length}</p>
        <div class="progress">
            <div style="width:${100 * (i + 1) / s.cards.length}%"></div>
        </div>
        <div class="cardstudy" style="margin-top:22px">
            <div class="small muted">Вопрос</div>
            ${esc(c.question)}
            ${flipped ? `
                <hr class="divider" style="width:80%">
                <div class="small muted">Ответ</div>
                <div class="answer">${esc(c.answer)}</div>
            ` : ''}
        </div>
        <div class="row between" style="margin-top:20px">
            <button class="btn secondary" id="prev" ${i ? '' : 'disabled'}>Назад</button>
            <div class="row">
                <button class="btn secondary" id="flip">
                    ${flipped ? 'Скрыть ответ' : 'Показать ответ'}
                </button>
                <button class="btn" id="next">
                    ${i === s.cards.length - 1 ? 'Завершить изучение' : 'Далее'}
                </button>
            </div>
        </div>
    `);

    // 5. Кнопка "Назад" — переходим к предыдущей карточке
    document.getElementById('prev').onclick = () => {
        study.index--;
        study.flipped = false;
        render();
    };

    // 6. Кнопка "Показать/Скрыть ответ" — переключаем флаг flipped
    document.getElementById('flip').onclick = () => {
        study.flipped = !study.flipped;
        render();
    };

    // 7. Кнопка "Далее" / "Завершить изучение"
    document.getElementById('next').onclick = () => {
        if (i === s.cards.length - 1) {
            // Последняя карточка: чтобы завершить, нужно сначала показать ответ
            if (!flipped) {
                alert('Сначала покажите ответ.');
                return;
            }
            study.done = true;
        } else {
            // Не последняя карточка: переходим к следующей
            study.index++;
            study.flipped = false;
        }
        render();
    };
}

// Запускает тест: создаёт его на стороне Python и сохраняет вопросы.
async function startQuiz(id) {
    // 1. Если уже был начатый тест — отменяем его
    if (quiz) {
        await api('cancel_test');
        quiz = null;
    }

    // 2. Просим Python создать новый тест для выбранного набора
    let r = await api('start_test', id);
    if (!r) return;

    // 3. Сохраняем состояние теста:
    //    token     — уникальный id теста на стороне Python
    //    questions — список вопросов с вариантами
    //    index     — номер текущего вопроса
    //    answers   — выбранные ответы (по индексу вопроса)
    quiz = {
        token: r.token,
        questions: r.questions,
        index: 0,
        answers: []
    };

    // 4. Переключаемся на страницу теста и перерисовываем экран
    page = 'test';
    render();
}

// Режим тестирования: показывает вопрос, варианты ответов и кнопки.
async function testing() {
    // 1. Если тест не создан — показываем список наборов для выбора
    if (!quiz) return choose('Тестирование', 'Начать тест', startQuiz);

    // 2. Берём текущий вопрос и уже выбранный ответ (если есть)
    let q = quiz.questions[quiz.index];
    let selected = quiz.answers[quiz.index];

    // 3. Рисуем экран теста:
    //    - номер вопроса и прогресс
    //    - текст вопроса
    //    - варианты ответов (А, Б, В, Г)
    //    - кнопки "Отменить тест" и "Следующий вопрос"
    shell(`
        <h1>Тестирование</h1>
        <p class="lead">Вопрос ${quiz.index + 1} из ${quiz.questions.length}</p>
        <div class="progress" style="margin-bottom:20px">
            <div style="width:${100 * quiz.index / quiz.questions.length}%"></div>
        </div>
        <div class="panel" style="max-width:780px">
            <h2>${esc(q.question)}</h2>
            <div class="stack">
                ${q.options.map((o, i) => `
                    <button class="option ${selected === o.id ? 'selected' : ''}" data-option="${o.id}">
                        ${'АБВГ'[i]}. ${esc(o.text)}
                    </button>
                `).join('')}
            </div>
            <div class="row between" style="margin-top:20px">
                <button class="btn secondary" id="cancel">Отменить тест</button>
                <button class="btn" id="next" ${selected === undefined ? 'disabled' : ''}>
                    ${quiz.index === quiz.questions.length - 1 ? 'Завершить тест' : 'Следующий вопрос'}
                </button>
            </div>
        </div>
    `);

    // 4. Клик по варианту ответа — запоминаем выбор и перерисовываем
    document.querySelectorAll('[data-option]').forEach(b => {
        b.onclick = () => {
            quiz.answers[quiz.index] = +b.dataset.option;
            render();
        };
    });

    // 5. Кнопка "Отменить тест" — подтверждение, отмена и возврат в библиотеку
    document.getElementById('cancel').onclick = async () => {
        if (confirm('Отменить тест?')) {
            await api('cancel_test');
            quiz = null;
            nav('library');
        }
    };

    // 6. Кнопка "Следующий вопрос" / "Завершить тест"
    document.getElementById('next').onclick = async () => {
        if (quiz.index === quiz.questions.length - 1) {
            // Последний вопрос — отправляем все ответы в Python и ждём результат
            let r = await api('finish_test', quiz.token, quiz.answers);
            if (r) {
                result = r;
                quiz = null;
                page = 'results';
                render();
            }
        } else {
            // Не последний — переходим к следующему вопросу
            quiz.index++;
            render();
        }
    };
}

// Показывает результаты теста: процент, число ошибок и разбор.
function results() {
    // 1. Если результатов нет (например, перезагрузили страницу) — в библиотеку
    if (!result) return nav('library');

    // 2. Рисуем экран результатов:
    //    - крупный процент
    //    - количество правильных ответов и ошибок
    //    - кнопки "Посмотреть ошибки" и "Вернуться в библиотеку"
    //    - скрытый блок с разбором ошибок
    shell(`
        <h1>Результаты тестирования</h1>
        <p class="lead">Тест завершён</p>
        <div class="panel" style="max-width:820px;text-align:center">
            <div class="resultnum">${result.percentage}%</div>
            <div class="grid">
                <div class="panel">
                    <div class="stat">${result.correct}</div>
                    Правильных ответов
                </div>
                <div class="panel">
                    <div class="stat">${result.total - result.correct}</div>
                    Ошибок
                </div>
            </div>
            <div class="row" style="justify-content:center;margin-top:24px">
                <button class="btn secondary" id="errors">Посмотреть ошибки</button>
                <button class="btn" id="back">Вернуться в библиотеку</button>
            </div>
        </div>
        <div id="mistakes" class="panel hidden" style="margin-top:20px;max-width:820px">
            <h2>Разбор ошибок</h2>
            ${result.mistakes.map((m, i) => `
                <div class="questionline">
                    <b>${i + 1}. ${esc(m.question)}</b>
                    <p style="color:#b23d58">Ваш ответ: ${esc(m.selected)}</p>
                    <p style="color:#267b50">Правильный ответ: ${esc(m.correct)}</p>
                </div>
            `).join('') || 'Ошибок нет!'}
        </div>
    `);

    // 3. Кнопка "Посмотреть ошибки" — сворачивает/разворачивает блок с разбором
    document.getElementById('errors').onclick = () => document.getElementById('mistakes').classList.toggle('hidden');

    // 4. Кнопка "Вернуться в библиотеку" — очищаем результат и переходим
    document.getElementById('back').onclick = () => {
        result = null;
        nav('library');
    };
}