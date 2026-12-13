from config import get_db_dsn
from models.database_model import DatabaseModel
from models.orm_model import OrmDatabaseModel
from views.console_view import ConsoleView
from controllers.main_controller import MainController


def main():
    dsn = get_db_dsn()
    
    print("Оберіть режим роботи з БД:")
    print("1 - SQL (psycopg)")
    print("2 - ORM (SQLAlchemy)")
    choice = input("Ваш вибір (1 або 2): ").strip()

    if choice == "2":
        model = OrmDatabaseModel(dsn)
    else:
        model = DatabaseModel(dsn)

    view = ConsoleView()
    controller = MainController(model, view)
    controller.run()


if __name__ == "__main__":
    main()