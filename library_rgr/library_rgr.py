from config import get_db_dsn
from models.database_model import DatabaseModel
from views.console_view import ConsoleView
from controllers.main_controller import MainController


def main():
    dsn = get_db_dsn()
    model = DatabaseModel(dsn)
    view = ConsoleView()
    controller = MainController(model, view)
    controller.run()


if __name__ == "__main__":
    main()