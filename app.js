'use strict';

// Защищаем пользовательский текст от вставки HTML-кода и скриптов
const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (character) => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
}[character]));

// Данные текущего сеанса приложения
let user = null; // Логин вошедшего пользователя
let page = 'library'; // Текущий раздел приложения
let setId = null; // ID редактируемого набора
let study = null; // Данные текущего изучения карточек
let quiz = null; // Данные текущего тестирования
let result = null; // Результат пройденного теста
let authMode = 'login'; // Режим входа или регистрации
let message = ''; // Сообщение для пользователя


// Связь JavaScript с Python через pywebview
async function api(name, ...args) {
    try {
        const r = await window.pywebview.api[name](...args); // Вызываем метод Python и получаем результат

        if (!r.ok) throw Error(r.error || 'Ошибка');

        return r;
    }
    catch (e) {
        alert(e.message); // Показываем сообщение об ошибке
        return null;
    }
}


// Переключение между разделами приложения
function nav(p) {
    page = p;
    setId = null; // Сбрасываем выбранный набор
    study = null; // Сбрасываем текущее изучение
    render();
}


// Отображение сообщения после выполнения операции
function showMessage(m) {
    message = m;
    render();
}


// Создание основной структуры интерфейса
function shell(content) {
    // Если пользователь не вошёл в аккаунт, показываем форму авторизации
    if (!user) {
        document.getElementById('root').innerHTML = content;
        return;
    }

    // Разделы бокового меню: название раздела, значок и подпись
    const tabs = [
        ['library', '⌂', 'Моя библиотека'],
        ['create', '⊕', 'Создать набор'],
        ['io', '⇅', 'Импорт / Экспорт'],
        ['study', '▣', 'Изучение'],
        ['test', '♧', 'Тестирование']
    ];

    // Формируем боковое меню, профиль и содержимое выбранного раздела
    document.getElementById('root').innerHTML = `<div class="app"><aside class="side"><div class="logo"><span class="brand-icon">▣</span><span>StudyCards</span></div><div class="nav-list">${tabs.map(([p, icon, t]) => `<button class="nav ${page === p ? 'active' : ''}" data-nav="${p}"><span class="nav-icon">${icon}</span>${t}</button>`).join('')}</div><div class="user"><button id="profile" class="user-profile"><span class="avatar">${esc(user[0].toUpperCase())}</span><span class="user-label">${esc(user)}<small>Мой профиль</small></span><span class="profile-chevron">›</span></button><button id="logout" class="logout-btn" title="Выйти">⇥ <span>Выход</span></button></div></aside><main class="main">${message ? `<div class="notice success">${esc(message)}</div>` : ''}${content}</main></div><div id="profile-layer"></div>`;

    message = ''; // Очищаем сообщение после отображения

    // Назначаем переход в нужный раздел при нажатии на кнопку меню
    document.querySelectorAll('[data-nav]').forEach(b => b.onclick = () => nav(b.dataset.nav));

    // Выход из аккаунта через боковое меню
    document.getElementById('logout').onclick = async () => {
        await api('logout');
        user = null;
        quiz = null;
        render();
    };

    // Открываем окно профиля при нажатии на имя пользователя
    document.getElementById('profile').onclick = showProfile;
}


// Отображение профиля пользователя
async function showProfile() {
    const p = await api('profile'); // Получаем данные профиля из Python

    if (!p) return;

    user = p.username; // Получаем логин пользователя из базы данных

    const layer = document.getElementById('profile-layer');

    if (!layer) return;

    // Создаём окно профиля с логином и количеством учебных наборов
    layer.innerHTML = `<div class="modalbg" id="profile-backdrop"><div class="modal profile-modal" role="dialog" aria-modal="true" aria-label="Мой профиль"><div class="profile-banner"><button class="profile-close" id="profile-close" aria-label="Закрыть">×</button><div class="profile-big-avatar">${esc(user[0].toUpperCase())}</div><h2>${esc(p.username)}</h2><p>Личный аккаунт StudyCards</p></div><div class="profile-body"><div class="profile-info"><span>Имя пользователя</span><strong>${esc(p.username)}</strong></div><div class="profile-info"><span>Пароль</span><strong>••••••••</strong></div><div class="profile-info"><span>Учебных наборов</span><strong>${Number(p.sets) || 0}</strong></div><div class="profile-actions"><button class="btn secondary" id="profile-done">Закрыть</button><button class="btn danger" id="profile-exit">Выйти из аккаунта</button></div></div></div></div>`;

    // Закрытие окна профиля
    const close = () => layer.innerHTML = '';

    document.getElementById('profile-close').onclick = close;
    document.getElementById('profile-done').onclick = close;

    // Закрываем профиль при нажатии за пределами окна
    document.getElementById('profile-backdrop').onclick = e => {
        if (e.target.id === 'profile-backdrop') close();
    };

    // Выход из аккаунта через окно профиля
    document.getElementById('profile-exit').onclick = async () => {
        await api('logout');
        user = null;
        quiz = null;
        render();
    };
}


// Отображение текущего раздела приложения
async function render() {
    if (!user) return auth(); // Если пользователь не вошёл, показываем форму входа

    const account = await api('profile');

    if (!account) return;

    user = account.username; // Обновляем логин пользователя

    // Вызываем функцию соответствующего раздела
    if (page === 'library') return library();
    if (page === 'create') return editor();
    if (page === 'io') return io();
    if (page === 'study') return studying();
    if (page === 'test') return testing();
    if (page === 'results') return results();
}


// Отображение формы входа или регистрации
function auth() {
    shell(`<div class="authwrap"><div class="logo" style="color:#302048;text-align:center;font-size:32px">▣ Study<b>Cards</b></div><div class="panel"><h1>${authMode === 'login' ? 'Вход в StudyCards' : 'Регистрация'}</h1><p class="lead">${authMode === 'login' ? 'Войдите в локальный аккаунт' : 'Создайте локальный аккаунт'}</p><form id="auth"><div class="form-group"><label>Логин</label><input class="field" id="username" required minlength="3" maxlength="40"></div><div class="form-group"><label>Пароль</label><input class="field" id="password" type="password" required minlength="6"></div>${authMode === 'register' ? '<div class="form-group"><label>Подтверждение пароля</label><input class="field" id="confirm" type="password" required minlength="6"></div>' : ''}<button class="btn" style="width:100%">${authMode === 'login' ? 'Войти' : 'Создать аккаунт'}</button></form><p style="text-align:center"><button class="link" id="toggle">${authMode === 'login' ? 'Зарегистрироваться' : 'Уже есть аккаунт? Войти'}</button></p></div></div>`);

    // Переключение между формами входа и регистрации
    document.getElementById('toggle').onclick = () => {
        authMode = authMode === 'login' ? 'register' : 'login';
        auth();
    };

    // Обработка отправки формы
    document.getElementById('auth').onsubmit = async e => {
        e.preventDefault(); // Запрещаем стандартную перезагрузку страницы

        // Получаем введённые логин и пароль
        let u = document.getElementById('username').value;
        let p = document.getElementById('password').value;

        // При регистрации проверяем совпадение паролей
        if (authMode === 'register' && p !== document.getElementById('confirm').value) {
            alert('Пароли не совпадают.');
            return;
        }

        // Передаём логин и пароль в Python для входа или регистрации
        let r = await api(authMode === 'login' ? 'login' : 'register', u, p);

        // После успешного входа открываем библиотеку пользователя
        if (r) {
            user = r.username;
            nav('library');
        }
    };
}


// После подключения JavaScript к Python открываем приложение
window.addEventListener('pywebviewready', () => render());