# state_manager.py
print("DEBUG: state_manager.py успешно импортирован!")
from typing import Dict, Any, Optional
from collections import defaultdict


class UserStateManager:
    """
    Централизованное хранилище состояний пользователей.
    Заменяет множество глобальных словарей.
    """

    def __init__(self):
        self.states: Dict[int, Dict[str, Any]] = defaultdict(dict)
        self.feedback_waiting: Dict[int, bool] = {}
        self.pending_profile_changes: Dict[int, Dict[str, Any]] = {}

    # ────────────────────────────────────────────────
    # Общие методы
    # ────────────────────────────────────────────────

    def set(self, chat_id: int, key: str, value: Any) -> None:
        self.states[chat_id][key] = value

    def get(self, chat_id: int, key: str, default: Any = None) -> Any:
        return self.states[chat_id].get(key, default)

    def pop(self, chat_id: int, key: str, default: Any = None) -> Any:
        return self.states[chat_id].pop(key, default)

    def clear(self, chat_id: int, keys: Optional[list[str]] = None) -> None:
        if keys:
            for k in keys:
                self.states[chat_id].pop(k, None)
        else:
            self.states.pop(chat_id, None)

    def clear_all(self, chat_id: int) -> None:
        self.states.pop(chat_id, None)
        self.feedback_waiting.pop(chat_id, None)

    # ────────────────────────────────────────────────
    # Специфические методы (для удобства)
    # ────────────────────────────────────────────────

    # Создание мероприятия
    def set_creating_event(self, chat_id: int, data: dict) -> None:
        self.set(chat_id, "creating_event", data)

    def get_creating_event(self, chat_id: int) -> Optional[dict]:
        return self.get(chat_id, "creating_event")

    def set_event_step(self, chat_id: int, step: str) -> None:
        self.set(chat_id, "event_creation_step", step)

    def get_event_step(self, chat_id: int) -> Optional[str]:
        return self.get(chat_id, "event_creation_step")

    # Регистрация пользователя
    def set_reg_step(self, chat_id: int, step: str) -> None:
        self.set(chat_id, "registration_step", step)

    def get_reg_step(self, chat_id: int) -> Optional[str]:
        return self.get(chat_id, "registration_step")

    def set_reg_data(self, chat_id: int, data: dict) -> None:
        self.set(chat_id, "registration_data", data)

    def get_reg_data(self, chat_id: int) -> Optional[dict]:
        return self.get(chat_id, "registration_data")

    # Регистрация команды
    def set_team_reg(self, chat_id: int, data: dict) -> None:
        self.set(chat_id, "registering_team", data)

    def get_team_reg(self, chat_id: int) -> Optional[dict]:
        return self.get(chat_id, "registering_team")

    # Редактирование профиля
    def set_editing_profile(self, chat_id: int, value: bool = True) -> None:
        self.set(chat_id, "editing_profile", value)

    def is_editing_profile(self, chat_id: int) -> bool:
        return self.get(chat_id, "editing_profile", False)

    def set_edit_step(self, chat_id: int, step: str) -> None:
        self.set(chat_id, "editing_profile_step", step)

    def get_edit_step(self, chat_id: int) -> Optional[str]:
        return self.get(chat_id, "editing_profile_step")

    def set_edit_data(self, chat_id: int, data: dict) -> None:
        self.set(chat_id, "editing_profile_data", data)

    def get_edit_data(self, chat_id: int) -> Optional[dict]:
        return self.get(chat_id, "editing_profile_data")

    # Обратная связь
    def set_feedback_waiting(self, chat_id: int, waiting: bool = True) -> None:
        if waiting:
            self.feedback_waiting[chat_id] = True
        else:
            self.feedback_waiting.pop(chat_id, None)

    def is_feedback_waiting(self, chat_id: int) -> bool:
        return chat_id in self.feedback_waiting


# Глобальный экземпляр
state_manager = UserStateManager()