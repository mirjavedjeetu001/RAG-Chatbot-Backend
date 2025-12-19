from django.apps import AppConfig


class ChatConfig(AppConfig):
    name = 'chat'
    _initialized = False

    def ready(self):
        if ChatConfig._initialized:
            return
        ChatConfig._initialized = True
        from .tasks import start_scheduler
        from .rag import refresh_index

        start_scheduler()
        refresh_index()


class ChatConfig(AppConfig):
    name = 'chat'
