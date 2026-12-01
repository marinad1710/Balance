"""Вкладка «Справка»: инструкция по работе с приложением."""

import tkinter as tk
from tkinter import ttk


def create_help_tab(tabs):
    # Создаём вкладку и заголовок, как в остальных разделах программы.
    help_tab = ttk.Frame(tabs, padding=16)
    tabs.add(help_tab, text='Справка')

    header = tk.Label(
        help_tab, text='Справка', font=('Arial', 12, 'bold'),
        background='#e4e8ee', anchor='w', padx=12, pady=6
    )
    header.pack(fill='x')

    # Поле с текстом и полоса прокрутки нужны для небольших экранов.
    content = ttk.Frame(help_tab)
    content.pack(fill='both', expand=True)

    help_text = tk.Text(
        content, wrap='word', font=('Arial', 11),
        background='white', foreground='#252a30',
        padx=14, pady=10, relief='flat', borderwidth=0,
        highlightthickness=1, highlightbackground='#d4d9df',
        highlightcolor='#d4d9df', cursor='arrow'
    )
    scrollbar = ttk.Scrollbar(content, orient='vertical', command=help_text.yview)
    help_text.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side='right', fill='y')
    help_text.pack(side='left', fill='both', expand=True)

    # Настраиваем оформление заголовков, списков и блока с советом.
    help_text.tag_configure('title', font=('Arial', 15, 'bold'), spacing3=5)
    help_text.tag_configure('heading', font=('Arial', 12, 'bold'), spacing1=10, spacing3=4)
    help_text.tag_configure('paragraph', spacing3=4)
    help_text.tag_configure('bullet', lmargin1=14, lmargin2=28)
    help_text.tag_configure('tip_title', font=('Arial', 12, 'bold'), background='#e9eef3', spacing1=6, spacing3=3, lmargin1=10, rmargin=10)
    help_text.tag_configure('tip', background='#e9eef3', lmargin1=10, lmargin2=10, rmargin=10, spacing3=6)

    help_text.insert('end', 'Как пользоваться приложением\n', 'title')
    help_text.insert('end', 'Приложение помогает учитывать личные расходы.\n', 'paragraph')

    # Каждая секция состоит из заголовка, описания и списка действий.
    # Чтобы изменить инструкцию, достаточно исправить текст ниже.
    sections = [
        (
            '1. Добавление расхода',
            'Во вкладке «Расходы» заполните поля и нажмите «Добавить расход».',
            [
                'Укажите сумму расхода в рублях.',
                'Выберите категорию.',
                'Проверьте дату в формате ДД.ММ.ГГГГ.',
                'Комментарий можно добавить по желанию.',
                'После сохранения запись появится в истории расходов.'
            ]
        ),
        (
            '2. Просмотр истории расходов',
            'В таблице отображаются дата, категория, сумма и комментарий.',
            [
                'Выберите нужную категорию в списке над таблицей.',
                'Выберите «Все категории», чтобы увидеть все расходы.',
                'Общая сумма по выбранным записям отображается под таблицей.'
            ]
        ),
        (
            '3. Категории',
            'Во вкладке «Категории» можно управлять списком категорий расходов.',
            [
                'Введите название и нажмите «Добавить категорию».',
                'Выберите категорию и нажмите «Переименовать», чтобы изменить её название.',
                'Удаляйте только категории, которые не используются в расходах.'
            ]
        ),
        (
            '4. Редактирование и удаление',
            'Если запись была добавлена с ошибкой, её можно изменить или удалить.',
            [
                'Выберите запись в таблице расходов.',
                'Нажмите «Изменить выбранный», исправьте данные и сохраните изменения.',
                'Для удаления нажмите «Удалить выбранный» и подтвердите действие.',
                'Для отмены редактирования нажмите «Отмена».'
            ]
        ),
        (
            '5. Сообщения и ошибки',
            'Приложение подсказывает, если данные заполнены неверно.',
            [
                'Сумма расхода должна быть больше нуля.',
                'После запятой можно указать не больше двух цифр.',
                'Дата должна существовать и не может быть в будущем.',
                'Название категории не должно быть пустым или повторяться.',
                'Логин должен быть уникальным; пароли при регистрации должны совпадать.'
            ]
        ),
        (
            '6. Учётная запись и сохранение данных',
            'Расходы и категории автоматически сохраняются в базе данных.',
            [
                'Войдите под своим логином: видны только ваши данные.',
                'Кнопка «Выйти» возвращает на экран входа.',
                'При повторном запуске приложения сохранённые записи остаются.',
                'Не удаляйте файл balans.db, если хотите сохранить историю расходов.'
            ]
        )
    ]

    for heading, description, steps in sections:
        help_text.insert('end', heading + '\n', 'heading')
        help_text.insert('end', description + '\n', 'paragraph')
        for step in steps:
            help_text.insert('end', '•  ' + step + '\n', 'bullet')

    help_text.insert('end', '\n')
    help_text.insert('end', 'Совет\n', 'tip_title')
    help_text.insert('end', 'Если приложение показывает предупреждение, проверьте введённые данные и попробуйте выполнить действие ещё раз.\n', 'tip')

    # Пользователь может читать и копировать текст, но не менять инструкцию.
    help_text.configure(state='disabled')
