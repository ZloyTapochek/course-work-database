import flet as ft


'''
Суть такая: сначала создадим все функцие, за которые буду отвечать кнопки.
Например: "выдача таблицы изделия", "выдача таблицы "заказы", "создание записи" и т.д.
Затем в отдельной функции присвоим кнопкам параметр "on_click" и припишем им те самые функции
'''




def refresh_all_page(page: ft.Page): 
    return

def main(page: ft.Page):
##################### Блок хэндлеров #####################
    def products_bt_func(e):
        text_field.value = "Мы обновили текст с помощью"
        page.update()




##################### Блок создания контролсов #####################
    # Заголовок в шапке окна
    page.title= 'Приложение для работы с базой данных "Отпуск изделий"'

    # Создание главного текстового поля
    text_field = ft.TextField(
        value="Текст только для чтения",
        # multiline=True,  # Разрешает многострочный текст
        # min_lines=10,    # Минимальное количество строк
        # max_lines=20,    # Максимальное количество строк
        read_only=True,  # Только для чтения (альтернатива disabled)
        text_size=14    # Размер шрифта
        # width=800,       # Ширина в пикселях
        # height=300       # Высота в пикселях
    )

    # Создаем кнопочки и текстовое поле
    # Кнопка для выбора таблицы "Изделия"
    products_bt = ft.ElevatedButton("Изделия", on_click=products_bt_func)
    # Кнопка для выбора таблицы "Поставщики"
    suppliers_bt = ft.ElevatedButton("Поставщики")
    # Кнопка для выбора таблицы "Клиенты"
    clients_bt = ft.ElevatedButton("Клиенты")
    # Кнопка для выбора таблицы "Заказы"
    orders_bt = ft.ElevatedButton("Заказы")
    # Кнопка для выбора таблицы "Детали заказа"
    order_details_bt = ft.ElevatedButton("Детали заказа")
    # Кнопка для создания записи
    create_bt = ft.ElevatedButton("Создать")
    # Кнопка для удаления записи
    delete_bt = ft.ElevatedButton("Удалить")
    # Кнопка для изменения записей
    change_bt = ft.ElevatedButton("Изменить")
    # Кнопка для перехода в расширенный режим
    advanced_mode_bt = ft.ElevatedButton("Расширенный режим")





##################### Блок добавления контролсов #####################
    # Добавление кнопок для выбора таблиц
    first_row = ft.Row(
        controls=[
            products_bt,
            suppliers_bt,
            clients_bt,
            orders_bt,
            order_details_bt
        ]
    )

    # Добавление кнопок для работы с записями и расширенного режима
    second_row = ft.Row(
        controls=[
            create_bt,
            delete_bt,
            change_bt,
            ft.Container(
                content=advanced_mode_bt,
                expand=True,
                alignment=ft.alignment.center_right
            )
        ]
    )

    # Добавляем все элементы на страницу
    # page.add() автоматически вызывает page.update()
    page.add(first_row, text_field, second_row)



ft.app(main)