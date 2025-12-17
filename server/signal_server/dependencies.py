from fastapi import Header, HTTPException
from models.StateManager import state_manager

async def get_current_user(token: str = Header(...)):
    """
    Valida o token de sessão.
    O cliente deve enviar o header: 'token: <seu_codigo>'
    """
    nickname = state_manager.validate_token(token)
    
    if not nickname:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado.")
    
    return nickname