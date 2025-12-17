from enum import Enum

class UserStatus(Enum):
    ONLINE = 'Online'
    IN_CALL = 'Em Chamada'
    OFFLINE = 'Offline'