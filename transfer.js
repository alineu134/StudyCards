// Функция рисует экран "Импорт / Экспорт".
async function io() {
    // 1. Просим Python дать список всех наборов карточек
    const response = await api('list_sets');

    // Если Python ничего не вернул (например, ошибка) — выходим из функции
    if (!response) return;

    // 2. Делаем HTML-строчки для выпадающего списка <select>.
    // Для каждого набора создаём <option> с id и названием
    const options = response.sets.map((set) =>
        `<option value="${set.id}">${esc(set.title)}</option>`
    ).join('');

    // 3. Рисуем весь экран: заголовок и две панели — импорт и экспорт
    shell(`
        <h1>Импорт / Экспорт</h1>
        <p class="lead">Обмен наборами через JSON-файлы</p>
        <div class="grid">
            <div class="panel io">
                <h2>Импорт набора</h2>
                <p class="muted">Загрузить независимую копию набора из JSON.</p>
                <div class="bottom">
                    <button class="btn" id="import">Выбрать файл</button>
                </div>
            </div>
            <div class="panel io">
                <h2>Экспорт набора</h2>
                <p class="muted">Сохранить выбранный набор в JSON.</p>
                <div class="bottom">
                    <select class="field" id="select">${options}</select>
                    <button class="btn" style="margin-top:12px" id="export" ${response.sets.length ? '' : 'disabled'}>
                        Экспортировать
                    </button>
                </div>
            </div>
        </div>
    `);

    // 4. Говорим: "когда нажмут кнопку экспорта — вызови exportSelectedSet"
    document.getElementById('export').onclick = exportSelectedSet;

    // То же самое для кнопки импорта
    document.getElementById('import').onclick = importSelectedSet;
}


// Экспорт: берём выбранный набор и сохраняем в JSON-файл.
async function exportSelectedSet() {
    // Number(...) превращает строку в число
    const selectedSetId = Number(document.getElementById('select').value);

    // Просим Python сохранить этот набор в файл
    const response = await api('export_set', selectedSetId);

    // Если ответ есть и пользователь не нажал "Отмена" в диалоге сохранения —
    // показываем сообщение с путём к файлу
    if (response && !response.cancelled) {
        showMessage('Файл сохранён: ' + response.path);
    }
}


// Импорт: читаем JSON-файл, показываем предпросмотр,
// потом сохраняем набор в базу. Если имя занято — просим новое.
async function importSelectedSet() {
    // 1. Python открывает окно выбора файла и читает JSON.
    // В базу пока ничего не пишет — только готовит данные для просмотра
    const preview = await api('preview_import');

    // Если пользователь закрыл окно или нажал "Отмена" — выходим
    if (!preview || preview.cancelled) return;

    // 2. Показываем окно предпросмотра.
    // Ждём, пока пользователь нажмёт "Импортировать" или "Отмена".
    // new Promise(...) — способ дождаться действия пользователя
    const approved = await new Promise(resolve => {
        // Находим место на странице, куда вставим окно
        const layer = document.getElementById('profile-layer');

        layer.innerHTML = `
            <div class="modalbg">
                <div class="modal" role="dialog" aria-modal="true" style="max-height:85vh;overflow:auto">
                    <h2>Предварительный просмотр</h2>
                    <h3>${esc(preview.title)}</h3>
                    <p>${esc(preview.description)}</p>
                    <p>Карточек: ${preview.cards.length}</p>
                    <div>
                        ${preview.cards.map((c, i) => `
                            <p><b>${i + 1}. ${esc(c.question)}</b> — ${esc(c.answer)}</p>
                        `).join('')}
                    </div>
                    <div class="row">
                        <button class="btn" id="approve-import">Импортировать</button>
                        <button class="btn secondary" id="reject-import">Отмена</button>
                    </div>
                </div>
            </div>
        `;

        // Функция закрывает окно и сообщает "true" (импортируем) или "false" (отмена)
        const close = value => {
            layer.innerHTML = '';
            resolve(value);
        };

        // Кнопка "Импортировать" — закрываем окно с ответом true
        document.getElementById('approve-import').onclick = () => close(true);

        // Кнопка "Отмена" — закрываем окно с ответом false
        document.getElementById('reject-import').onclick = () => close(false);
    });

    // Если пользователь нажал "Отмена" — говорим Python, что импорт не нужен
    if (!approved) {
        await api('cancel_import');
        return;
    }

    // 3. Просим Python сохранить набор в базу.
    // Если название занято, спрашиваем новое до получения свободного.
    // Python повторно использует тот же файл, не открывая окно выбора
    let response = await api('import_set', preview.title);

    // Если название уже занято (response.conflict === true) —
    // спрашиваем новое имя и пробуем снова. Повторяем, пока не получится.
    // Python при этом файл заново не читает — использует тот же
    while (response && response.conflict) {
        // Спрашиваем у пользователя новое название.
        // prompt вернёт null, если нажали "Отмена"
        const newTitle = prompt(
            'Название «' + response.title + '» уже занято. Введите свободное название:',
            ''
        );

        // Пользователь нажал "Отмена" — прекращаем импорт
        if (newTitle === null) {
            await api('cancel_import');
            return;
        }

        // Пользователь ввёл пустую строку (или одни пробелы) — просим заново
        if (!newTitle.trim()) {
            alert('Название набора не может быть пустым.');
            continue;
        }

        // Пробуем сохранить с новым именем
        response = await api('import_set', newTitle.trim());
    }

    // Если импорт прошёл и пользователь ничего не отменил —
    // показываем сообщение об успехе
    if (response && !response.cancelled) {
        showMessage('Набор импортирован: ' + response.title);
    }
}