"""Comando de gerenciamento que inicia o bot do Telegram em modo polling."""
from django.core.management.base import BaseCommand

from telegram_bot.bot import TelegramBot


class Command(BaseCommand):
    help = "Inicia o bot do Telegram em modo polling."

    def handle(self, *args, **options) -> None:
        self.stdout.write(self.style.SUCCESS("Iniciando bot do Telegram..."))
        TelegramBot().iniciar()
