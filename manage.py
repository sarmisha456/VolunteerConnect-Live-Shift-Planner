
import os
import sys
import threading
import webbrowser


def open_admin():
    webbrowser.open("http://127.0.0.1:8000/admin/")


def main():
    os.environ.setdefault(
        "DJANGO_SETTINGS_MODULE",
        "volunteerconnect.settings"
    )

    if len(sys.argv) > 1 and sys.argv[1] == "runserver":
        threading.Timer(2, open_admin).start()

    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()

