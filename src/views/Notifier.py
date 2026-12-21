from nicegui import ui


class Notifier:
    @staticmethod
    def info(message: str):
        ui.notify(message, type="info")

    @staticmethod
    def success(message: str):
        ui.notify(message, type="positive")

    @staticmethod
    def warn(message: str):
        ui.notify(message, type="warning")

    @staticmethod
    def error(message: str):
        ui.notify(message, type="negative")
