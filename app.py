import tkinter as tk
from tkinter import ttk, messagebox
from db import DB

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Анализ заказов")
        self.root.geometry("1200x700")
        self.root.minsize(1000, 600)

        self.db = DB()
        self.client_id = None
        self.data = []
        self.highlight = []

        self.create_ui()

        if self.db.connect():
            self.load_clients()
            self.load_orders()
        else:
            messagebox.showerror("Ошибка", "Нет подключения к БД!")

    def create_ui(self):
        m = tk.Frame(self.root)
        m.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Строка 1: фильтр
        t = tk.Frame(m)
        t.pack(fill=tk.X, pady=(0, 10))
        tk.Label(t, text="Выберите заказчика:").pack(side=tk.LEFT, padx=(0, 10))
        self.cb = ttk.Combobox(t, state='readonly', width=30)
        self.cb.pack(side=tk.LEFT, padx=(0, 10))
        tk.Button(t, text="Фильтровать", command=self.filter).pack(side=tk.LEFT, padx=(0, 5))
        tk.Button(t, text="Показать все", command=self.clear).pack(side=tk.LEFT)

        # Сортировка
        rt = tk.Frame(t)
        rt.pack(side=tk.RIGHT)
        tk.Label(rt, text="Выберите поле для сортировки:").pack(anchor=tk.W)
        sf = tk.Frame(rt)
        sf.pack(fill=tk.X, pady=(5, 0))
        self.sf = ttk.Combobox(sf, values=['id_order', 'date_order', 'total_amount', 'client_name'], state='readonly',
                               width=20)
        self.sf.set('date_order')
        self.sf.pack(side=tk.LEFT, padx=(0, 10))
        self.sf.bind('<<ComboboxSelected>>', lambda e: self.load_orders())
        self.so = tk.StringVar(value="DESC")
        tk.Radiobutton(sf, text="По возрастанию", variable=self.so, value="ASC", command=self.load_orders).pack(
            side=tk.LEFT, padx=(0, 10))
        tk.Radiobutton(sf, text="По убыванию", variable=self.so, value="DESC", command=self.load_orders).pack(
            side=tk.LEFT)

        # Поиск
        s = tk.Frame(m)
        s.pack(fill=tk.X, pady=(0, 10))
        tk.Label(s, text="Выберите строку поиска:").pack(side=tk.LEFT, padx=(0, 10))
        self.se = tk.Entry(s, width=40)
        self.se.pack(side=tk.LEFT, padx=(0, 10))
        self.se.bind('<Return>', lambda e: self.search())
        tk.Button(s, text="Найти", command=self.search).pack(side=tk.LEFT)

        # Таблица
        tb = tk.Frame(m)
        tb.pack(fill=tk.BOTH, expand=True)
        sy = tk.Scrollbar(tb)
        sy.pack(side=tk.RIGHT, fill=tk.Y)
        sx = tk.Scrollbar(tb, orient=tk.HORIZONTAL)
        sx.pack(side=tk.BOTTOM, fill=tk.X)
        self.tr = ttk.Treeview(tb, yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.tr.pack(fill=tk.BOTH, expand=True)
        sy.config(command=self.tr.yview)
        sx.config(command=self.tr.xview)

        # Статистика
        b = tk.Frame(self.root, relief=tk.SUNKEN, bd=1)
        b.pack(fill=tk.X, side=tk.BOTTOM)
        st = tk.Frame(b)
        st.pack(side=tk.LEFT, padx=10, pady=5)
        f1 = tk.Frame(st)
        f1.pack(anchor=tk.W)
        tk.Label(f1, text="Всего заказов:", width=15, anchor=tk.W).pack(side=tk.LEFT)
        self.lc = tk.Label(f1, text="0", width=10, anchor=tk.W)
        self.lc.pack(side=tk.LEFT)
        f2 = tk.Frame(st)
        f2.pack(anchor=tk.W, pady=(5, 0))
        tk.Label(f2, text="Общая сумма:", width=15, anchor=tk.W).pack(side=tk.LEFT)
        self.ls = tk.Label(f2, text="0 руб.", anchor=tk.W)
        self.ls.pack(side=tk.LEFT)

    def load_clients(self):
        clients = self.db.get_clients()
        if clients:
            self.cb['values'] = [f"{c['name']} (ID:{c['id_customer']})" for c in clients]

    def load_orders(self):
        try:
            self.data = self.db.get_orders(self.client_id, self.sf.get(), self.so.get())
            self.display()
            self.update_stats()
            self.highlight = []
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не загрузить: {e}")

    def display(self):
        self.tr.delete(*self.tr.get_children())
        if not self.data:
            return

        cols = ['id_order', 'date_order', 'client_name', 'client_phone', 'total_amount']
        heads = ['№ заказа', 'Дата', 'Клиент', 'Телефон', 'Сумма']
        self.tr['columns'] = cols
        self.tr['show'] = 'headings'
        for c, h in zip(cols, heads):
            self.tr.heading(c, text=h)
            self.tr.column(c, width=150 if c == 'client_name' else 100)

        for i, r in enumerate(self.data):
            vals = [
                r['id_order'],
                r['date_order'].strftime('%Y-%m-%d') if r['date_order'] else '',
                r['client_name'] or '',
                r['client_phone'] or '',
                f"{r['total_amount']:,.2f}"
            ]
            itm = self.tr.insert('', 'end', values=vals)
            if i in self.highlight:
                self.tr.tag_configure('hl', background='lightyellow')
                self.tr.item(itm, tags=('hl',))

    def update_stats(self):
        r = self.db.get_summary(self.client_id)
        self.lc.config(text=str(r['cnt']))
        self.ls.config(text=f"{float(r['sm']):,.2f} руб.")

    def filter(self):
        s = self.cb.get()
        if not s:
            messagebox.showwarning("Ошибка", "Выберите заказчика!")
            return
        try:
            self.client_id = int(s.split("ID:")[1].split(')')[0])
            self.load_orders()
        except:
            messagebox.showerror("Ошибка", "Не применить фильтр!")

    def clear(self):
        self.client_id = None
        self.cb.set('')
        self.load_orders()

    def search(self):
        t = self.se.get().strip()
        if not t:
            self.highlight = []
            self.load_orders()
            return

        self.highlight = [i for i, r in enumerate(self.data) if
                          t.lower() in str(r['id_order']).lower() or
                          (r['client_name'] and t.lower() in r['client_name'].lower()) or
                          (r['client_phone'] and t.lower() in r['client_phone'].lower())]

        self.display()
        messagebox.showinfo("Результат", f"Найдено: {len(self.highlight)}" if self.highlight else "Ничего не найдено!")