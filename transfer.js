async function io() {
    // 1. Получаем список всех наборов карточек из Python
    const response = await api('list_sets');

    // Если Python ничего не вернул (ошибка) — выходим из функции
    if (!response) return;

    // 2. Формируем HTML-опции для выпадающего списка <select>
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

    // 4. Навешиваем обработчики на кнопки
    $('export').onclick = exportSelectedSet; // Кнопка «Экспортировать» → запускаем экспорт
    $('import').onclick = importSelectedSet; // Кнопка «Выбрать файл» → запускаем импорт
}
// Экспорт: берём выбранный набор и сохраняем в JSON-файл.
async function exportSelectedSet() { 
    const selectedSetId = Number($('select').value); // Number(...) превращает строку в число.
    const response = await api('export_set', selectedSetId); // Просим Python сохранить этот набор в файл.
    if (response && !response.cancelled) { 
        showMessage('Файл сохранён: ' + response.path); // Если ответ есть и пользователь не нажал "Отмена" в диалоге сохранения —
    // показываем сообщение с путём к файлу.
    } 
} 

//  Импорт: читаем JSON-файл, показываем предпросмотр,
// потом сохраняем набор в базу. Если имя занято — просим новое.
async function importSelectedSet() { 
    const preview = await api('preview_import'); //Первый шаг: Python открывает окно выбора файла и читает JSON.
    // В базу пока ничего не пишет — только готовит данные для просмотра.
    if (!preview || preview.cancelled) return; //    // Если пользователь закрыл окно или нажал "Отмена" — выходим.
    const approved = await new Promise(resolve => { // // Второй шаг: показываем окно предпросмотра.
    // Ждём, пока пользователь нажмёт "Импортировать" или "Отмена".
    // new Promise(...) — способ дождаться действия пользователя.
        const layer = $('profile-layer'); //Находим место на странице, куда вставим окно.
        layer.innerHTML = `<div class="modalbg"><div class="modal" role="dialog" aria-modal="true" style="max-height:85vh;overflow:auto"><h2>Предварительный просмотр</h2><h3>${esc(preview.title)}</h3><p>${esc(preview.description)}</p><p>Карточек: ${preview.cards.length}</p><div>${preview.cards.map((c,i)=>`<p><b>${i+1}. ${esc(c.question)}</b> — ${esc(c.answer)}</p>`).join('')}</div><div class="row"><button class="btn" id="approve-import">Импортировать</button><button class="btn secondary" id="reject-import">Отмена</button></div></div></div>`; // Формируем HTML-разметку соответствующего экрана или элемента.
        const close = value => { layer.innerHTML = ''; resolve(value); }; // Функция закрывает окно и сообщает "true" (импортируем) или "false" (отмена).
        $('approve-import').onclick = () => close(true); //Кнопка "Импортировать" — закрываем окно с ответом true.
        $('reject-import').onclick = () => close(false); // Кнопка "Отмена" — закрываем окно с ответом false.
    });
    if (!approved) { //Если пользователь нажал "Отмена" — говорим Python, что импорт не нужен
        await api('cancel_import'); 
        return; 
    } 
    let response = await api('import_set', preview.title); // Третий шаг: просим Python сохранить набор в базу.
    // Если название занято, спрашиваем новое до получения свободного.
    // Python повторно использует тот же файл, не открывая окно выбора.
    while (response && response.conflict) { // Если название уже занято (response.conflict === true)-
    // спрашиваем новое имя и пробуем снова. Повторяем, пока не получится.
    // Python при этом файл заново не читает — использует тот же.
        const newTitle = prompt( //Спрашиваем у пользователя новое название.
        // prompt вернёт null, если нажали "Отмена".
            'Название «' + response.title + '» уже занято. Введите свободное название:', 
            ''
        ); 
        if (newTitle === null) {  // Пользователь нажал "Отмена" — прекращаем импорт.
            await api('cancel_import'); 
            return; 
        }
        if (!newTitle.trim()) { //Пользователь ввёл пустую строку (или одни пробелы)-просим заново.
            alert('Название набора не может быть пустым.'); 
            continue; 
        } 
        response = await api('import_set', newTitle.trim()); // Пробуем сохранить с новым именем.
    }
    if (response && !response.cancelled) { //Если импорт прошёл и пользователь ничего не отменил —
    // показываем сообщение об успехе.
        showMessage('Набор импортирован: ' + response.title); 
    } 
} 

