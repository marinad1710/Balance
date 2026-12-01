"""Анализ расходов за период. Диаграмма рисуется самим Tkinter."""
import calendar
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox
import database
from logic import parse_date, format_money

COLORS = ['#6889ad', '#a2b7ce', '#ccd8e5', '#779c92', '#c4aa85', '#a58cab']


def create_analytics_tab(tabs, db_path, user_id):
    tab = ttk.Frame(tabs, padding=16)
    tabs.add(tab, text='Аналитика')
    today = date.today()
    last_day = calendar.monthrange(today.year, today.month)[1]
    start = tk.StringVar(value=today.replace(day=1).strftime('%d.%m.%Y'))
    end = tk.StringVar(value=today.replace(day=last_day).strftime('%d.%m.%Y'))
    form = ttk.LabelFrame(tab, text='Анализ расходов', padding=12)
    form.pack(fill='x')
    for i, (label, variable) in enumerate([('Начало периода', start), ('Конец периода', end)]):
        ttk.Label(form, text=label).grid(row=0, column=i, padx=8, sticky='w')
        ttk.Entry(form, textvariable=variable, width=18).grid(row=1, column=i, padx=8)
    total_text = tk.StringVar()
    top_text = tk.StringVar()
    ttk.Label(tab, textvariable=total_text, style='Total.TLabel').pack(anchor='w', pady=16)
    body = ttk.Frame(tab)
    body.pack(fill='both', expand=True)
    canvas = tk.Canvas(body, width=300, height=300, background='white', highlightthickness=0)
    canvas.pack(side='left', anchor='n')
    table = ttk.Treeview(body, columns=('name', 'sum', 'share'), show='headings')
    for key, label, width in [('name', 'Категория', 180), ('sum', 'Сумма', 140), ('share', 'Доля', 80)]:
        table.heading(key, text=label)
        table.column(key, width=width)
    scroll = ttk.Scrollbar(body, orient='vertical', command=table.yview)
    table.configure(yscrollcommand=scroll.set)
    scroll.pack(side='right', fill='y')
    table.pack(side='left', fill='both', expand=True, padx=12)
    ttk.Label(tab, textvariable=top_text, wraplength=850).pack(anchor='w', pady=12)

    def refresh(show_error=False):
        try:
            first = parse_date(start.get(), allow_future=True)
            last = parse_date(end.get(), allow_future=True)
            if first > last:
                raise ValueError('Начало периода не может быть позже конца.')
        except ValueError as error:
            if show_error:
                messagebox.showerror('Период', str(error), parent=tab)
            return
        rows = database.get_analytics(first, last, db_path, user_id=user_id)
        total = sum(amount for name, amount in rows)
        total_text.set('Всего за период: ' + format_money(total))
        canvas.delete('all')
        for item in table.get_children():
            table.delete(item)
        if total == 0:
            top_text.set('Нет расходов за выбранный период')
            return
        angle = 90
        for i, (name, amount) in enumerate(rows):
            share = amount / total * 100
            extent = amount / total * 360
            color = COLORS[i % len(COLORS)]
            if extent >= 360:
                canvas.create_oval(20, 20, 280, 280, fill=color, outline='')
            else:
                canvas.create_arc(20, 20, 280, 280, start=angle, extent=-extent, fill=color, outline='white')
            angle -= extent
            tag = 'color' + str(i)
            table.tag_configure(tag, background=color)
            table.insert('', 'end', values=(name, format_money(amount), f'{share:.1f} %'.replace('.', ',')), tags=(tag,))
        canvas.create_oval(94, 94, 206, 206, fill='white', outline='white')
        top_text.set('Больше всего потрачено: ' + rows[0][0] + ' — ' + format_money(rows[0][1]))

    ttk.Button(form, text='Показать', command=lambda: refresh(True)).grid(row=1, column=2, padx=8)
    refresh()
    return refresh
