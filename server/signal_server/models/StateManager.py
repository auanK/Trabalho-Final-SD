import logging
import secrets
from typing import List, Optional, Tuple, Dict
from collections import defaultdict
from .ConnectedUser import ConnectedUser
from .UserStatus import UserStatus

class StateManager:
    def __init__(self):
        self.users: Dict[str, ConnectedUser] = {}
        self.tokens: Dict[str, str] = {}  # token -> nickname
        self.nick_to_token: Dict[str, str] = {}  # nickname -> token
        self.event_queues: Dict[str, List[Dict]] = defaultdict(list)

    def add_user(self, nickname: str) -> bool:
        if nickname in self.users:
            self.users[nickname].status = UserStatus.ONLINE
            return True
        self.users[nickname] = ConnectedUser(nickname)
        return True

    def remove_user(self, nickname: str):
        if nickname in self.users:
            del self.users[nickname]
        if nickname in self.nick_to_token:
            token = self.nick_to_token.pop(nickname)
            self.tokens.pop(token, None)

    def add_user_token(self, nickname: str) -> str:
        if nickname in self.nick_to_token:
            old_token = self.nick_to_token[nickname]
            self.tokens.pop(old_token, None)
        
        token = secrets.token_hex(24)
        self.tokens[token] = nickname
        self.nick_to_token[nickname] = token
        return token

    def validate_token(self, token: str) -> Optional[str]:
        return self.tokens.get(token)

    def add_event(self, target_nickname: str, event_data: Dict):
        if target_nickname in self.users:
            self.event_queues[target_nickname].append(event_data)

    def get_and_clear_events(self, nickname: str) -> List[Dict]:
        if nickname in self.event_queues:
            events = self.event_queues.pop(nickname)
            return events if events else []
        return []

    def get_user(self, nickname: str) -> Optional[ConnectedUser]:
        return self.users.get(nickname)

    def get_user_status_str(self, nickname: str) -> str:
        user = self.get_user(nickname)
        return user.status.value if user else UserStatus.OFFLINE.value

state_manager = StateManager()