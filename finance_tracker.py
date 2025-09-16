import sys

import mysql.connector
from mysql.connector import Error
import datetime
from PySide6.QtCore import (Qt, QPropertyAnimation, QEasingCurve, QSize, QDate,
                            Property, QTimer, QRectF, QPointF)
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
                               QHeaderView, QDialog, QFormLayout, QDateEdit, QComboBox,
                               QDoubleSpinBox, QMessageBox, QTabWidget, QGraphicsDropShadowEffect,
                               QFrame, QSizePolicy)
from PySide6.QtGui import QColor, QFont, QPainter, QBrush, QPen, QPalette, QIcon
from PySide6.QtCharts import QChart, QChartView, QPieSeries, QPieSlice, QBarSeries, QBarSet, QBarCategoryAxis, QValueAxis


class DatabaseManager:
    def __init__(self, host, user, password, database):
        self.conn = None
        try:
            self.conn = mysql.connector.connect(
                host=host, user=user, password=password, database=database
            )
            if self.conn.is_connected():
                print("Successfully connected to MySQL database")
                self.cursor = self.conn.cursor()
                self.add_default_categories()
        except Error as e:
            print(f"Error connecting to MySQL: {e}")
            exit()

    def add_default_categories(self):
        try:
            self.cursor.execute("SELECT COUNT(*) FROM categories")
            if self.cursor.fetchone()[0] == 0:
                print("Adding default categories...")
                default_expense = [('Food',), ('Transport',), ('Housing',), ('Entertainment',), ('Utilities',), ('Other Expense',)]
                default_income = [('Salary',), ('Bonus',), ('Gift',), ('Other Income',)]
                self.cursor.executemany("INSERT INTO categories (name, type) VALUES (%s, 'Expense')", default_expense)
                self.cursor.executemany("INSERT INTO categories (name, type) VALUES (%s, 'Income')", default_income)
                self.conn.commit()
        except Error as e:
            print(f"Error adding default categories: {e}")

    def execute_query(self, query, params=()):
        try:
            self.cursor.execute(query, params)
            self.conn.commit()
            return True
        except Error as e:
            print(f"Database error: {e}")
            self.conn.rollback()
            return False

    def fetch_query(self, query, params=()):
        try:
            self.cursor.execute(query, params)
            return self.cursor.fetchall()
        except Error as e:
            print(f"Database error: {e}")
            return []

    def add_transaction(self, date, description, category, amount, type):
        return self.execute_query(
            "INSERT INTO transactions (date, description, category, amount, type) VALUES (%s, %s, %s, %s, %s)",
            (date, description, category, amount, type)
        )

    def get_transactions(self, filter_text="", filter_type="All"):
        query = "SELECT id, date, description, category, amount, type FROM transactions"
        conditions = []
        params = []
        if filter_text:
            conditions.append("(description LIKE %s OR category LIKE %s)")
            params.extend([f"%{filter_text}%", f"%{filter_text}%"])
        if filter_type != "All":
            conditions.append("type = %s")
            params.append(filter_type)
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY date DESC"
        return self.fetch_query(query, tuple(params))

    def update_transaction(self, trans_id, date, description, category, amount, type):
        return self.execute_query(
            "UPDATE transactions SET date=%s, description=%s, category=%s, amount=%s, type=%s WHERE id=%s",
            (date, description, category, amount, type, trans_id)
        )

    def delete_transaction(self, trans_id):
        return self.execute_query("DELETE FROM transactions WHERE id=%s", (trans_id,))

    def get_categories(self, type_filter="All"):
        query = "SELECT name, type FROM categories"
        params = []
        if type_filter != "All":
            query += " WHERE type = %s"
            params.append(type_filter)
        query += " ORDER BY name"
        return self.fetch_query(query, params)

    def add_category(self, name, type):
        return self.execute_query("INSERT INTO categories (name, type) VALUES (%s, %s)", (name, type))

    def delete_category(self, name):
        return self.execute_query("DELETE FROM categories WHERE name=%s", (name,))

    def get_budgets(self):
        return self.fetch_query("SELECT category, amount FROM budgets")

    def set_budget(self, category, amount):
        self.cursor.execute("SELECT COUNT(*) FROM budgets WHERE category=%s", (category,))
        if self.cursor.fetchone()[0] > 0:
            return self.execute_query("UPDATE budgets SET amount=%s WHERE category=%s", (amount, category))
        else:
            return self.execute_query("INSERT INTO budgets (category, amount) VALUES (%s, %s)", (category, amount))

    def get_expenses_for_month(self, category, month, year):
        query = "SELECT SUM(amount) FROM transactions WHERE type='Expense' AND category=%s AND YEAR(date) = %s AND MONTH(date) = %s"
        result = self.fetch_query(query, (category, year, month))
        return result[0][0] if result and result[0][0] is not None else 0

    def close(self):
        if self.conn and self.conn.is_connected():
            self.cursor.close()
            self.conn.close()
            print("MySQL connection is closed")


class Style:
    DARK_STYLE = """
        QWidget {
            background-color: #2b2b2b;
            color: #ffffff;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 11pt;
        }
        QMainWindow {
            background-color: #1e1e1e;
        }
        QTabWidget::pane {
            border: 1px solid #444;
            border-radius: 5px;
        }
        QTabBar::tab {
            background: #2b2b2b;
            border: 1px solid #444;
            padding: 10px 20px;
            border-top-left-radius: 5px;
            border-top-right-radius: 5px;
            margin-right: 2px;
        }
        QTabBar::tab:selected {
            background: #3c3c3c;
            border-bottom-color: #3c3c3c;
        }
        QTabBar::tab:!selected {
            margin-top: 2px;
        }
        QPushButton {
            background-color: #555;
            border: 1px solid #666;
            padding: 8px 16px;
            border-radius: 4px;
        }
        QPushButton:hover {
            background-color: #666;
        }
        QPushButton:pressed {
            background-color: #777;
        }
        QPushButton#primary {
            background-color: #007bff;
            color: white;
            border: none;
        }
        QPushButton#primary:hover {
            background-color: #0056b3;
        }
        QTableWidget {
            background-color: #3c3c3c;
            border: 1px solid #555;
            gridline-color: #555;
        }
        QHeaderView::section {
            background-color: #4a4a4a;
            padding: 5px;
            border: 1px solid #555;
        }
        QLineEdit, QDoubleSpinBox, QDateEdit, QComboBox {
            background-color: #444;
            border: 1px solid #666;
            padding: 6px;
            border-radius: 4px;
        }
        QLabel#title {
            font-size: 18pt;
            font-weight: bold;
        }
        QLabel#subtitle {
            font-size: 12pt;
            color: #aaa;
        }
        QFrame#card {
            background-color: #3c3c3c;
            border-radius: 8px;
        }
    """
    LIGHT_STYLE = """
        QWidget {
            background-color: #f0f0f0;
            color: #000000;
            font-family: 'Segoe UI', Arial, sans-serif;
            font-size: 11pt;
        }
        QMainWindow {
            background-color: #e0e0e0;
        }
        QFrame#card {
            background-color: #ffffff;
            border-radius: 8px;
            border: 1px solid #e0e0e0;
        }
        QPushButton#primary {
            background-color: #007bff;
            color: white;
            border: none;
        }
    """

class AnimatedBudgetBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._value = 0
        self.setMinimumHeight(25)
        self.animation = QPropertyAnimation(self, b"value")
        self.animation.setDuration(1000)
        self.animation.setEasingCurve(QEasingCurve.OutCubic)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        bg_brush = QBrush(QColor("#555") if self.palette().color(QPalette.Window).lightness() < 128 else QColor("#e0e0e0"))
        painter.setBrush(bg_brush)
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(self.rect(), 5, 5)
        progress_width = self.width() * self._value
        progress_rect = QRectF(0, 0, progress_width, self.height())
        color = QColor("#007bff")
        if self._value > 0.75: color = QColor("#ffc107")
        if self._value >= 1.0: color = QColor("#dc3545")
        painter.setBrush(QBrush(color))
        painter.drawRoundedRect(progress_rect, 5, 5)

    @Property(float)
    def value(self):
        return self._value

    @value.setter
    def value(self, val):
        self._value = val
        self.update()

    def set_value(self, target_value):
        self.animation.setStartValue(self._value)
        self.animation.setEndValue(min(target_value, 1.0))
        self.animation.start()


class TransactionDialog(QDialog):
    def __init__(self, db, transaction_data=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Add Transaction" if transaction_data is None else "Edit Transaction")
        self.setMinimumWidth(400)
        self.layout = QFormLayout(self)
        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.desc_edit = QLineEdit()
        self.cat_combo = QComboBox()
        self.amount_spin = QDoubleSpinBox()
        self.amount_spin.setRange(0, 9999999.99)
        self.amount_spin.setPrefix("₹ ")
        self.type_combo = QComboBox()
        self.type_combo.addItems(["Expense", "Income"])
        self.layout.addRow("Date:", self.date_edit)
        self.layout.addRow("Description:", self.desc_edit)
        self.layout.addRow("Type:", self.type_combo)
        self.layout.addRow("Category:", self.cat_combo)
        self.layout.addRow("Amount:", self.amount_spin)
        self.button_layout = QHBoxLayout()
        self.save_button = QPushButton("Save")
        self.save_button.setObjectName("primary")
        self.cancel_button = QPushButton("Cancel")
        self.button_layout.addStretch()
        self.button_layout.addWidget(self.save_button)
        self.button_layout.addWidget(self.cancel_button)
        self.layout.addRow(self.button_layout)
        self.type_combo.currentTextChanged.connect(self.update_categories)
        self.save_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)
        self.update_categories(self.type_combo.currentText())
        if transaction_data: self.load_data(transaction_data)

    def update_categories(self, type_text):
        self.cat_combo.clear()
        categories = self.db.get_categories(type_text)
        self.cat_combo.addItems([cat[0] for cat in categories])

    def load_data(self, data):
        date_val = data['date']
        if isinstance(date_val, str):
             self.date_edit.setDate(QDate.fromString(date_val, "yyyy-MM-dd"))
        elif isinstance(date_val, datetime.date):
            self.date_edit.setDate(QDate(date_val.year, date_val.month, date_val.day))

        self.desc_edit.setText(data['description'])
        self.type_combo.setCurrentText(data['type'])
        self.update_categories(data['type'])
        self.cat_combo.setCurrentText(data['category'])
        self.amount_spin.setValue(data['amount'])

    def get_data(self):
        return {
            "date": self.date_edit.date().toString("yyyy-MM-dd"),
            "description": self.desc_edit.text(),
            "category": self.cat_combo.currentText(),
            "amount": self.amount_spin.value(),
            "type": self.type_combo.currentText()
        }

class BudgetDialog(QDialog):
    def __init__(self, db, category, current_budget=0.0, parent=None):
        super().__init__(parent)
        self.db = db
        self.category = category
        self.setWindowTitle(f"Set Budget for {category}")
        layout = QFormLayout(self)
        self.amount_spin = QDoubleSpinBox()
        self.amount_spin.setRange(0, 9999999.99)
        self.amount_spin.setPrefix("₹ ")
        self.amount_spin.setValue(current_budget)
        layout.addRow(f"Budget Amount for {category}:", self.amount_spin)
        self.button_layout = QHBoxLayout()
        self.save_button = QPushButton("Save")
        self.save_button.setObjectName("primary")
        self.cancel_button = QPushButton("Cancel")
        self.button_layout.addStretch()
        self.button_layout.addWidget(self.save_button)
        self.button_layout.addWidget(self.cancel_button)
        layout.addRow(self.button_layout)
        self.save_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)

    def get_budget_amount(self):
        return self.amount_spin.value()

class HomeTab(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20,20,20,20); main_layout.setSpacing(20)
        title = QLabel("Financial Dashboard"); title.setObjectName("title")
        main_layout.addWidget(title)
        summary_layout = QHBoxLayout(); summary_layout.setSpacing(20)
        self.income_card = self.create_summary_card("Total Income", "₹0.00", "#28a745")
        self.expense_card = self.create_summary_card("Total Expenses", "₹0.00", "#dc3545")
        self.balance_card = self.create_summary_card("Net Balance", "₹0.00", "#007bff")
        summary_layout.addWidget(self.income_card)
        summary_layout.addWidget(self.expense_card)
        summary_layout.addWidget(self.balance_card)
        main_layout.addLayout(summary_layout)
        charts_layout = QHBoxLayout(); charts_layout.setSpacing(20)
        self.pie_chart_view = QChartView(); self.pie_chart_view.setRenderHint(QPainter.Antialiasing)
        pie_card = self.create_chart_card("Expense Breakdown", self.pie_chart_view)
        charts_layout.addWidget(pie_card)
        self.bar_chart_view = QChartView(); self.bar_chart_view.setRenderHint(QPainter.Antialiasing)
        bar_card = self.create_chart_card("Monthly Overview", self.bar_chart_view)
        charts_layout.addWidget(bar_card)
        main_layout.addLayout(charts_layout, 1)
        self.update_dashboard()

    def create_summary_card(self, title, value, color):
        card = QFrame(); card.setObjectName("card"); card_layout = QVBoxLayout(card)
        title_label = QLabel(title); title_label.setObjectName("subtitle")
        value_label = QLabel(value); value_label.setStyleSheet(f"font-size: 16pt; font-weight: bold; color: {color};")
        card_layout.addWidget(title_label); card_layout.addWidget(value_label)
        shadow = QGraphicsDropShadowEffect(); shadow.setBlurRadius(15); shadow.setColor(QColor(0,0,0,80)); shadow.setOffset(0, 2)
        card.setGraphicsEffect(shadow)
        return card

    def create_chart_card(self, title, chart_view):
        card = QFrame(); card.setObjectName("card"); layout = QVBoxLayout(card)
        title_label = QLabel(title); title_label.setObjectName("subtitle")
        layout.addWidget(title_label); layout.addWidget(chart_view)
        shadow = QGraphicsDropShadowEffect(); shadow.setBlurRadius(15); shadow.setColor(QColor(0,0,0,80)); shadow.setOffset(0, 2)
        card.setGraphicsEffect(shadow)
        return card

    def update_dashboard(self):
        transactions = self.db.get_transactions()
        total_income = sum(t[4] for t in transactions if t[5] == 'Income')
        total_expense = sum(t[4] for t in transactions if t[5] == 'Expense')
        net_balance = total_income - total_expense
        self.income_card.findChild(QLabel, "").setText(f"₹{total_income:,.2f}")
        self.expense_card.findChild(QLabel, "").setText(f"₹{total_expense:,.2f}")
        self.balance_card.findChild(QLabel, "").setText(f"₹{net_balance:,.2f}")
        self.update_pie_chart()
        self.update_bar_chart()

    def update_pie_chart(self):
        series = QPieSeries()
        expense_by_cat = {}
        transactions = self.db.get_transactions(filter_type="Expense")
        for t in transactions: expense_by_cat[t[3]] = expense_by_cat.get(t[3], 0) + t[4]
        sorted_expenses = sorted(expense_by_cat.items(), key=lambda item: item[1], reverse=True)
        top_5 = sorted_expenses[:5]
        other_amount = sum(item[1] for item in sorted_expenses[5:])
        if not top_5 and not other_amount > 0: series.append("No expenses yet", 1)
        else:
            for cat, amount in top_5: series.append(QPieSlice(f"{cat} (₹{float(amount):,.2f})", float(amount)))
            if other_amount > 0: series.append(f"Other (₹{float(other_amount):,.2f})", float(other_amount))
        chart = QChart(); chart.addSeries(series); chart.setTitle("Expense Distribution")
        chart.setAnimationOptions(QChart.SeriesAnimations); chart.legend().setAlignment(Qt.AlignRight)
        chart.setBackgroundVisible(False); chart.setTitleFont(QFont("Segoe UI", 12))
        self.pie_chart_view.setChart(chart)

    def update_bar_chart(self):
        series = QBarSeries()
        income_set = QBarSet("Income"); expense_set = QBarSet("Expense")
        months_data = {}
        today = datetime.date.today()
        for i in range(6):
            month_date = today - datetime.timedelta(days=i * 30)
            months_data[month_date.strftime("%Y-%m")] = {'Income': 0, 'Expense': 0}
        
        transactions = self.db.get_transactions()
        for t in transactions:
            trans_date = t[1].strftime("%Y-%m")
            if trans_date in months_data:
                months_data[trans_date][t[5]] += t[4]
        
        categories = []
        sorted_months = sorted(months_data.keys())
        for month in sorted_months:
            income_set.append(float(months_data[month]['Income']))
            expense_set.append(float(months_data[month]['Expense']))
            categories.append(datetime.datetime.strptime(month, "%Y-%m").strftime("%b %Y"))

        series.append(income_set); series.append(expense_set)
        chart = QChart(); chart.addSeries(series); chart.setTitle("Last 6 Months Overview")
        chart.setAnimationOptions(QChart.SeriesAnimations)
        axis_x = QBarCategoryAxis(); axis_x.append(categories)
        chart.addAxis(axis_x, Qt.AlignBottom); series.attachAxis(axis_x)
        axis_y = QValueAxis(); axis_y.setLabelFormat("₹%i")
        chart.addAxis(axis_y, Qt.AlignLeft); series.attachAxis(axis_y)
        chart.legend().setVisible(True); chart.legend().setAlignment(Qt.AlignBottom)
        chart.setBackgroundVisible(False); chart.setTitleFont(QFont("Segoe UI", 12))
        self.bar_chart_view.setChart(chart)

class TransactionsTab(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.current_edit_id = None
        layout = QVBoxLayout(self); layout.setContentsMargins(20,20,20,20); layout.setSpacing(15)
        title_layout = QHBoxLayout()
        title = QLabel("Transaction History"); title.setObjectName("title")
        title_layout.addWidget(title); title_layout.addStretch()
        self.search_bar = QLineEdit(); self.search_bar.setPlaceholderText("Search...")
        self.search_bar.textChanged.connect(self.populate_table)
        self.type_filter = QComboBox(); self.type_filter.addItems(["All", "Income", "Expense"])
        self.type_filter.currentTextChanged.connect(self.populate_table)
        self.add_button = QPushButton("Add New Transaction"); self.add_button.setObjectName("primary")
        self.add_button.clicked.connect(self.add_transaction)
        title_layout.addWidget(QLabel("Filter:")); title_layout.addWidget(self.type_filter)
        title_layout.addWidget(self.search_bar); title_layout.addWidget(self.add_button)
        layout.addLayout(title_layout)
        self.table = QTableWidget(); self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["ID", "Date", "Description", "Category", "Amount", "Type"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setColumnHidden(0, True)
        self.table.doubleClicked.connect(self.edit_transaction)
        layout.addWidget(self.table)
        action_layout = QHBoxLayout()
        self.edit_button = QPushButton("Edit"); self.delete_button = QPushButton("Delete")
        action_layout.addStretch(); action_layout.addWidget(self.edit_button); action_layout.addWidget(self.delete_button)
        layout.addLayout(action_layout)
        self.edit_button.clicked.connect(self.edit_transaction)
        self.delete_button.clicked.connect(self.delete_transaction)
        self.populate_table()

    def populate_table(self):
        search_text = self.search_bar.text()
        type_text = self.type_filter.currentText()
        transactions = self.db.get_transactions(search_text, type_text)
        self.table.setRowCount(len(transactions))
        for row, trans in enumerate(transactions):
            self.table.setItem(row, 0, QTableWidgetItem(str(trans[0])))

            self.table.setItem(row, 1, QTableWidgetItem(str(trans[1])))
            self.table.setItem(row, 2, QTableWidgetItem(trans[2]))
            self.table.setItem(row, 3, QTableWidgetItem(trans[3]))
            amount_item = QTableWidgetItem(f"₹{float(trans[4]):.2f}")
            self.table.setItem(row, 4, amount_item)
            type_item = QTableWidgetItem(trans[5])
            if trans[5] == "Income": type_item.setForeground(QColor("#28a745"))
            else: type_item.setForeground(QColor("#dc3545"))
            self.table.setItem(row, 5, type_item)

    def add_transaction(self):
        dialog = TransactionDialog(self.db, parent=self)
        if dialog.exec():
            data = dialog.get_data()
            if self.db.add_transaction(**data):
                self.populate_table()
                self.parent().parent().home_tab.update_dashboard()
                self.parent().parent().budgets_tab.load_budgets()
            else: QMessageBox.warning(self, "Error", "Could not add transaction.")

    def edit_transaction(self):
        selected_row = self.table.currentRow()
        if selected_row < 0: return
        self.current_edit_id = int(self.table.item(selected_row, 0).text())
        transaction_data = {
            "date": self.table.item(selected_row, 1).text(),
            "description": self.table.item(selected_row, 2).text(),
            "category": self.table.item(selected_row, 3).text(),
            "amount": float(self.table.item(selected_row, 4).text().replace("₹", "")),
            "type": self.table.item(selected_row, 5).text(),
        }
        dialog = TransactionDialog(self.db, transaction_data, self)
        if dialog.exec():
            new_data = dialog.get_data()
            if self.db.update_transaction(self.current_edit_id, **new_data):
                self.populate_table()
                self.parent().parent().home_tab.update_dashboard()
                self.parent().parent().budgets_tab.load_budgets()
            else: QMessageBox.warning(self, "Error", "Could not update transaction.")
        self.current_edit_id = None

    def delete_transaction(self):
        selected_row = self.table.currentRow()
        if selected_row < 0: return
        trans_id = int(self.table.item(selected_row, 0).text())
        desc = self.table.item(selected_row, 2).text()
        reply = QMessageBox.question(self, "Confirm", f"Delete '{desc}'?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            if self.db.delete_transaction(trans_id):
                self.populate_table()
                self.parent().parent().home_tab.update_dashboard()
                self.parent().parent().budgets_tab.load_budgets()
            else: QMessageBox.warning(self, "Error", "Could not delete transaction.")

class BudgetsTab(QWidget):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.budget_widgets = {}
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(20, 20, 20, 20)
        self.main_layout.setSpacing(15)
        title = QLabel("Monthly Budgets"); title.setObjectName("title")
        self.main_layout.addWidget(title)
        self.budget_container = QWidget()
        self.container_layout = QVBoxLayout(self.budget_container)
        self.main_layout.addWidget(self.budget_container)
        self.main_layout.addStretch()
        self.load_budgets()

    def load_budgets(self):
        for i in reversed(range(self.container_layout.count())):
            self.container_layout.itemAt(i).widget().setParent(None)
        self.budget_widgets.clear()
        expense_categories = self.db.get_categories("Expense")
        budgets = dict(self.db.get_budgets())
        now = datetime.datetime.now()
        for category_tuple in expense_categories:
            category = category_tuple[0]
            budget_amount = float(budgets.get(category, 0.0))
            card = QFrame(); card.setObjectName("card"); card_layout = QVBoxLayout(card)
            header_layout = QHBoxLayout()
            cat_label = QLabel(f"<b>{category}</b>")
            spent_label = QLabel()
            budget_label = QLabel()
            header_layout.addWidget(cat_label); header_layout.addStretch()
            header_layout.addWidget(spent_label); header_layout.addWidget(budget_label)
            card_layout.addLayout(header_layout)
            progress_bar = AnimatedBudgetBar(); card_layout.addWidget(progress_bar)
            set_button = QPushButton("Set/Edit Budget")
            set_button.clicked.connect(lambda chk, c=category: self.set_budget(c))
            card_layout.addWidget(set_button, 0, Qt.AlignRight)
            self.container_layout.addWidget(card)
            self.budget_widgets[category] = {'spent_label': spent_label, 'budget_label': budget_label, 'progress_bar': progress_bar}
            spent_amount = self.db.get_expenses_for_month(category, now.month, now.year)
            self.update_budget_widget(category, spent_amount, budget_amount)

    def update_budget_widget(self, category, spent, budget):
        widget_dict = self.budget_widgets.get(category)
        if not widget_dict: return
        
        spent_as_float = float(spent)

        widget_dict['spent_label'].setText(f"Spent: ₹{spent_as_float:,.2f} /")
        widget_dict['budget_label'].setText(f"Budget: ₹{budget:,.2f}")
        
        progress = spent_as_float / budget if budget > 0 else 0
        widget_dict['progress_bar'].set_value(progress)

    def set_budget(self, category):
        budgets = dict(self.db.get_budgets())
        current_budget = float(budgets.get(category, 0.0))
        dialog = BudgetDialog(self.db, category, current_budget, self)
        if dialog.exec():
            new_amount = dialog.get_budget_amount()
            if self.db.set_budget(category, new_amount): self.load_budgets()
            else: QMessageBox.warning(self, "Error", "Could not set budget.")

class SettingsTab(QWidget):

    def __init__(self, main_window, db, parent=None):
        super().__init__(parent)
        self.main_window = main_window; self.db = db
        layout = QVBoxLayout(self); layout.setContentsMargins(20,20,20,20); layout.setSpacing(25)
        title = QLabel("Settings"); title.setObjectName("title"); layout.addWidget(title)
        theme_card = QFrame(); theme_card.setObjectName("card"); theme_layout = QVBoxLayout(theme_card)
        theme_layout.addWidget(QLabel("<b>Appearance</b>"))
        self.theme_combo = QComboBox(); self.theme_combo.addItems(["Dark", "Light"])
        self.theme_combo.currentTextChanged.connect(self.main_window.set_theme)
        theme_form = QFormLayout(); theme_form.addRow("Theme:", self.theme_combo)
        theme_layout.addLayout(theme_form); layout.addWidget(theme_card)
        cat_card = QFrame(); cat_card.setObjectName("card"); cat_layout = QVBoxLayout(cat_card)
        cat_layout.addWidget(QLabel("<b>Manage Categories</b>"))
        self.cat_table = QTableWidget(); self.cat_table.setColumnCount(2)
        self.cat_table.setHorizontalHeaderLabels(["Name", "Type"]); self.cat_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        cat_layout.addWidget(self.cat_table)
        cat_action_layout = QHBoxLayout()
        self.new_cat_name = QLineEdit(); self.new_cat_name.setPlaceholderText("New category name...")
        self.new_cat_type = QComboBox(); self.new_cat_type.addItems(["Expense", "Income"])
        self.add_cat_button = QPushButton("Add"); self.delete_cat_button = QPushButton("Delete Selected")
        cat_action_layout.addWidget(self.new_cat_name); cat_action_layout.addWidget(self.new_cat_type)
        cat_action_layout.addWidget(self.add_cat_button); cat_action_layout.addStretch()
        cat_action_layout.addWidget(self.delete_cat_button); cat_layout.addLayout(cat_action_layout)
        layout.addWidget(cat_card)
        self.add_cat_button.clicked.connect(self.add_category)
        self.delete_cat_button.clicked.connect(self.delete_category)
        self.populate_categories(); layout.addStretch()

    def populate_categories(self):
        categories = self.db.get_categories()
        self.cat_table.setRowCount(len(categories))
        for row, cat in enumerate(categories):
            self.cat_table.setItem(row, 0, QTableWidgetItem(cat[0]))
            self.cat_table.setItem(row, 1, QTableWidgetItem(cat[1]))

    def add_category(self):
        name = self.new_cat_name.text().strip()
        type = self.new_cat_type.currentText()
        if not name: return
        if self.db.add_category(name, type):
            self.new_cat_name.clear(); self.populate_categories()
            self.main_window.budgets_tab.load_budgets()
        else: QMessageBox.warning(self, "Error", "Category may already exist.")

    def delete_category(self):
        selected_row = self.cat_table.currentRow()
        if selected_row < 0: return
        name = self.cat_table.item(selected_row, 0).text()
        reply = QMessageBox.question(self, "Confirm", f"Delete '{name}'?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            if self.db.delete_category(name):
                self.populate_categories(); self.main_window.budgets_tab.load_budgets()
            else: QMessageBox.warning(self, "Error", "Could not delete category.")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = DatabaseManager(
            host="localhost",
            user="root",
            password="Root@123",
            database="personal_finance"
        )
        self.setWindowTitle("Personal Finance Tracker"); self.setGeometry(100, 100, 1400, 900)
        self.central_widget = QWidget(); self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        self.tabs = QTabWidget(); self.layout.addWidget(self.tabs)
        self.home_tab = HomeTab(self.db)
        self.transactions_tab = TransactionsTab(self.db)
        self.budgets_tab = BudgetsTab(self.db)
        self.settings_tab = SettingsTab(self, self.db)
        self.tabs.addTab(self.home_tab, "Home")
        self.tabs.addTab(self.transactions_tab, "Transactions")
        self.tabs.addTab(self.budgets_tab, "Budgets")
        self.tabs.addTab(self.settings_tab, "Settings")
        self.tabs.currentChanged.connect(self.tab_changed)
        self.set_theme("Dark")
        self.fade_in_animation()

    def tab_changed(self, index):
        if index == 0: self.home_tab.update_dashboard()
        elif index == 2: self.budgets_tab.load_budgets()

    def set_theme(self, theme):
        style = Style.DARK_STYLE if theme == "Dark" else Style.LIGHT_STYLE
        self.setStyleSheet(style)
        QTimer.singleShot(100, self.home_tab.update_dashboard)

    def fade_in_animation(self):
        self.animation = QPropertyAnimation(self, b"windowOpacity")
        self.animation.setDuration(500); self.animation.setStartValue(0)
        self.animation.setEndValue(1); self.animation.setEasingCurve(QEasingCurve.InOutQuad)
        self.animation.start()

    def closeEvent(self, event):
        self.db.close()
        event.accept()

if __name__ == '__main__':
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    app.exec()

