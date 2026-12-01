"""Создать пустую рабочую базу без запуска окна."""
import database

if __name__ == '__main__':
    database.init_database()
    print('База готова:', database.DB_PATH)
