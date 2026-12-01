from pathlib import Path  # Для работы с путями к файлам приложения
import webview  # Для создания окна приложения и связи js с ph
from backend import StudyCards  # Подключаем класс с основной логикой приложения


def main():  
    api = StudyCards() #Создаём объект класса StudyCards. Он отвечает за основные операции программы и взаимодействие с базой данных SQLite
    window = webview.create_window(  # Cоздаём обычное окно программы, внутри которого будет отображаться HTML-интерфейс
        'StudyCards',  
        str(Path(__file__).with_name('index.html').resolve()),  # программа ищет файл index.html, в котором находится внешний вид приложения, и открывает его в созданном окне.
        js_api=api,  # Эта настройка связывает JavaScript с Python и позволяет вызывать методы Python из интерфейса
        #Настройка размеров окна
        width=1200, 
        height=800,  
        min_size=(850, 600),  
    ) 
    api.dialog = window  # Сохранение ссылки на окно чтобы другие методы Python могли обращаться к этому окну
    webview.start(debug=False)  # Запускаем графическое окно приложения. После этого пользователь может работать с программой


if __name__ == '__main__':  
    main()  
