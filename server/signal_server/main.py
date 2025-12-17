from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import logging

from create_db import setup_database
from models.StateManager import state_manager
from models.UserStatus import UserStatus
from services import auth_service, friend_service, call_service
import schemas
from dependencies import get_current_user

# Configuração
logging.basicConfig(level=logging.INFO)
setup_database()

app = FastAPI(
    title="VoIP API - Servidor de Sinalização",
    description="API REST para gerenciamento de usuários, amizades e sinalização de chamadas VoIP via polling.",
    version="2.0",
    contact={
        "name": "Suporte VoIP",
        "email": "suporte@exemplo.com",
    },
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Autenticação ---
@app.post(
    "/auth/register", 
    response_model=schemas.GenericResponse, 
    tags=["Autenticação"],
    summary="Registrar novo usuário"
)
def register(user: schemas.UserRegister):
    """
    Cria uma nova conta de usuário no sistema.
    
    - **nickname**: Identificador único do usuário.
    - **name**: Nome de exibição.
    - **password**: Senha (será armazenada com hash).
    """
    success, msg = auth_service.register_user(user.nickname, user.name, user.password)
    if not success: raise HTTPException(400, detail=msg)
    return {"success": True, "message": msg}

@app.post(
    "/auth/login", 
    response_model=schemas.TokenResponse, 
    tags=["Autenticação"],
    summary="Realizar Login"
)
def login(creds: schemas.UserLogin):
    """
    Autentica o usuário e retorna um token de sessão.
    
    O token retornado deve ser enviado no header `Authorization` em todas as requisições subsequentes.
    Ao logar, o status do usuário é alterado para **Online**.
    """
    success, msg = auth_service.login_user(creds.nickname, creds.password)
    if not success: raise HTTPException(401, detail=msg)
    token = state_manager.add_user_token(creds.nickname)
    friend_service.broadcast_status_update(creds.nickname, UserStatus.ONLINE.value)
    return {"token": token, "message": msg}

@app.post(
    "/auth/logout", 
    tags=["Autenticação"],
    summary="Realizar Logout"
)
def logout(user: str = Depends(get_current_user)):
    """
    Encerra a sessão do usuário.
    
    - Remove o token de sessão.
    - Se houver uma chamada ativa, ela será encerrada.
    - Notifica amigos que o usuário está **Offline**.
    """
    user_obj = state_manager.get_user(user)
    if user_obj and user_obj.status == UserStatus.IN_CALL:
        call_service.end_call(user)
    state_manager.remove_user(user)
    friend_service.broadcast_status_update(user, "Offline")
    return {"success": True, "message": "Logout OK"}

# --- Dados do Usuário & Amigos ---
@app.get(
    "/user/initial-data", 
    response_model=schemas.InitialDataResponse, 
    tags=["Usuário"],
    summary="Obter dados iniciais"
)
def get_initial_data(user: str = Depends(get_current_user)):
    """
    Retorna a lista de amigos (com status atual) e pedidos de amizade pendentes.
    
    Ideal para ser chamado logo após o login para popular a interface principal.
    """
    return {
        'friends': friend_service.get_friends_with_status(user),
        'pending': friend_service.get_pending_requests(user)
    }

@app.get(
    "/friends/search", 
    response_model=List[schemas.UserProfileResponse], 
    tags=["Amigos"],
    summary="Buscar usuários"
)
def search(query: str, user: str = Depends(get_current_user)):
    """
    Busca usuários pelo nickname (busca parcial).
    
    Retorna uma lista de usuários que correspondem à busca, exceto o próprio solicitante.
    """
    return friend_service.search_users(query, user)

@app.post(
    "/friends/request/{target}", 
    tags=["Amigos"],
    summary="Enviar pedido de amizade"
)
def friend_request(target: str, user: str = Depends(get_current_user)):
    """
    Envia uma solicitação de amizade para o usuário alvo.
    
    O usuário alvo receberá um evento `INCOMING_FRIEND_REQUEST` na próxima atualização.
    """
    success, msg = friend_service.send_request(user, target)
    if not success: raise HTTPException(400, detail=msg)
    return {"success": True, "message": msg}

@app.post(
    "/friends/accept/{requester}", 
    tags=["Amigos"],
    summary="Aceitar amizade"
)
def accept_request(requester: str, user: str = Depends(get_current_user)):
    """
    Aceita um pedido de amizade pendente.
    
    Ambos os usuários são notificados e adicionados às listas de amigos um do outro.
    """
    success, _, _ = friend_service.accept_request(requester, user)
    if not success: raise HTTPException(400, detail="Erro ao aceitar")
    return {"success": True, "message": "Aceito"}

@app.post(
    "/friends/reject/{requester}", 
    tags=["Amigos"],
    summary="Rejeitar amizade"
)
def reject_request(requester: str, user: str = Depends(get_current_user)):
    """
    Rejeita um pedido de amizade pendente.
    """
    friend_service.reject_request(requester, user)
    return {"success": True, "message": "Rejeitado"}

# --- Chamadas ---
@app.post(
    "/call/invite", 
    tags=["Chamadas"],
    summary="Convidar para chamada"
)
def call_invite(data: schemas.CallInvite, user: str = Depends(get_current_user)):
    """
    Inicia o processo de chamada.
    
    Envia um evento `INCOMING_CALL` para o destinatário, se ele estiver online.
    """
    success, msg = call_service.invite(user, data.target_nickname)
    if not success: raise HTTPException(400, detail=msg)
    return {"success": True, "message": msg}

@app.post(
    "/call/accept", 
    response_model=schemas.CallAcceptResponse, 
    tags=["Chamadas"],
    summary="Aceitar chamada"
)
def call_accept(data: schemas.CallAccept, user: str = Depends(get_current_user)):
    """
    Aceita uma chamada recebida.
    
    - Cria uma sessão segura no servidor Relay.
    - Retorna o IP, Porta e Token do Relay para que o cliente inicie o áudio/vídeo.
    - Muda o status de ambos os usuários para **Em Chamada**.
    """
    success, msg, info = call_service.accept(data.caller_nickname, user)
    if not success: raise HTTPException(400, detail=msg)
    friend_service.broadcast_status_update(data.caller_nickname, UserStatus.IN_CALL.value)
    friend_service.broadcast_status_update(user, UserStatus.IN_CALL.value)
    info['callee_nickname'] = user
    return info

@app.post(
    "/call/reject", 
    tags=["Chamadas"],
    summary="Rejeitar chamada"
)
def call_reject(data: schemas.CallAccept, user: str = Depends(get_current_user)):
    """
    Rejeita uma chamada recebida.
    
    O chamador receberá um evento `CALL_REJECTED`.
    """
    call_service.reject(data.caller_nickname, user)
    return {"success": True, "message": "Chamada rejeitada"}

@app.post(
    "/call/end", 
    tags=["Chamadas"],
    summary="Encerrar chamada"
)
def call_end(user: str = Depends(get_current_user)):
    """
    Encerra a chamada atual.
    
    O outro participante receberá um evento `CALL_ENDED`.
    O status de ambos retorna para **Online**.
    """
    u_obj = state_manager.get_user(user)
    if u_obj:
        partner = u_obj.in_call_with
        call_service.end_call(user)
        friend_service.broadcast_status_update(user, UserStatus.ONLINE.value)
        if partner: friend_service.broadcast_status_update(partner, UserStatus.ONLINE.value)
    return {"success": True, "message": "Encerrada"}

# --- Eventos (Polling) ---
@app.get(
    "/events/updates", 
    tags=["Eventos"],
    summary="Buscar atualizações (Polling)"
)
def get_updates(user: str = Depends(get_current_user)):
    """
    **Rota de Polling (Long Polling ou Short Polling)**.
    
    O cliente deve chamar esta rota periodicamente (ex: a cada 1 ou 2 segundos) para receber eventos assíncronos, como:
    - `INCOMING_CALL`: Alguém está ligando.
    - `STATUS_UPDATE`: Um amigo ficou online/offline.
    - `INCOMING_FRIEND_REQUEST`: Novo pedido de amizade.
    - `CALL_ACCEPTED`: A chamada foi atendida (contém dados do Relay).
    """
    return state_manager.get_and_clear_events(user)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8888)