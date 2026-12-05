import os

file_path = r"C:\Users\Loq\AppData\Roaming\EXILED\TEST.py"

try:
    os.remove(file_path)
    print("Файл удалён")
except FileNotFoundError:
    print("Файл не найден")
except PermissionError:
    print("Нет прав доступа — возможно, файл занят другой программой")
except Exception as e:
    print(f"Ошибка: {e}")