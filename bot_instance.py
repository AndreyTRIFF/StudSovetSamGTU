# bot_instance.py  (новый файл в корне проекта)
print("DEBUG: bot_instance.py успешно импортирован!")
import telebot
from config import TOKEN

bot = telebot.TeleBot(TOKEN)