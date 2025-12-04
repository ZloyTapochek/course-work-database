import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import psycopg2
from psycopg2 import errors as psycopg2_errors
from datetime import datetime
import re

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
        self.data_source = None  # 'table' или 'sql' - источник данных в Treeview
        self.sql_table_name = None  # Имя таблицы из последнего SQL запроса (если применимо)
        self.column_mapping = {}  # Маппинг колонок из SQL запроса к оригинальным именам
        self.sql_column_names = []  # Оригинальные имена колонок из SQL запроса
        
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
            
            # Устанавливаем источник данных
            self.data_source = 'table'
            self.sql_table_name = None
            self.column_mapping = {}
            self.sql_column_names = []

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
                
                # Устанавливаем источник данных
                self.data_source = 'sql'
                
                # Пытаемся определить таблицу из SQL запроса
                self.sql_table_name = None
                sql_upper = sql.upper().strip()
                
                if sql_upper.startswith('SELECT') and 'FROM' in sql_upper:
                    # Пытаемся найти имя таблицы после FROM
                    from_index = sql_upper.find('FROM')
                    from_part = sql[from_index + 4:].strip()
                    
                    # Убираем JOIN и другие части
                    for keyword in ['JOIN', 'WHERE', 'ORDER', 'GROUP', 'HAVING', 'LIMIT']:
                        if keyword in from_part.upper():
                            from_part = from_part.split(keyword)[0].strip()
                    
                    # Обрабатываем кавычки и алиасы
                    from_part = from_part.strip()
                    if from_part.startswith('"'):
                        # Имя таблицы в кавычках
                        end_quote = from_part.find('"', 1)
                        if end_quote > 0:
                            table_name = from_part[1:end_quote]
                        else:
                            table_name = from_part[1:].split()[0]
                    else:
                        # Имя таблицы без кавычек
                        table_name = from_part.split()[0]
                    
                    # Убираем кавычки если остались
                    table_name = table_name.strip('"')
                    
                    # Проверяем, что это одна из наших таблиц
                    if table_name in ['Customers', 'Workshops', 'Products', 'ProductionLot', 'Shipments']:
                        self.sql_table_name = table_name
                
                # Если не удалось определить таблицу из SQL, пытаемся определить по первичному ключу в результатах
                if not self.sql_table_name:
                    # Проверяем, есть ли в результатах первичные ключи известных таблиц
                    known_tables = {
                        'customer_id': 'Customers',
                        'workshop_id': 'Workshops',
                        'product_id': 'Products',
                        'lot_id': 'ProductionLot',
                        'shipment_id': 'Shipments'
                    }
                    
                    for pk_col, table_name in known_tables.items():
                        if pk_col in original_columns:
                            self.sql_table_name = table_name
                            break
                
                # Сохраняем маппинг колонок и оригинальные имена
                self.column_mapping = column_mapping
                self.sql_column_names = original_columns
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
    
    def check_referencing_tables(self, table_name, pk_name, pk_value):
        """Проверка, есть ли связанные записи в других таблицах
        Возвращает список кортежей (table_name, column_name, count) или None"""
        try:
            # Получаем информацию о внешних ключах, которые ссылаются на эту таблицу
            self.cursor.execute("""
                SELECT 
                    tc.table_name as referencing_table,
                    kcu.column_name as referencing_column
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                    ON tc.constraint_name = kcu.constraint_name
                    AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage ccu
                    ON ccu.constraint_name = tc.constraint_name
                    AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
                    AND ccu.table_name = %s
                    AND ccu.column_name = %s
            """, (table_name, pk_name))
            
            referencing_info = self.cursor.fetchall()
            
            if not referencing_info:
                return None
            
            # Проверяем, есть ли реальные ссылки
            references = []
            
            for ref_table, ref_column in referencing_info:
                # Проверяем количество связанных записей
                check_query = f'SELECT COUNT(*) FROM "{ref_table}" WHERE "{ref_column}" = %s'
                self.cursor.execute(check_query, (pk_value,))
                count = self.cursor.fetchone()[0]
                
                if count > 0:
                    references.append((ref_table, ref_column, count))
            
            return references if references else None
            
        except Exception as e:
            print(f"Ошибка при проверке связанных записей: {e}")
            return None
    
    def cascade_delete(self, table_name, pk_name, pk_value, referencing_tables):
        """Выполнение каскадного удаления: сначала удаляет связанные записи, затем основную
        Обрабатывает многоуровневые зависимости рекурсивно"""
        try:
            # Определяем порядок удаления на основе зависимостей
            # Чем меньше число, тем раньше удаляется (дочерние таблицы удаляются первыми)
            delete_order = {
                'Shipments': 1,      # Самая дочерняя таблица
                'ProductionLot': 2,
                'Products': 3,
                'Workshops': 3,
                'Customers': 4       # Родительские таблицы
            }
            
            # Сортируем связанные таблицы по порядку удаления
            sorted_refs = sorted(referencing_tables, key=lambda x: delete_order.get(x[0], 99))
            
            # Удаляем связанные записи в правильном порядке
            # Для каждой связанной таблицы проверяем, нет ли у неё своих зависимостей
            for ref_table, ref_column, count in sorted_refs:
                # Получаем первичный ключ связанной таблицы
                ref_pk = self.get_primary_key(ref_table)
                
                if ref_pk:
                    # Получаем все записи, которые нужно удалить из этой таблицы
                    get_refs_query = f'SELECT "{ref_pk}" FROM "{ref_table}" WHERE "{ref_column}" = %s'
                    self.cursor.execute(get_refs_query, (pk_value,))
                    ref_records = self.cursor.fetchall()
                    
                    # Для каждой записи проверяем, нет ли у неё зависимостей
                    for (ref_pk_value,) in ref_records:
                        # Рекурсивно проверяем зависимости этой записи
                        sub_refs = self.check_referencing_tables(ref_table, ref_pk, ref_pk_value)
                        if sub_refs:
                            # Рекурсивно удаляем зависимости
                            self.cascade_delete(ref_table, ref_pk, ref_pk_value, sub_refs)
                    
                    # Удаляем все записи из связанной таблицы
                    delete_query = f'DELETE FROM "{ref_table}" WHERE "{ref_column}" = %s'
                    self.cursor.execute(delete_query, (pk_value,))
                    print(f"Удалено {self.cursor.rowcount} записей из таблицы {ref_table}")
                else:
                    # Если не удалось определить первичный ключ, просто удаляем
                    delete_query = f'DELETE FROM "{ref_table}" WHERE "{ref_column}" = %s'
                    self.cursor.execute(delete_query, (pk_value,))
                    print(f"Удалено {self.cursor.rowcount} записей из таблицы {ref_table}")
            
            # Удаляем основную запись
            delete_query = f'DELETE FROM "{table_name}" WHERE "{pk_name}" = %s'
            self.cursor.execute(delete_query, (pk_value,))
            self.conn.commit()
            
            return True
            
        except Exception as e:
            self.conn.rollback()
            raise e
    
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
            # Определяем реальную таблицу для редактирования
            # Если данные пришли из SQL запроса, используем таблицу из SQL запроса
            actual_table = table_name
            if self.data_source == 'sql':
                if self.sql_table_name:
                    actual_table = self.sql_table_name
                else:
                    # Пытаемся определить таблицу по первичному ключу в результатах
                    if self.sql_column_names:
                        known_tables = {
                            'customer_id': 'Customers',
                            'workshop_id': 'Workshops',
                            'product_id': 'Products',
                            'lot_id': 'ProductionLot',
                            'shipment_id': 'Shipments'
                        }
                        
                        for pk_col, table_name_val in known_tables.items():
                            if pk_col in self.sql_column_names:
                                actual_table = table_name_val
                                self.sql_table_name = table_name_val  # Сохраняем для будущего использования
                                break
                        
                        if actual_table == table_name and actual_table not in ['Customers', 'Workshops', 'Products', 'ProductionLot', 'Shipments']:
                            messagebox.showerror("Ошибка", "Невозможно определить таблицу для редактирования. Убедитесь, что в результатах запроса присутствует первичный ключ одной из таблиц.")
                            return
            
            # Получаем выбранную запись
            item = selection[0]
            values = self.tree.item(item, 'values')
            
            # Получаем информацию о колонках таблицы
            self.cursor.execute("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns 
                WHERE table_name = %s
                ORDER BY ordinal_position
            """, (actual_table,))
            columns = self.cursor.fetchall()
            
            # Получаем первичный ключ
            pk_name = self.get_primary_key(actual_table)
            if not pk_name:
                messagebox.showerror("Ошибка", "Не удалось определить первичный ключ таблицы")
                return
            
            # Определяем значение первичного ключа
            pk_value = None
            if self.data_source == 'sql':
                # Если данные из SQL запроса, ищем первичный ключ в результатах
                # Используем сохраненные имена колонок
                column_names = self.sql_column_names if self.sql_column_names else []
                # Если у нас есть маппинг, используем его
                if self.column_mapping:
                    # Ищем первичный ключ в маппинге
                    for safe_name, original_name in self.column_mapping.items():
                        if original_name == pk_name:
                            # Находим индекс в safe_columns
                            safe_columns = list(self.column_mapping.keys())
                            if safe_name in safe_columns:
                                pk_index = safe_columns.index(safe_name)
                                if pk_index < len(values):
                                    pk_value = values[pk_index]
                                    break
                # Если не нашли через маппинг, ищем напрямую в column_names
                if pk_value is None and pk_name in column_names:
                    pk_index = column_names.index(pk_name)
                    if pk_index < len(values):
                        pk_value = values[pk_index]
            else:
                # Если данные из обычного просмотра таблицы, используем стандартную логику
                pk_index = None
                for i, (col_name, _, _, _) in enumerate(columns):
                    if col_name == pk_name:
                        pk_index = i
                        break
                
                if pk_index is None or pk_index >= len(values):
                    messagebox.showerror("Ошибка", "Не удалось определить значение первичного ключа")
                    return
                
                pk_value = values[pk_index]
            
            if pk_value is None:
                messagebox.showerror("Ошибка", f"Не удалось определить значение первичного ключа '{pk_name}'. Убедитесь, что первичный ключ присутствует в результатах запроса.")
                return
            
            # Загружаем полную запись из базы данных по первичному ключу
            self.cursor.execute(f'SELECT * FROM "{actual_table}" WHERE "{pk_name}" = %s', (pk_value,))
            full_record = self.cursor.fetchone()
            
            if not full_record:
                messagebox.showerror("Ошибка", f"Запись с {pk_name} = {pk_value} не найдена в базе данных")
                return
            
            # Преобразуем запись в словарь для удобства
            full_record_dict = {}
            for i, (col_name, _, _, _) in enumerate(columns):
                if i < len(full_record):
                    full_record_dict[col_name] = full_record[i]
            
            # Создаем диалоговое окно для редактирования
            dialog = tk.Toplevel(self.root)
            dialog.title(f"Редактировать запись в {actual_table}")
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
                col_display_name = self.get_column_display_name(col_name, actual_table)
                ttk.Label(scrollable_frame, text=f"{col_display_name} ({data_type}):").grid(row=row, column=0, sticky="w", padx=5, pady=2)
                entry = ttk.Entry(scrollable_frame, width=40)
                # Используем полную запись из БД вместо значений из Treeview
                if col_name in full_record_dict:
                    value = full_record_dict[col_name]
                    entry.insert(0, str(value) if value is not None else "")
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
                    query = f'UPDATE "{actual_table}" SET {set_clause} WHERE "{pk_name}" = %s'
                    
                    self.cursor.execute(query, params)
                    self.conn.commit()
                    
                    messagebox.showinfo("Успех", "Запись успешно обновлена")
                    dialog.destroy()
                    # Обновляем отображение в зависимости от источника данных
                    if self.data_source == 'table' and self.current_table:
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
                        # Если данные из SQL запроса, просто обновляем подключение
                        self.connect_to_db()
                    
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
            # Определяем реальную таблицу для удаления
            # Если данные пришли из SQL запроса, используем таблицу из SQL запроса
            actual_table = table_name
            if self.data_source == 'sql':
                if self.sql_table_name:
                    actual_table = self.sql_table_name
                else:
                    # Пытаемся определить таблицу по первичному ключу в результатах
                    if self.sql_column_names:
                        known_tables = {
                            'customer_id': 'Customers',
                            'workshop_id': 'Workshops',
                            'product_id': 'Products',
                            'lot_id': 'ProductionLot',
                            'shipment_id': 'Shipments'
                        }
                        
                        for pk_col, table_name_val in known_tables.items():
                            if pk_col in self.sql_column_names:
                                actual_table = table_name_val
                                self.sql_table_name = table_name_val  # Сохраняем для будущего использования
                                break
                        
                        if actual_table == table_name and actual_table not in ['Customers', 'Workshops', 'Products', 'ProductionLot', 'Shipments']:
                            messagebox.showerror("Ошибка", "Невозможно определить таблицу для удаления. Убедитесь, что в результатах запроса присутствует первичный ключ одной из таблиц.")
                            return
            
            item = selection[0]
            values = self.tree.item(item, 'values')
            
            # Получаем первичный ключ
            pk_name = self.get_primary_key(actual_table)
            if not pk_name:
                messagebox.showerror("Ошибка", "Не удалось определить первичный ключ таблицы")
                return
            
            # Определяем значение первичного ключа
            pk_value = None
            if self.data_source == 'sql':
                # Если данные из SQL запроса, ищем первичный ключ в результатах
                # Используем сохраненные имена колонок
                column_names = self.sql_column_names if self.sql_column_names else []
                # Если у нас есть маппинг, используем его
                if self.column_mapping:
                    # Ищем первичный ключ в маппинге
                    for safe_name, original_name in self.column_mapping.items():
                        if original_name == pk_name:
                            # Находим индекс в safe_columns
                            safe_columns = list(self.column_mapping.keys())
                            if safe_name in safe_columns:
                                pk_index = safe_columns.index(safe_name)
                                if pk_index < len(values):
                                    pk_value = values[pk_index]
                                    break
                # Если не нашли через маппинг, ищем напрямую в column_names
                if pk_value is None and pk_name in column_names:
                    pk_index = column_names.index(pk_name)
                    if pk_index < len(values):
                        pk_value = values[pk_index]
            else:
                # Если данные из обычного просмотра таблицы, используем стандартную логику
                self.cursor.execute("""
                    SELECT column_name
                    FROM information_schema.columns 
                    WHERE table_name = %s
                    ORDER BY ordinal_position
                """, (actual_table,))
                column_names = [col[0] for col in self.cursor.fetchall()]
                
                # Находим индекс первичного ключа
                pk_index = column_names.index(pk_name) if pk_name in column_names else 0
                
                if pk_index >= len(values):
                    messagebox.showerror("Ошибка", "Не удалось определить значение первичного ключа")
                    return
                
                pk_value = values[pk_index]
            
            if pk_value is None:
                messagebox.showerror("Ошибка", f"Не удалось определить значение первичного ключа '{pk_name}'. Убедитесь, что первичный ключ присутствует в результатах запроса.")
                return
            
            # Проверяем наличие связанных записей перед удалением
            referencing_tables = self.check_referencing_tables(actual_table, pk_name, pk_value)
            
            if referencing_tables:
                # Формируем понятное сообщение о связанных записях
                table_display_names = {
                    "Customers": "Клиенты",
                    "Workshops": "Цеха",
                    "Products": "Изделия",
                    "ProductionLot": "Производственные партии",
                    "Shipments": "Отпуск изделий"
                }
                current_table_display = table_display_names.get(actual_table, actual_table)
                
                message = f"Запись из таблицы '{current_table_display}' (ID: {pk_value}) используется в других таблицах:\n\n"
                total_refs = 0
                for ref_table, ref_column, count in referencing_tables:
                    ref_display = table_display_names.get(ref_table, ref_table)
                    message += f"  • {ref_display}: {count} записей\n"
                    total_refs += count
                
                message += f"\nВсего будет удалено: {total_refs} связанных записей + 1 основная запись.\n\n"
                message += "Выполнить каскадное удаление (удалить эту запись и все связанные с ней)?"
                
                # Спрашиваем пользователя о каскадном удалении
                if messagebox.askyesno("Каскадное удаление", message):
                    # Выполняем каскадное удаление
                    try:
                        self.cascade_delete(actual_table, pk_name, pk_value, referencing_tables)
                        messagebox.showinfo("Успех", f"Запись и все связанные записи ({total_refs} шт.) успешно удалены")
                        # Обновляем отображение в зависимости от источника данных
                        if self.data_source == 'table' and self.current_table:
                            display_name = table_display_names.get(self.current_table, self.current_table)
                            self.show_table(self.current_table, display_name)
                        else:
                            # Если данные из SQL запроса, просто обновляем подключение
                            self.connect_to_db()
                    except Exception as e:
                        messagebox.showerror("Ошибка", f"Ошибка при каскадном удалении: {e}")
                # Если пользователь отказался, просто выходим
                return
            
            # Подтверждение удаления
            table_display_names = {
                "Customers": "Клиенты",
                "Workshops": "Цеха",
                "Products": "Изделия",
                "ProductionLot": "Производственные партии",
                "Shipments": "Отпуск изделий"
            }
            current_table_display = table_display_names.get(actual_table, actual_table)
            
            if messagebox.askyesno("Подтверждение", f"Вы уверены, что хотите удалить запись из таблицы '{current_table_display}' с {pk_name} = {pk_value}?"):
                query = f'DELETE FROM "{actual_table}" WHERE "{pk_name}" = %s'
                self.cursor.execute(query, (pk_value,))
                self.conn.commit()
                
                messagebox.showinfo("Успех", "Запись успешно удалена")
                # Обновляем отображение в зависимости от источника данных
                if self.data_source == 'table' and self.current_table:
                    display_name = table_display_names.get(self.current_table, self.current_table)
                    self.show_table(self.current_table, display_name)
                else:
                    # Если данные из SQL запроса, просто обновляем подключение
                    self.connect_to_db()
                
        except psycopg2_errors.ForeignKeyViolation as e:
            # Обработка ошибок внешних ключей
            error_msg = str(e)
            table_display_names = {
                "Customers": "Клиенты",
                "Workshops": "Цеха",
                "Products": "Изделия",
                "ProductionLot": "Производственные партии",
                "Shipments": "Отпуск изделий"
            }
            current_table_display = table_display_names.get(actual_table, actual_table)
            
            # Пытаемся извлечь информацию из сообщения об ошибке
            if "is still referenced from table" in error_msg:
                # Извлекаем имя таблицы из сообщения об ошибке
                match = re.search(r'referenced from table "(\w+)"', error_msg)
                if match:
                    ref_table = match.group(1)
                    ref_table_display = table_display_names.get(ref_table, ref_table)
                    message = f"Невозможно удалить запись из таблицы '{current_table_display}'.\n\n"
                    message += f"Эта запись используется в таблице '{ref_table_display}'.\n"
                    message += "Сначала удалите связанные записи, а затем попробуйте снова."
                else:
                    message = f"Невозможно удалить запись из таблицы '{current_table_display}'.\n\n"
                    message += "Эта запись используется в других таблицах.\n"
                    message += "Сначала удалите связанные записи, а затем попробуйте снова."
            else:
                message = f"Невозможно удалить запись из таблицы '{current_table_display}'.\n\n"
                message += "Эта запись используется в других таблицах.\n"
                message += "Сначала удалите связанные записи, а затем попробуйте снова."
            
            messagebox.showerror("Невозможно удалить запись", message)
        except Exception as e:
            error_msg = str(e)
            # Проверяем, не является ли это ошибкой внешнего ключа (на случай другого формата)
            if "foreign key" in error_msg.lower() or "violates foreign key constraint" in error_msg.lower():
                table_display_names = {
                    "Customers": "Клиенты",
                    "Workshops": "Цеха",
                    "Products": "Изделия",
                    "ProductionLot": "Производственные партии",
                    "Shipments": "Отпуск изделий"
                }
                current_table_display = table_display_names.get(actual_table, actual_table)
                message = f"Невозможно удалить запись из таблицы '{current_table_display}'.\n\n"
                message += "Эта запись используется в других таблицах.\n"
                message += "Сначала удалите связанные записи, а затем попробуйте снова."
                messagebox.showerror("Невозможно удалить запись", message)
            else:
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