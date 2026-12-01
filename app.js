// STUDYCARDS — ЛОГИКА ИНТЕРФЕЙСА (app.js)
// Этот файл создаёт экраны, реагирует на нажатия кнопок и вызывает Python.
// HTML-шаблоны в обратных кавычках (`...`) формируются динамически.
// ${...} вставляет значение переменной внутрь шаблона.
// await ждёт завершения вызова Python; async разрешает использовать await.
// document.getElementById ищет элемент по его id.
// onclick и oninput назначают действия на нажатие и ввод.
// innerHTML вставляет готовую разметку; пользовательский текст пропускаем через esc().
// Данные приложения сохраняет backend.py, а не этот файл.
//
// ЧТО ПОКАЗАТЬ ПРЕПОДАВАТЕЛЮ:
// shell() — боковая панель и профиль; library() — список наборов;
// editor() — создание карточек; io() — импорт/экспорт;
// startStudy() и studying() — обучение; startQuiz() и testing() — тест;
// results() — итог; api() — связь JavaScript с Python.
'use strict'; // Выполняем указанный шаг текущей операции: 'use strict';.
// Короткая функция для поиска элемента страницы по его id.
const $ = (elementId) => document.getElementById(elementId); // Задаём или обновляем значение $.
// Экранируем пользовательский текст перед вставкой в HTML: защита от разметки и скриптов.
const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (character) => ({ // Задаём или обновляем значение esc.
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' // Выполняем указанный шаг текущей операции: '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'.
} // Завершаем текущий блок, список или вызов.
[character])); // Выполняем указанный шаг текущей операции: [character]));.
// Состояние текущего сеанса и выбранного учебного раздела.
// user хранит логин вошедшего пользователя, а не фиксированное имя.
let user = null; // Задаём или обновляем значение user.
// page — текущий раздел; setId — редактируемый набор.
let page = 'library'; // Задаём или обновляем значение page.
let setId = null; // Задаём или обновляем значение setId.
// study, quiz и result — временное состояние изучения, теста и итогов.
let study = null; // Задаём или обновляем значение study.
let quiz = null; // Задаём или обновляем значение quiz.
let result = null; // Задаём или обновляем значение result.
let authMode = 'login'; // Задаём или обновляем значение authMode.
let message = ''; // Задаём или обновляем значение message.
// Все обращения к Python выполняются через единый обработчик ошибок.

// ────────────────────────────────────────────────────────────
// Единая точка вызова Python-методов из JavaScript; перехватывает ошибки.
// ────────────────────────────────────────────────────────────
async function api(name,...args){ // Объявляем функцию api; её тело выполняется при вызове.
    try{ // Выполняем операцию с обработкой возможных ошибок.
        const r=await window.pywebview.api[name](...args); // Задаём или обновляем значение r.
        if(!r.ok)throw Error(r.error||'Ошибка'); // Проверяем условие: if(!r.ok)throw Error(r.error||'Ошибка');.
        return r // Возвращаем результат вызывающему коду.
    } // Завершаем текущий блок, список или вызов.
    catch(e){ // Перехватываем ошибку вызова.
        alert(e.message); // Показываем пользователю сообщение.
        return null // Возвращаем результат вызывающему коду.
    } // Завершаем текущий блок, список или вызов.
} // Завершаем текущий блок, список или вызов.

// ────────────────────────────────────────────────────────────
// Переключает раздел бокового меню и сбрасывает данные предыдущего экрана.
// ────────────────────────────────────────────────────────────
function nav(p){ // Объявляем функцию nav; её тело выполняется при вызове.
    page=p; // Задаём или обновляем значение page.
    setId=null; // Задаём или обновляем значение setId.
    study=null; // Задаём или обновляем значение study.
    render() // Обновляем отображаемый экран.
} // Завершаем текущий блок, список или вызов.

// ────────────────────────────────────────────────────────────
// Показывает сообщение об успешном действии при следующей перерисовке.
// ────────────────────────────────────────────────────────────
function showMessage(m){ // Объявляем функцию showMessage; её тело выполняется при вызове.
    message=m; // Задаём или обновляем значение message.
    render() // Обновляем отображаемый экран.
} // Завершаем текущий блок, список или вызов.

// ────────────────────────────────────────────────────────────
// Строит общую оболочку приложения: боковое меню, профиль и основную область.
// ────────────────────────────────────────────────────────────
function shell(content){ // Объявляем функцию shell; её тело выполняется при вызове.
    if(!user){ // Проверяем условие: if(!user).
        $('root').innerHTML=content; // Формируем HTML-разметку соответствующего экрана или элемента.
        return // Возвращаем результат вызывающему коду.
    } // Завершаем текущий блок, список или вызов.
    // Названия и порядок разделов бокового меню.
    // Массив tabs содержит для каждого раздела код, значок и подпись.
    // map() превращает элементы массива в HTML кнопок; join('') соединяет их.
    const tabs=[['library','⌂','Моя библиотека'],['create','⊕','Создать набор'],['io','⇅','Импорт / Экспорт'],['study','▣','Изучение'],['test','♧','Тестирование']]; // Задаём или обновляем значение tabs.
    // Заменяем содержимое главного контейнера новой разметкой экрана.
    // esc(user) защищает от вставки HTML вместо имени пользователя.
    $('root').innerHTML=`<div class="app"><aside class="side"><div class="logo"><span class="brand-icon">▣</span><span>StudyCards</span></div><div class="nav-list">${tabs.map(([p,icon,t])=>`<button class="nav ${page===p?'active':''}" data-nav="${p}"><span class="nav-icon">${icon}</span>${t}</button>`).join('')}</div><div class="user"><button id="profile" class="user-profile"><span class="avatar">${esc(user[0].toUpperCase())}</span><span class="user-label">${esc(user)}<small>Мой профиль</small></span><span class="profile-chevron">›</span></button><button id="logout" class="logout-btn" title="Выйти">⇥ <span>Выход</span></button></div></aside><main class="main">${message?`<div class="notice success">${esc(message)}</div>`:''}${content}</main></div><div id="profile-layer"></div>`; // Формируем HTML-разметку соответствующего экрана или элемента.
    message=''; // Задаём или обновляем значение message.
    // После создания HTML назначаем обработчики на кнопки навигации.
    // data-nav — собственный HTML-атрибут с названием раздела.
    // querySelectorAll находит все кнопки меню, forEach перебирает их.
    document.querySelectorAll('[data-nav]').forEach(b=>b.onclick=()=>nav(b.dataset.nav)); // Назначаем обработчик действия пользователя для указанного элемента.
    $('logout').onclick=async()=>{ // Назначаем обработчик действия пользователя для указанного элемента.
        await api('logout'); // Вызываем метод Python через pywebview и ожидаем его результат.
        user=null; // Задаём или обновляем значение user.
        quiz=null; // Задаём или обновляем значение quiz.
        render() // Обновляем отображаемый экран.
    }; // Завершаем текущий блок, список или вызов.
    $('profile').onclick=showProfile; // Назначаем обработчик действия пользователя для указанного элемента.
} // Завершаем текущий блок, список или вызов.

// ────────────────────────────────────────────────────────────
// Запрашивает профиль из Python и показывает модальное окно с логином.
// ────────────────────────────────────────────────────────────
async function showProfile(){ // Объявляем функцию showProfile; её тело выполняется при вызове.
    const p=await api('profile'); // Вызываем метод Python через pywebview и ожидаем его результат.
    if(!p)return; // Проверяем условие: if(!p)return;.
    // Имя всегда берём из профиля, возвращённого базой данных.
    user=p.username; // Задаём или обновляем значение user.
    const layer=$('profile-layer'); // Задаём или обновляем значение layer.
    if(!layer)return; // Проверяем условие: if(!layer)return;.
    // Модальное окно — поверх основной страницы; закрывается по кнопке или фону.
    layer.innerHTML=`<div class="modalbg" id="profile-backdrop"><div class="modal profile-modal" role="dialog" aria-modal="true" aria-label="Мой профиль"><div class="profile-banner"><button class="profile-close" id="profile-close" aria-label="Закрыть">×</button><div class="profile-big-avatar">${esc(user[0].toUpperCase())}</div><h2>${esc(p.username)}</h2><p>Личный аккаунт StudyCards</p></div><div class="profile-body"><div class="profile-info"><span>Имя пользователя</span><strong>${esc(p.username)}</strong></div><div class="profile-info"><span>Пароль</span><strong>••••••••</strong></div><div class="profile-info"><span>Учебных наборов</span><strong>${Number(p.sets)||0}</strong></div><div class="profile-actions"><button class="btn secondary" id="profile-done">Закрыть</button><button class="btn danger" id="profile-exit">Выйти из аккаунта</button></div></div></div></div>`; // Формируем HTML-разметку соответствующего экрана или элемента.
    const close=()=>layer.innerHTML=''; // Формируем HTML-разметку соответствующего экрана или элемента.
    $('profile-close').onclick=close; // Назначаем обработчик действия пользователя для указанного элемента.
    $('profile-done').onclick=close; // Назначаем обработчик действия пользователя для указанного элемента.
    $('profile-backdrop').onclick=e=>{ // Назначаем обработчик действия пользователя для указанного элемента.
        if(e.target.id==='profile-backdrop')close() // Проверяем условие: if(e.target.id==='profile-backdrop')close().
    }; // Завершаем текущий блок, список или вызов.
    $('profile-exit').onclick=async()=>{ // Назначаем обработчик действия пользователя для указанного элемента.
        await api('logout'); // Вызываем метод Python через pywebview и ожидаем его результат.
        user=null; // Задаём или обновляем значение user.
        quiz=null; // Задаём или обновляем значение quiz.
        render() // Обновляем отображаемый экран.
    }; // Завершаем текущий блок, список или вызов.
} // Завершаем текущий блок, список или вызов.

// ────────────────────────────────────────────────────────────
// Выбирает, какой экран нужно показать, и синхронизирует имя с аккаунтом.
// ────────────────────────────────────────────────────────────
async function render(){ // Объявляем функцию render; её тело выполняется при вызове.
    if(!user)return auth(); // Проверяем условие: if(!user)return auth();.
    const account=await api('profile'); // Вызываем метод Python через pywebview и ожидаем его результат.
    if(!account)return; // Проверяем условие: if(!account)return;.
    // При каждом обновлении экрана используем реальный логин из базы.
    user=account.username; // Задаём или обновляем значение user.
    if(page==='library')return library(); // Проверяем условие: if(page==='library')return library();.
    if(page==='create')return editor(); // Проверяем условие: if(page==='create')return editor();.
    if(page==='io')return io(); // Проверяем условие: if(page==='io')return io();.
    if(page==='study')return studying(); // Проверяем условие: if(page==='study')return studying();.
    if(page==='test')return testing(); // Проверяем условие: if(page==='test')return testing();.
    if(page==='results')return results() // Проверяем условие: if(page==='results')return results().
} // Завершаем текущий блок, список или вызов.

// ────────────────────────────────────────────────────────────
// Показывает формы входа и регистрации и отправляет данные в Python.
// ────────────────────────────────────────────────────────────
function auth(){ // Объявляем функцию auth; её тело выполняется при вызове.
    shell(`<div class="authwrap"><div class="logo" style="color:#302048;text-align:center;font-size:32px">▣ Study<b>Cards</b></div><div class="panel"><h1>${authMode==='login'?'Вход в StudyCards':'Регистрация'}</h1><p class="lead">${authMode==='login'?'Войдите в локальный аккаунт':'Создайте локальный аккаунт'}</p><form id="auth"><div class="form-group"><label>Логин</label><input class="field" id="username" required minlength="3" maxlength="40"></div><div class="form-group"><label>Пароль</label><input class="field" id="password" type="password" required minlength="6"></div>${authMode==='register'?'<div class="form-group"><label>Подтверждение пароля</label><input class="field" id="confirm" type="password" required minlength="6"></div>':''}<button class="btn" style="width:100%">${authMode==='login'?'Войти':'Создать аккаунт'}</button></form><p style="text-align:center"><button class="link" id="toggle">${authMode==='login'?'Зарегистрироваться':'Уже есть аккаунт? Войти'}</button></p></div></div>`); // Формируем HTML-разметку соответствующего экрана или элемента.
    $('toggle').onclick=()=>{ // Назначаем обработчик действия пользователя для указанного элемента.
        authMode=authMode==='login'?'register':'login'; // Задаём или обновляем значение authMode.
        auth() // Выполняем указанный шаг текущей операции: auth().
    }; // Завершаем текущий блок, список или вызов.
    $('auth').onsubmit=async e=>{ // Назначаем обработчик действия пользователя для указанного элемента.
        e.preventDefault(); // Выполняем указанный шаг текущей операции: e.preventDefault();.
        let u=$('username').value,p=$('password').value; // Задаём или обновляем значение u.
        if(authMode==='register'&&p!==$('confirm').value){ // Проверяем условие: if(authMode==='register'&&p!==$('confirm').value).
            alert('Пароли не совпадают.'); // Показываем пользователю сообщение.
            return // Возвращаем результат вызывающему коду.
        } // Завершаем текущий блок, список или вызов.
        let r=await api(authMode==='login'?'login':'register',u,p); // Вызываем метод Python через pywebview и ожидаем его результат.
        if(r){ // Проверяем условие: if(r).
            user=r.username; // Задаём или обновляем значение user.
            nav('library') // Переходим в указанный раздел приложения.
        } // Завершаем текущий блок, список или вызов.
    } // Завершаем текущий блок, список или вызов.
} // Завершаем текущий блок, список или вызов.
// Главный экран: библиотека наборов, поиск и фильтрация.

// ────────────────────────────────────────────────────────────
// Загружает наборы текущего пользователя, показывает поиск и карточки наборов.
// ────────────────────────────────────────────────────────────

// После готовности моста Python открываем форму входа.
window.addEventListener('pywebviewready',()=>render()); // Обновляем отображаемый экран.
