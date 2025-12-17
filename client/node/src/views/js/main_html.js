const contactList = document.getElementById('contact-list');
const loggedInUserNickname = document.getElementById('user-nickname');
const addContactBtn = document.getElementById('add-contact-btn');
const logoutBtn = document.getElementById('logout-btn');
const addContactDialog = document.getElementById('add-contact-dialog');
const searchNicknameInput = document.getElementById('search-nickname-input');
const searchContactBtn = document.getElementById('search-contact-btn');
const searchResultArea = document.getElementById('search-result-area');
const foundContactNickname = document.getElementById('found-contact-nickname');
const sendRequestBtn = document.getElementById('send-request-btn');
const searchErrorMsg = document.getElementById('search-error-msg');
const incomingCallDialog = document.getElementById('incoming-call-dialog');
const callerIdLabel = document.getElementById('caller-id-label');
const acceptCallBtn = document.getElementById('accept-call-btn');
const refuseCallBtn = document.getElementById('refuse-call-btn');
const callWindowDialog = document.getElementById('call-window-dialog');
const outgoingCallState = document.getElementById('outgoing-call-state');
const outgoingCallLabel = document.getElementById('outgoing-call-label');
const activeCallState = document.getElementById('active-call-state');
const activeCallLabel = document.getElementById('active-call-label');
const cancelCallBtn = document.getElementById('cancel-call-btn');
const endCallBtn = document.getElementById('end-call-btn');
const ringtoneSound = document.getElementById('ringtone-sound');
const dialingSound = document.getElementById('dialing-sound');
const hangupSound = document.getElementById('hangup-sound');

const state = {
    currentUser: localStorage.getItem('currentUserNickname'),
    sessionToken: localStorage.getItem('sessionToken'),
    contacts: new Map(),
    currentCall: {
        nickname: null,
        status: 'idle' // idle, outgoing, incoming, active
    }
};

if(loggedInUserNickname) loggedInUserNickname.innerText = state.currentUser;

function showDialog(el) { el.style.display = 'flex'; }
function hideDialog(el) { el.style.display = 'none'; }

function stopAllCallSounds() {
    if(ringtoneSound) { ringtoneSound.pause(); ringtoneSound.currentTime = 0; }
    if(dialingSound) { dialingSound.pause(); dialingSound.currentTime = 0; }
}

function renderContacts() {
    contactList.innerHTML = '';
    state.contacts.forEach(contact => {
        let statusText = contact.status || 'Offline';
        let cssClass = 'offline';

        if (statusText === 'Online') cssClass = 'online';
        else if (statusText === 'Em Chamada') cssClass = 'em-chamada'; 
        
        const isOnline = (statusText === 'Online');

        const li = document.createElement('li');
        li.innerHTML = `
            <div class="contact-info">
                <span class="status-indicator ${cssClass}"></span>
                <span>${contact.nickname}</span>
                <small style="color:#888; margin-left:8px; font-size:0.8em">(${statusText})</small>
            </div>
            <button class="call-btn" data-nickname="${contact.nickname}" ${!isOnline ? 'disabled' : ''}>Ligar</button>
        `;
        contactList.appendChild(li);
    });

    document.querySelectorAll('.call-btn').forEach(btn => {
        if(!btn.disabled) {
            btn.addEventListener('click', () => initiateCall(btn.dataset.nickname));
        }
    });
}



async function loadInitialData() {
    if (!state.sessionToken) return;
    try {
        const data = await window.api.httpRequest('/user/initial-data', 'GET', null, state.sessionToken);
        state.contacts.clear();
        data.friends.forEach(f => state.contacts.set(f.nickname, f));
        renderContacts();
        
        if (data.pending && data.pending.length > 0) {
            data.pending.forEach(nick => {
                processEvent({ command: 'INCOMING_FRIEND_REQUEST', from_nickname: nick });
            });
        }
    } catch (e) {
        console.error("Erro loadInitialData:", e.message);
    }
}

async function searchContact() {
    const query = searchNicknameInput.value;
    if (!query) return;
    searchErrorMsg.innerText = "Buscando...";
    searchResultArea.style.display = 'none';

    try {
        const results = await window.api.httpRequest(`/friends/search?query=${query}`, 'GET', null, state.sessionToken);
        if (results.length > 0) {
            foundContactNickname.innerText = results[0].nickname;
            searchResultArea.style.display = 'block';
            searchErrorMsg.innerText = '';
        } else {
            searchErrorMsg.innerText = "Usuário não encontrado.";
        }
    } catch (e) { searchErrorMsg.innerText = e.message; }
}

async function sendFriendRequest() {
    const target = foundContactNickname.innerText;
    try {
        const res = await window.api.httpRequest(`/friends/request/${target}`, 'POST', null, state.sessionToken);
        alert(res.message);
        hideDialog(addContactDialog);
        searchNicknameInput.value = '';
    } catch (e) { alert(e.message); }
}


async function initiateCall(targetNickname) {
    if (state.currentCall.status !== 'idle') return;

    state.currentCall.nickname = targetNickname;
    state.currentCall.status = 'outgoing';

    outgoingCallLabel.innerText = `Ligando para ${targetNickname}...`;
    outgoingCallState.style.display = 'block';
    activeCallState.style.display = 'none';
    showDialog(callWindowDialog);
    dialingSound.play();

    try {
        await window.api.httpRequest('/call/invite', 'POST', { target_nickname: targetNickname }, state.sessionToken);
    } catch (e) {
        alert(e.message);
        endCallLocal();
    }
}

async function acceptIncomingCall() {
    stopAllCallSounds();
    hideDialog(incomingCallDialog);

    try {
        const relayInfo = await window.api.httpRequest('/call/accept', 'POST', { 
            caller_nickname: state.currentCall.nickname 
        }, state.sessionToken);

        startVoipSession(relayInfo);

    } catch (e) {
        alert("Erro ao aceitar: " + e.message);
        endCallLocal();
    }
}

async function rejectIncomingCall() {
    stopAllCallSounds();
    hideDialog(incomingCallDialog);
    try {
        await window.api.httpRequest('/call/reject', 'POST', { 
            caller_nickname: state.currentCall.nickname 
        }, state.sessionToken);
    } catch (e) {}
    state.currentCall.status = 'idle';
    state.currentCall.nickname = null;
}

async function requestEndCall() {
    try {
        await window.api.httpRequest('/call/end', 'POST', null, state.sessionToken);
    } catch (e) {}
    endCallLocal();
}

function endCallLocal() {
    console.log("Encerrando chamada localmente.");
    stopAllCallSounds();
    hangupSound.play();
    
    hideDialog(callWindowDialog);
    hideDialog(incomingCallDialog);

    if (window.voip && window.voip.stopCall) {
        window.voip.stopCall();
    }

    state.currentCall.status = 'idle';
    state.currentCall.nickname = null;
}


function startVoipSession(info) {
    console.log("Iniciando motor VoIP C++ com:", info);
    
    const options = {
        relay_server: { ip: info.relay_ip, port: info.relay_port },
        session_id: info.token,
        my_user_info_json: JSON.stringify({ userId: state.currentUser })
    };

    const onVoipEvent = (event) => {
        if (event.type === 'error') {
            console.error("Erro crítico no VoIP:", event.data);
            alert("Erro de áudio: " + event.data);
            endCallLocal();
        }
    };

    const result = window.voip.startCall(options, onVoipEvent);

    if (result.success) {
        state.currentCall.status = 'active';
        outgoingCallState.style.display = 'none';
        activeCallState.style.display = 'block';
        activeCallLabel.innerText = `Em chamada com ${state.currentCall.nickname}`;
        showDialog(callWindowDialog);
    } else {
        alert("Falha ao iniciar áudio: " + result.error);
        endCallLocal();
    }
}



async function processEvent(ev) {
    console.log("[EVENTO]", ev);
    const command = ev.command; 
    const payload = ev.payload || ev; 

    switch (command) {
        case 'STATUS_UPDATE':
            if (state.contacts.has(payload.nickname)) {
                const contact = state.contacts.get(payload.nickname);
                contact.status = payload.status;
                state.contacts.set(payload.nickname, contact);
                renderContacts();
            }
            break;

        case 'INCOMING_FRIEND_REQUEST':
            const from = payload.from_nickname;
            setTimeout(async () => {
                if(confirm(`${from} quer ser seu amigo. Aceitar?`)) {
                    try {
                        await window.api.httpRequest(`/friends/accept/${from}`, 'POST', null, state.sessionToken);
                        loadInitialData();
                    } catch(e) { alert(e.message); }
                } else {
                    try {
                        await window.api.httpRequest(`/friends/reject/${from}`, 'POST', null, state.sessionToken);
                    } catch(e) {}
                }
            }, 500);
            break;

        case 'FRIEND_REQUEST_ACCEPTED':
            loadInitialData();
            break;
            
        case 'INCOMING_CALL':
            if (state.currentCall.status === 'idle') {
                state.currentCall.nickname = payload.from_nickname;
                state.currentCall.status = 'incoming';
                callerIdLabel.innerText = `${payload.from_nickname} está ligando...`;
                showDialog(incomingCallDialog);
                ringtoneSound.play();
            }
            break;

        case 'CALL_ACCEPTED':
            // O outro lado atendeu. O payload tem os dados do Relay.
            if (state.currentCall.status === 'outgoing' && state.currentCall.nickname === payload.callee_nickname) {
                console.log("Chamada atendida! Iniciando áudio...");
                stopAllCallSounds(); 
                startVoipSession(payload); 
            }
            break;

        case 'CALL_REJECTED':
            if (state.currentCall.nickname === payload.callee_nickname) {
                alert("Chamada rejeitada/ocupado.");
                endCallLocal();
            }
            break;

        case 'CALL_ENDED':
            if (state.currentCall.nickname === payload.from_nickname) {
                alert("Chamada encerrada pelo outro usuário.");
                endCallLocal();
            }
            break;
    }
}

async function pollForUpdates() {
    if (!state.sessionToken) return;
    try {
        const endpoint = `/events/updates?t=${Date.now()}`;
        const events = await window.api.httpRequest(endpoint, 'GET', null, state.sessionToken);
        if (events && events.length > 0) {
            for (const ev of events) await processEvent(ev);
        }
    } catch (e) {}
}

addContactBtn.addEventListener('click', () => showDialog(addContactDialog));
searchContactBtn.addEventListener('click', searchContact);
sendRequestBtn.addEventListener('click', sendFriendRequest);

logoutBtn.addEventListener('click', async () => {
    try { await window.api.httpRequest('/auth/logout', 'POST', null, state.sessionToken); } catch(e){}
    window.api.send('quit-app');
});

addContactDialog.addEventListener('click', (e) => {
    if (e.target === addContactDialog) hideDialog(addContactDialog);
});

acceptCallBtn.addEventListener('click', acceptIncomingCall);
refuseCallBtn.addEventListener('click', rejectIncomingCall);
cancelCallBtn.addEventListener('click', requestEndCall);
endCallBtn.addEventListener('click', requestEndCall);

// Inicialização
loadInitialData();
setInterval(pollForUpdates, 1000);