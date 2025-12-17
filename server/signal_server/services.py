import logging
import secrets 
import db_manager as db
from models.StateManager import state_manager
from models.UserProfile import UserProfile
from models.UserStatus import UserStatus
import config 

class AuthenticationService:
    def register_user(self, nickname, name, password):
        return db.register_user(nickname, name, password)

    def login_user(self, nickname, password):
        if not db.check_login(nickname, password):
            return False, "Credenciais inválidas."
        state_manager.add_user(nickname)
        return True, "Login sucesso."

class FriendshipService:
    def search_users(self, query, current_user):
        results = db.search_users_db(query, current_user)
        return [UserProfile(nickname=r['nickname'], name=r['name']) for r in results]

    def get_friends_with_status(self, nickname):
        friends = db.get_friends_list_db(nickname)
        return [{'nickname': f, 'status': state_manager.get_user_status_str(f)} for f in friends]

    def get_pending_requests(self, nickname):
        return db.get_pending_friend_requests_db(nickname)

    def send_request(self, requester, target):
        if requester == target: return False, "Não pode adicionar a si mesmo."
        success, msg = db.add_friend_request_db(requester, target)
        if success:
            state_manager.add_event(target, {'command': 'INCOMING_FRIEND_REQUEST', 'from_nickname': requester})
        return success, msg

    def accept_request(self, requester, acceptor):
        if db.update_friend_request_db(requester, acceptor, 'accepted'):
            # Notifica ambos
            state_manager.add_event(requester, {'command': 'FRIEND_REQUEST_ACCEPTED', 'by_nickname': acceptor, 'status': state_manager.get_user_status_str(acceptor)})
            state_manager.add_event(acceptor, {'command': 'FRIEND_REQUEST_ACCEPTED', 'by_nickname': requester, 'status': state_manager.get_user_status_str(requester)})
            return True, state_manager.get_user_status_str(requester), state_manager.get_user_status_str(acceptor)
        return False, None, None

    def reject_request(self, requester, rejector):
        db.update_friend_request_db(requester, rejector, 'rejected')

    def broadcast_status_update(self, nickname, status_str):
        friends = db.get_friends_list_db(nickname)
        for f in friends:
            state_manager.add_event(f, {'command': 'STATUS_UPDATE', 'nickname': nickname, 'status': status_str})

class CallService:
    def invite(self, caller, callee):
        user = state_manager.get_user(callee)
        if user and user.status == UserStatus.ONLINE:
            state_manager.add_event(callee, {'command': 'INCOMING_CALL', 'from_nickname': caller})
            return True, "Chamando..."
        return False, "Usuário offline ou ocupado."

    def accept(self, caller_nick, callee_nick):
        caller = state_manager.get_user(caller_nick)
        callee = state_manager.get_user(callee_nick)
        
        if not (caller and callee): return False, "Usuário desconectou.", None
        
        token = secrets.token_hex(16)
        relay_info = {'relay_ip': config.RELAY_SERVER_IP, 'relay_port': config.RELAY_SERVER_PORT, 'token': token}
        
        caller.start_call(callee_nick)
        callee.start_call(caller_nick)
        
        payload = {'command': 'CALL_ACCEPTED', 'callee_nickname': callee_nick, **relay_info}
        state_manager.add_event(caller_nick, payload)
        state_manager.add_event(callee_nick, payload)
        
        return True, "Aceito", relay_info

    def reject(self, caller, callee):
        state_manager.add_event(caller, {'command': 'CALL_REJECTED', 'callee_nickname': callee})

    def end_call(self, user_ending):
        user = state_manager.get_user(user_ending)
        if not user or user.status != UserStatus.IN_CALL: return
        partner_nick = user.in_call_with
        user.end_call()
        partner = state_manager.get_user(partner_nick)
        if partner:
            partner.end_call()
            state_manager.add_event(partner_nick, {'command': 'CALL_ENDED', 'from_nickname': user_ending})

auth_service = AuthenticationService()
friend_service = FriendshipService()
call_service = CallService()