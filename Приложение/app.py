import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import psycopg2
from datetime import datetime

class DatabaseViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("Производство и отпуск изделий")
        self.root.geometry("1200x800")
        
        # Параметры подключения к БД
        self.db_params = {
            'host': 'localhost',
            'database': 'product_release_db',
            'user': 'postgres',
            'password': 'postgres',
            'port': '5432'
        }
        
        self.conn = None
        self.cursor = None
        self.current_table = None
        
        # Словарь переводов названий колонок на русский язык
        self.column_translations = {
            'Customers': {
                'customer_id': 'ID клиента',
                'company_name': 'Название компании',
                'contact_person': 'Контактное лицо',
                'phone': 'Телефон',
                'email': 'Email',
                'address': 'Адрес'
            },
            'Workshops': {
                'workshop_id': 'ID цеха',
                'workshop_name': 'Название цеха',
                'location': 'Расположение',
                'manager_name': 'Руководитель',
                'equipment_capacity': 'Вместимость оборудования',
                'specialization': 'Специализация'
            },
            'Products': {
                'product_id': 'ID изделия',
                'customer_id': 'ID клиента',
                'product_name': 'Название изделия',
                'product_code': 'Код изделия',
                'description': 'Описание',
                'unit_price': 'Цена за единицу'
            },
            'ProductionLot': {
                'lot_id': 'ID партии',
                'product_id': 'ID изделия',
                'workshop_id': 'ID цеха',
                'lot_number': 'Номер партии',
                'quantity_planned': 'Запланировано',
                'quantity_produced': 'Произведено',
                'production_start_date': 'Дата начала',
                'production_end_date': 'Дата окончания'
            },
            'Shipments': {
                'shipment_id': 'ID отправки',
                'lot_id': 'ID партии',
                'customer_id': 'ID клиента',
                'shipment_date': 'Дата отправки',
                'quantity_shipped': 'Количество отправлено',
                'delivery_address': 'Адрес доставки',
                'tracking_number': 'Номер отслеживания',
                'status': 'Статус'
            }
        }
        
        self.create_widgets()
        self.connect_to_db()
    
    def get_column_display_name(self, column_name, table_name=None):
        """Получение отображаемого названия колонки на русском языке"""
        # Если указана таблица, ищем перевод в ней
        if table_name and table_name in self.column_translations:
            return self.column_translations[table_name].get(column_name, column_name)
        
        # Иначе ищем во всех таблицах
        for table_translations in self.column_translations.values():
            if column_name in table_translations:
                return table_translations[column_name]
        
        # Если перевод не найден, возвращаем оригинальное название
        return column_name
        
    def connect_to_db(self):
        """Подключение к базе данных"""
        try:
            if self.conn:
                self.conn.close()
            
            self.conn = psycopg2.connect(**self.db_params)
            self.conn.autocommit = True
            self.cursor = self.conn.cursor()
            print("Успешное подключение к базе данных")
            
        except Exception as e:
            print(f"Ошибка подключения к базе данных: {e}")
            messagebox.showerror("Ошибка", f"Не удалось подключиться к базе данных: {e}")
    
    def create_widgets(self):
        """Создание элементов интерфейса"""
        # Фрейм для кнопок таблиц
        table_button_frame = ttk.Frame(self.root)
        table_button_frame.pack(pady=10, fill=tk.X)

        # Кнопки для каждой таблицы
        ttk.Button(table_button_frame, text="Клиенты", 
                  command=lambda: self.show_table("Customers", "Клиенты")).pack(side=tk.LEFT, padx=5)
        ttk.Button(table_button_frame, text="Цеха", 
                  command=lambda: self.show_table("Workshops", "Цеха")).pack(side=tk.LEFT, padx=5)
        ttk.Button(table_button_frame, text="Изделия", 
                  command=lambda: self.show_table("Products", "Изделия")).pack(side=tk.LEFT, padx=5)
        ttk.Button(table_button_frame, text="Производственные партии", 
                  command=lambda: self.show_table("ProductionLot", "Производственные партии")).pack(side=tk.LEFT, padx=5)
        ttk.Button(table_button_frame, text="Отпуск изделий", 
                  command=lambda: self.show_table("Shipments", "Отпуск изделий")).pack(side=tk.LEFT, padx=5)

        # Кнопка обновления
        ttk.Button(table_button_frame, text="Обновить все", 
                  command=self.refresh_all).pack(side=tk.LEFT, padx=5)

        # Фрейм для кнопок CRUD операций
        crud_frame = ttk.Frame(self.root)
        crud_frame.pack(pady=5, fill=tk.X)

        ttk.Button(crud_frame, text="Добавить запись", 
                  command=lambda: self.add_record(self.current_table)).pack(side=tk.LEFT, padx=5)
        ttk.Button(crud_frame, text="Редактировать запись", 
                  command=lambda: self.edit_record(self.current_table)).pack(side=tk.LEFT, padx=5)
        ttk.Button(crud_frame, text="Удалить запись", 
                  command=lambda: self.delete_record(self.current_table)).pack(side=tk.LEFT, padx=5)

        # Фрейм для отображения таблицы
        self.table_frame = ttk.Frame(self.root)
        self.table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Создание Treeview для отображения данных
        self.tree = ttk.Treeview(self.table_frame)

        # Scrollbar для таблицы
        scrollbar_y = ttk.Scrollbar(self.table_frame, orient="vertical", command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(self.table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)

        # Метка для отображения информации о таблице
        self.info_label = ttk.Label(self.root, text="Выберите таблицу для просмотра")
        self.info_label.pack(pady=5)

        # Фрейм для SQL запросов
        sql_frame = ttk.LabelFrame(self.root, text="Прямые SQL-запросы")
        sql_frame.pack(fill=tk.X, padx=10, pady=10)

        # Поле для ввода SQL запроса
        self.sql_text = scrolledtext.ScrolledText(sql_frame, height=4, wrap=tk.WORD)
        self.sql_text.pack(fill=tk.X, padx=5, pady=5)

        # Кнопки для SQL запросов
        sql_button_frame = ttk.Frame(sql_frame)
        sql_button_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(sql_button_frame, text="Выполнить запрос", 
                  command=self.execute_sql).pack(side=tk.LEFT, padx=5)
        ttk.Button(sql_button_frame, text="Очистить запрос", 
                  command=self.clear_sql).pack(side=tk.LEFT, padx=5)

        # Примеры запросов
        ttk.Button(sql_button_frame, text="Пример: SELECT", 
                  command=self.insert_select_example).pack(side=tk.LEFT, padx=5)
        ttk.Button(sql_button_frame, text="Пример: JOIN", 
                  command=self.insert_join_example).pack(side=tk.LEFT, padx=5)
        ttk.Button(sql_button_frame, text="Пример: INSERT", 
                  command=self.insert_insert_example).pack(side=tk.LEFT, padx=5)
    
    def show_table(self, table_name, display_name):
        """Отображение выбранной таблицы"""
        if not self.cursor:
            messagebox.showerror("Ошибка", "Нет подключения к базе данных")
            return

        try:
            # Устанавливаем текущую таблицу
            self.current_table = table_name

            # Очистка предыдущих данных
            for item in self.tree.get_children():
                self.tree.delete(item)
            self.tree["columns"] = []

            # Получение данных из таблицы (используем параметризованный запрос)
            # Для имени таблицы используем форматирование, так как psycopg2 не поддерживает параметры для идентификаторов
            query = f'SELECT * FROM "{table_name}"'
            self.cursor.execute(query)
            rows = self.cursor.fetchall()

            # Получение названий колонок (используем параметризованный запрос)
            self.cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = %s
                ORDER BY ordinal_position
            """, (table_name,))
            columns = [col[0] for col in self.cursor.fetchall()]

            # Настройка колонок Treeview
            self.tree["columns"] = columns
            self.tree.column("#0", width=0, stretch=tk.NO)

            for col in columns:
                # Используем перевод, если он есть, иначе оригинальное название
                col_display_name = self.get_column_display_name(col, table_name)
                self.tree.column(col, anchor=tk.W, width=120)
                self.tree.heading(col, text=col_display_name, anchor=tk.W)

            # Заполнение данными
            for row in rows:
                self.tree.insert("", tk.END, values=row)

            # Обновление информации о таблице
            self.info_label.config(text=f"Таблица: {display_name} | Записей: {len(rows)}")

        except Exception as e:
            error_msg = f"Ошибка при получении данных из таблицы {table_name}: {e}"
            print(error_msg)
            self.info_label.config(text=f"Ошибка: {e}")
            messagebox.showerror("Ошибка", error_msg)
    
    def execute_sql(self):
        """Выполнение SQL запроса"""
        if not self.cursor:
            messagebox.showerror("Ошибка", "Нет подключения к базе данных")
            return
            
        sql = self.sql_text.get("1.0", tk.END).strip()
        if not sql:
            messagebox.showwarning("Предупреждение", "Введите SQL запрос")
            return
        
        try:
            # Очистка предыдущих данных
            for item in self.tree.get_children():
                self.tree.delete(item)
            self.tree["columns"] = []
            
            # Выполнение запроса
            self.cursor.execute(sql)
            
            # Если запрос возвращает данные (SELECT)
            if self.cursor.description:
                rows = self.cursor.fetchall()
                # Получаем оригинальные имена колонок
                original_columns = [desc[0] for desc in self.cursor.description]
                
                # Создаем безопасные имена колонок для Treeview (заменяем проблемные символы)
                safe_columns = []
                column_mapping = {}  # Маппинг безопасных имен к оригинальным
                
                for i, col in enumerate(original_columns):
                    # Создаем безопасное имя для Treeview (Treeview не любит точки, пробелы и некоторые символы)
                    safe_name = f"col_{i}"
                    safe_columns.append(safe_name)
                    column_mapping[safe_name] = col
                
                # Настройка колонок Treeview
                self.tree["columns"] = safe_columns
                self.tree.column("#0", width=0, stretch=tk.NO)
                
                for safe_col, original_col in zip(safe_columns, original_columns):
                    # Используем перевод, если он есть, иначе оригинальное название
                    col_display_name = self.get_column_display_name(original_col)
                    self.tree.column(safe_col, anchor=tk.W, width=120)
                    self.tree.heading(safe_col, text=col_display_name, anchor=tk.W)
                
                # Заполнение данными
                for row in rows:
                    self.tree.insert("", tk.END, values=row)
                
                self.info_label.config(text=f"Запрос выполнен. Найдено записей: {len(rows)}")
            else:
                # Для запросов без возврата данных (INSERT, UPDATE, DELETE)
                self.info_label.config(text=f"Запрос выполнен успешно. Затронуто строк: {self.cursor.rowcount}")
                
        except Exception as e:
            error_msg = f"Ошибка при выполнении SQL запроса: {e}"
            print(error_msg)
            self.info_label.config(text=f"Ошибка: {e}")
            messagebox.showerror("Ошибка", error_msg)
    
    def clear_sql(self):
        """Очистка поля SQL запроса"""
        self.sql_text.delete("1.0", tk.END)
    
    def insert_select_example(self):
        """Вставка примера SELECT запроса"""
        example = """-- Получить все изделия дороже 2000 рублей
SELECT product_id, product_name, unit_price 
FROM "Products" 
WHERE unit_price > 2000 
ORDER BY unit_price DESC;"""
        self.sql_text.delete("1.0", tk.END)
        self.sql_text.insert("1.0", example)
    
    def insert_join_example(self):
        """Вставка примера JOIN запроса"""
        example = """-- Получить информацию о производственных партиях с названиями изделий и цехов
SELECT pl.lot_id, p.product_name, w.workshop_name, pl.quantity_planned, pl.quantity_produced
FROM "ProductionLot" pl
JOIN "Products" p ON pl.product_id = p.product_id
JOIN "Workshops" w ON pl.workshop_id = w.workshop_id
ORDER BY pl.lot_id;"""
        self.sql_text.delete("1.0", tk.END)
        self.sql_text.insert("1.0", example)
    
    def insert_insert_example(self):
        """Вставка примера INSERT запроса"""
        example = """-- Добавить нового клиента
INSERT INTO "Customers" (company_name, contact_person, phone, email, address)
VALUES ('ООО Новый Клиент', 'Иван Иванов', '+7-900-123-4567', 'ivan@newclient.ru', 'Москва, ул. Новая 1');"""
        self.sql_text.delete("1.0", tk.END)
        self.sql_text.insert("1.0", example)
    
    def refresh_all(self):
        """Обновление всех данных"""
        self.info_label.config(text="Обновление данных...")
        self.connect_to_db()
        if self.current_table:
            # Если была открыта таблица, обновляем её
            table_display_names = {
                "Customers": "Клиенты",
                "Workshops": "Цеха",
                "Products": "Изделия",
                "ProductionLot": "Производственные партии",
                "Shipments": "Отпуск изделий"
            }
            display_name = table_display_names.get(self.current_table, self.current_table)
            self.show_table(self.current_table, display_name)
        else:
            self.info_label.config(text="Выберите таблицу для просмотра")
            # Очищаем таблицу
            for item in self.tree.get_children():
                self.tree.delete(item)
            self.tree["columns"] = []
    
    def __del__(self):
        """Закрытие соединения при уничтожении объекта"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
    
    def get_primary_key(self, table_name):
        """Получение имени первичного ключа таблицы"""
        try:
            self.cursor.execute("""
                SELECT column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                    ON tc.constraint_name = kcu.constraint_name
                    AND tc.table_schema = kcu.table_schema
                WHERE tc.constraint_type = 'PRIMARY KEY'
                    AND tc.table_name = %s
                ORDER BY kcu.ordinal_position
                LIMIT 1
            """, (table_name,))
            result = self.cursor.fetchone()
            return result[0] if result else None
        except Exception as e:
            print(f"Ошибка при получении первичного ключа: {e}")
            return None
    
    def convert_value(self, value, data_type):
        """Преобразование значения в соответствии с типом данных"""
        if value is None or value == '':
            return None
        
        value = value.strip()
        if not value:
            return None
        
        data_type_lower = data_type.lower()
        
        # Числовые типы
        if 'int' in data_type_lower or 'serial' in data_type_lower:
            try:
                return int(value)
            except ValueError:
                return None
        elif 'decimal' in data_type_lower or 'numeric' in data_type_lower or 'real' in data_type_lower or 'double' in data_type_lower:
            try:
                return float(value)
            except ValueError:
                return None
        elif 'date' in data_type_lower:
            return value  # Дата в формате строки 'YYYY-MM-DD'
        elif 'bool' in data_type_lower:
            return value.lower() in ('true', '1', 'yes', 'да')
        else:
            # Строковые типы
            return value
    
    def add_record(self, table_name):
        """Добавление новой записи"""
        if not self.cursor:
            messagebox.showerror("Ошибка", "Нет подключения к базе данных")
            return
        
        try:
            # Получаем информацию о колонках таблицы
            self.cursor.execute("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns 
                WHERE table_name = %s
                ORDER BY ordinal_position
            """, (table_name,))
            columns = self.cursor.fetchall()
            
            # Получаем первичный ключ
            pk_name = self.get_primary_key(table_name)
            
            # Создаем диалоговое окно для ввода данных
            dialog = tk.Toplevel(self.root)
            dialog.title(f"Добавить запись в {table_name}")
            dialog.geometry("500x600")
            dialog.transient(self.root)
            dialog.grab_set()
            
            # Добавляем скроллинг
            canvas = tk.Canvas(dialog)
            scrollbar = ttk.Scrollbar(dialog, orient="vertical", command=canvas.yview)
            scrollable_frame = ttk.Frame(canvas)
            
            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )
            
            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)
            
            entries = {}
            col_info = {}
            row = 0
            
            for col_name, data_type, is_nullable, column_default in columns:
                # Пропускаем автоинкрементные поля (SERIAL)
                if column_default and 'nextval' in str(column_default):
                    continue
                if col_name == pk_name and column_default:
                    continue
                
                # Получаем русское название колонки
                col_display_name = self.get_column_display_name(col_name, table_name)
                ttk.Label(scrollable_frame, text=f"{col_display_name} ({data_type}):").grid(row=row, column=0, sticky="w", padx=5, pady=2)
                entry = ttk.Entry(scrollable_frame, width=40)
                entry.grid(row=row, column=1, sticky="ew", padx=5, pady=2)
                entries[col_name] = entry
                col_info[col_name] = (data_type, is_nullable)
                row += 1
            
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
            
            # Фрейм для кнопок
            button_frame = ttk.Frame(dialog)
            button_frame.pack(pady=10)
            
            def save_record():
                try:
                    # Формируем данные для вставки
                    columns_list = []
                    values_list = []
                    params = []
                    
                    for col_name, entry in entries.items():
                        value = entry.get()
                        data_type, is_nullable = col_info[col_name]
                        
                        # Преобразуем значение
                        converted_value = self.convert_value(value, data_type)
                        
                        # Проверяем обязательные поля
                        if converted_value is None and is_nullable == 'NO':
                            messagebox.showerror("Ошибка", f"Поле '{col_name}' обязательно для заполнения")
                            return
                        
                        columns_list.append(f'"{col_name}"')
                        values_list.append("%s")
                        params.append(converted_value)
                    
                    # Формируем SQL запрос с параметрами
                    columns_str = ", ".join(columns_list)
                    values_str = ", ".join(values_list)
                    query = f'INSERT INTO "{table_name}" ({columns_str}) VALUES ({values_str})'
                    
                    self.cursor.execute(query, params)
                    self.conn.commit()
                    
                    messagebox.showinfo("Успех", "Запись успешно добавлена")
                    dialog.destroy()
                    self.show_table(table_name, table_name)  # Обновляем таблицу
                    
                except Exception as e:
                    messagebox.showerror("Ошибка", f"Ошибка при добавлении записи: {e}")
            
            ttk.Button(button_frame, text="Сохранить", command=save_record).pack(side=tk.LEFT, padx=5)
            ttk.Button(button_frame, text="Отмена", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
            
            scrollable_frame.columnconfigure(1, weight=1)
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при получении структуры таблицы: {e}")
    
    def edit_record(self, table_name):
        """Редактирование выбранной записи"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите запись для редактирования")
            return
        
        if not self.cursor:
            messagebox.showerror("Ошибка", "Нет подключения к базе данных")
            return
        
        try:
            # Получаем выбранную запись
            item = selection[0]
            values = self.tree.item(item, 'values')
            
            # Получаем информацию о колонках таблицы
            self.cursor.execute("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns 
                WHERE table_name = %s
                ORDER BY ordinal_position
            """, (table_name,))
            columns = self.cursor.fetchall()
            
            # Получаем первичный ключ
            pk_name = self.get_primary_key(table_name)
            if not pk_name:
                messagebox.showerror("Ошибка", "Не удалось определить первичный ключ таблицы")
                return
            
            # Находим индекс первичного ключа
            pk_index = None
            for i, (col_name, _, _, _) in enumerate(columns):
                if col_name == pk_name:
                    pk_index = i
                    break
            
            if pk_index is None or pk_index >= len(values):
                messagebox.showerror("Ошибка", "Не удалось определить значение первичного ключа")
                return
            
            pk_value = values[pk_index]
            
            # Создаем диалоговое окно для редактирования
            dialog = tk.Toplevel(self.root)
            dialog.title(f"Редактировать запись в {table_name}")
            dialog.geometry("500x600")
            dialog.transient(self.root)
            dialog.grab_set()
            
            # Добавляем скроллинг
            canvas = tk.Canvas(dialog)
            scrollbar = ttk.Scrollbar(dialog, orient="vertical", command=canvas.yview)
            scrollable_frame = ttk.Frame(canvas)
            
            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )
            
            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)
            
            entries = {}
            col_info = {}
            row = 0
            
            for i, (col_name, data_type, is_nullable, column_default) in enumerate(columns):
                # Получаем русское название колонки
                col_display_name = self.get_column_display_name(col_name, table_name)
                ttk.Label(scrollable_frame, text=f"{col_display_name} ({data_type}):").grid(row=row, column=0, sticky="w", padx=5, pady=2)
                entry = ttk.Entry(scrollable_frame, width=40)
                if i < len(values):
                    entry.insert(0, str(values[i]) if values[i] is not None else "")
                entry.grid(row=row, column=1, sticky="ew", padx=5, pady=2)
                entries[col_name] = entry
                col_info[col_name] = (data_type, is_nullable)
                row += 1
            
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
            
            # Фрейм для кнопок
            button_frame = ttk.Frame(dialog)
            button_frame.pack(pady=10)
            
            def update_record():
                try:
                    # Формируем данные для обновления
                    set_clauses = []
                    params = []
                    
                    for col_name, entry in entries.items():
                        # Пропускаем первичный ключ
                        if col_name == pk_name:
                            continue
                        
                        value = entry.get()
                        data_type, is_nullable = col_info[col_name]
                        
                        # Преобразуем значение
                        converted_value = self.convert_value(value, data_type)
                        
                        # Проверяем обязательные поля
                        if converted_value is None and is_nullable == 'NO':
                            messagebox.showerror("Ошибка", f"Поле '{col_name}' обязательно для заполнения")
                            return
                        
                        set_clauses.append(f'"{col_name}" = %s')
                        params.append(converted_value)
                    
                    # Добавляем значение первичного ключа для WHERE
                    params.append(pk_value)
                    
                    # Формируем SQL запрос с параметрами
                    set_clause = ", ".join(set_clauses)
                    query = f'UPDATE "{table_name}" SET {set_clause} WHERE "{pk_name}" = %s'
                    
                    self.cursor.execute(query, params)
                    self.conn.commit()
                    
                    messagebox.showinfo("Успех", "Запись успешно обновлена")
                    dialog.destroy()
                    self.show_table(table_name, table_name)  # Обновляем таблицу
                    
                except Exception as e:
                    messagebox.showerror("Ошибка", f"Ошибка при обновлении записи: {e}")
            
            ttk.Button(button_frame, text="Сохранить", command=update_record).pack(side=tk.LEFT, padx=5)
            ttk.Button(button_frame, text="Отмена", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
            
            scrollable_frame.columnconfigure(1, weight=1)
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при редактировании записи: {e}")
    
    def delete_record(self, table_name):
        """Удаление выбранной записи"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите запись для удаления")
            return
        
        if not self.cursor:
            messagebox.showerror("Ошибка", "Нет подключения к базе данных")
            return
        
        try:
            item = selection[0]
            values = self.tree.item(item, 'values')
            
            # Получаем первичный ключ
            pk_name = self.get_primary_key(table_name)
            if not pk_name:
                messagebox.showerror("Ошибка", "Не удалось определить первичный ключ таблицы")
                return
            
            # Получаем названия колонок для определения индекса первичного ключа
            self.cursor.execute("""
                SELECT column_name
                FROM information_schema.columns 
                WHERE table_name = %s
                ORDER BY ordinal_position
            """, (table_name,))
            column_names = [col[0] for col in self.cursor.fetchall()]
            
            # Находим индекс первичного ключа
            pk_index = column_names.index(pk_name) if pk_name in column_names else 0
            
            if pk_index >= len(values):
                messagebox.showerror("Ошибка", "Не удалось определить значение первичного ключа")
                return
            
            pk_value = values[pk_index]
            
            # Подтверждение удаления
            if messagebox.askyesno("Подтверждение", f"Вы уверены, что хотите удалить запись с {pk_name} = {pk_value}?"):
                query = f'DELETE FROM "{table_name}" WHERE "{pk_name}" = %s'
                self.cursor.execute(query, (pk_value,))
                self.conn.commit()
                
                messagebox.showinfo("Успех", "Запись успешно удалена")
                self.show_table(table_name, table_name)  # Обновляем таблицу
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при удалении записи: {e}")
    
def main():
    root = tk.Tk()
    app = DatabaseViewer(root)
    
    def on_closing():
        if app.conn:
            app.conn.close()
        root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()