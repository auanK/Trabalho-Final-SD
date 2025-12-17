const loginBtn = document.getElementById('login-btn');
const loginErrorMsg = document.getElementById('login-error-msg');
const registerBtn = document.getElementById('register-btn');
const registerMsg = document.getElementById('register-msg');

// Alternar Telas
document.getElementById('show-register-link').addEventListener('click', (e) => {
    e.preventDefault();
    document.getElementById('login-form').style.display = 'none';
    document.getElementById('register-form').style.display = 'block';
});
document.getElementById('show-login-link').addEventListener('click', (e) => {
    e.preventDefault();
    document.getElementById('register-form').style.display = 'none';
    document.getElementById('login-form').style.display = 'block';
});

// LOGIN
loginBtn.addEventListener('click', async () => { 
    const nickname = document.getElementById('login-nickname').value;
    const password = document.getElementById('login-password').value;
    loginErrorMsg.innerText = "";

    if (!nickname || !password) {
        loginErrorMsg.innerText = "Preencha todos os campos.";
        return;
    }

    try {
        const data = await window.api.httpRequest('/auth/login', 'POST', {
            nickname: nickname, 
            password: password
        });

        localStorage.setItem('currentUserNickname', nickname);
        localStorage.setItem('sessionToken', data.token); 
        window.api.send('login-success'); 

    } catch (error) {
        loginErrorMsg.innerText = error.message;
    }
});

// REGISTRO
registerBtn.addEventListener('click', async () => { 
    const name = document.getElementById('register-name').value;
    const nickname = document.getElementById('register-nickname').value;
    const password = document.getElementById('register-password').value;
    const confirm = document.getElementById('register-confirm-password').value;

    registerMsg.innerText = "";
    registerMsg.style.color = '#d93025';

    if (password !== confirm) {
        registerMsg.innerText = "Senhas não conferem.";
        return;
    }

    try {
        const data = await window.api.httpRequest('/auth/register', 'POST', {
            nickname: nickname,
            name: name,
            password: password
        });

        registerMsg.style.color = '#28a745';
        registerMsg.innerText = data.message || "Conta criada! Faça login.";

    } catch (error) {
        registerMsg.innerText = error.message;
    }
});