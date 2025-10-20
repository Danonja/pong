import sys
import random
import sqlite3
import hashlib
import re

from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QMessageBox, QComboBox,
    QLineEdit, QDialog, QDialogButtonBox, QGridLayout
)
from PyQt5.QtCore import Qt, QTimer, QRect
from PyQt5.QtGui import QPainter, QColor, QFont


# ==================== БАЗА ДАННЫХ ====================
def init_db():
    """Инициализация базы данных для хранения пользователей и статистики"""
    conn = sqlite3.connect('pong_users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  password TEXT NOT NULL,
                  games_played INTEGER DEFAULT 0,
                  wins INTEGER DEFAULT 0)''')
    conn.commit()
    conn.close()


init_db()


# ==================== КАПЧА ====================
class CaptchaDialog(QDialog):
    """Диалог капчи для защиты от ботов после неудачных попыток входа"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Проверка безопасности")
        self.setFixedSize(300, 200)
        self.captcha_text = self.generate_captcha()
        self.init_ui()

    def generate_captcha(self):
        """Генерация случайной 4-значной цифровой капчи"""
        return ''.join(random.choices('0123456789', k=4))

    def init_ui(self):
        """Инициализация интерфейса капчи"""
        layout = QVBoxLayout()

        # Метка с инструкцией
        captcha_label = QLabel("Введите код с картинки:")
        captcha_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(captcha_label)

        # Отображение капчи
        self.captcha_display = QLabel(self.captcha_text)
        self.captcha_display.setStyleSheet("""
            QLabel {
                font-size: 32px;
                font-weight: bold;
                color: #333;
                background-color: #f0f0f0;
                padding: 20px;
                border: 2px solid #ccc;
                border-radius: 10px;
            }
        """)
        self.captcha_display.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.captcha_display)

        # Поле ввода капчи
        self.captcha_input = QLineEdit()
        self.captcha_input.setPlaceholderText("Введите код...")
        self.captcha_input.setMaxLength(4)
        layout.addWidget(self.captcha_input)

        # Кнопки OK и Cancel
        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.setLayout(layout)

    def get_captcha_result(self):
        """Проверка введенной капчи"""
        return self.captcha_input.text().strip() == self.captcha_text


# ==================== АВТОРИЗАЦИЯ ====================
class AuthDialog(QDialog):
    """Диалог для входа и регистрации пользователей"""

    def __init__(self, parent=None, mode="login"):
        super().__init__(parent)
        self.mode = mode  # "login" или "register"
        self.setWindowTitle(
            "Вход в систему" if mode == "login" else "Регистрация"
        )
        self.setFixedSize(350, 300)
        self.failed_attempts = 0  # Счетчик неудачных попыток
        self.init_ui()

    def init_ui(self):
        """Инициализация интерфейса авторизации"""
        layout = QVBoxLayout()

        # Заголовок
        title = QLabel(
            "Вход в систему" if self.mode == "login" else "Регистрация"
        )
        title.setStyleSheet("font-size: 20px; font-weight: bold;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Форма с полями ввода
        form_layout = QGridLayout()

        form_layout.addWidget(QLabel("Логин:"), 0, 0)
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Введите логин")
        form_layout.addWidget(self.username_input, 0, 1)

        form_layout.addWidget(QLabel("Пароль:"), 1, 0)
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Введите пароль")
        self.password_input.setEchoMode(QLineEdit.Password)
        form_layout.addWidget(self.password_input, 1, 1)

        # Дополнительное поле для подтверждения пароля при регистрации
        if self.mode == "register":
            form_layout.addWidget(QLabel("Повтор пароля:"), 2, 0)
            self.password_confirm_input = QLineEdit()
            self.password_confirm_input.setPlaceholderText("Повторите пароль")
            self.password_confirm_input.setEchoMode(QLineEdit.Password)
            form_layout.addWidget(self.password_confirm_input, 2, 1)

            # Подсказка о требованиях к паролю
            password_hint = QLabel(
                "Пароль должен содержать:\n- Большие и маленькие буквы\n"
                "- Цифры\n- Минимум 6 символов"
            )
            password_hint.setStyleSheet("color: #666; font-size: 10px;")
            form_layout.addWidget(password_hint, 3, 0, 1, 2)

        layout.addLayout(form_layout)
        layout.addSpacing(20)

        # Кнопки управления
        button_layout = QHBoxLayout()

        # Кнопка переключения между входом и регистрацией
        if self.mode == "login":
            switch_btn = QPushButton("Регистрация")
            switch_btn.clicked.connect(self.switch_to_register)
            button_layout.addWidget(switch_btn)
        else:
            switch_btn = QPushButton("Вход")
            switch_btn.clicked.connect(self.switch_to_login)
            button_layout.addWidget(switch_btn)

        button_layout.addStretch()

        # Кнопки OK и Отмена
        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.try_auth)
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)

        button_layout.addWidget(ok_btn)
        button_layout.addWidget(cancel_btn)

        layout.addLayout(button_layout)

        self.setLayout(layout)

    def switch_to_register(self):
        """Переключение на режим регистрации"""
        self.mode = "register"
        self.close()
        dialog = AuthDialog(self.parent(), "register")
        if dialog.exec_() == QDialog.Accepted:
            self.done(QDialog.Accepted)

    def switch_to_login(self):
        """Переключение на режим входа"""
        self.mode = "login"
        self.close()
        dialog = AuthDialog(self.parent(), "login")
        if dialog.exec_() == QDialog.Accepted:
            self.done(QDialog.Accepted)

    def hash_password(self, password):
        """Хеширование пароля с использованием SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()

    def is_password_strong(self, password):
        """Проверка сложности пароля"""
        if len(password) < 6:
            return False, "Пароль должен быть не менее 6 символов!"

        if not re.search(r'[A-ZА-Я]', password):
            return False, "Пароль должен содержать большую букву!"

        if not re.search(r'[a-zа-я]', password):
            return False, "Пароль должен содержать маленькую букву!"

        if not re.search(r'\d', password):
            return False, "Пароль должен содержать хотя бы одну цифру!"

        return True, "Пароль соответствует требованиям!"

    def try_auth(self):
        """Попытка авторизации или регистрации"""
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()

        if not username or not password:
            QMessageBox.warning(self, "Ошибка", "Заполните все поля!")
            return

        # Проверка подтверждения пароля при регистрации
        if self.mode == "register":
            password_confirm = self.password_confirm_input.text().strip()
            if password != password_confirm:
                QMessageBox.warning(self, "Ошибка", "Пароли не совпадают!")
                return

            # Проверка сложности пароля
            is_strong, message = self.is_password_strong(password)
            if not is_strong:
                QMessageBox.warning(self, "Ошибка", message)
                return

        # Проверка капчи после 3 неудачных попыток
        if self.failed_attempts >= 3:
            captcha_dialog = CaptchaDialog(self)
            if (captcha_dialog.exec_() != QDialog.Accepted or
                    not captcha_dialog.get_captcha_result()):
                QMessageBox.warning(self, "Ошибка", "Неверная капча!")
                self.failed_attempts += 1
                return

        # Работа с базой данных
        conn = sqlite3.connect('pong_users.db')
        c = conn.cursor()

        if self.mode == "login":
            # Поиск пользователя и проверка пароля
            c.execute(
                "SELECT password FROM users WHERE username = ?", (username,)
            )
            result = c.fetchone()
            if result and result[0] == self.hash_password(password):
                self.username = username
                conn.close()
                self.accept()  # Успешный вход
            else:
                self.failed_attempts += 1
                if self.failed_attempts >= 3:
                    QMessageBox.warning(
                        self, "Ошибка", "Неверный логин или пароль! Капча."
                    )
                else:
                    QMessageBox.warning(
                        self, "Ошибка", "Неверный логин или пароль!"
                    )
                conn.close()

        else:  # Регистрация
            try:
                # Добавление нового пользователя
                c.execute(
                    "INSERT INTO users (username, password) VALUES (?, ?)",
                    (username, self.hash_password(password))
                )
                conn.commit()
                self.username = username
                conn.close()
                QMessageBox.information(
                    self, "Успех", "Регистрация прошла успешно!"
                )
                self.accept()
            except sqlite3.IntegrityError:
                QMessageBox.warning(
                    self, "Ошибка", "Пользователь уже существует!"
                )
                conn.close()


# ==================== ГРАФИКА ИГРЫ ====================
class GameWidget(QWidget):
    """Виджет для отрисовки игрового поля"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_game = parent  # Ссылка на основной игровой класс
        self.setFixedSize(800, 550)

    def paintEvent(self, event):
        """Отрисовка всех элементов игры"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Отрисовка черного фона
        painter.fillRect(0, 0, self.width(), self.height(), QColor(0, 0, 0))

        # Отрисовка разделительной линии посередине
        painter.setPen(QColor(255, 255, 255))
        for y in range(0, self.height(), 20):
            painter.drawLine(self.width() // 2, y, self.width() // 2, y + 10)

        # Отрисовка игровых элементов если игра начата
        if self.parent_game.game_started:
            # Левая ракетка (зеленая)
            painter.fillRect(
                20, int(self.parent_game.player1_y),
                self.parent_game.PADDLE_WIDTH,
                self.parent_game.PADDLE_HEIGHT, QColor(0, 255, 0)
            )

            # Правая ракетка (красная)
            painter.fillRect(
                self.width() - 20 - self.parent_game.PADDLE_WIDTH,
                int(self.parent_game.player2_y),
                self.parent_game.PADDLE_WIDTH,
                self.parent_game.PADDLE_HEIGHT, QColor(255, 0, 0)
            )

            # Мяч (белый)
            painter.setBrush(QColor(255, 255, 255))
            painter.drawEllipse(
                int(self.parent_game.ball_x), int(self.parent_game.ball_y),
                self.parent_game.BALL_SIZE, self.parent_game.BALL_SIZE
            )
        else:
            # Сообщение перед началом игры
            painter.setPen(QColor(255, 255, 255))
            painter.setFont(QFont("Arial", 24, QFont.Bold))
            painter.drawText(
                self.rect(), Qt.AlignCenter, "Нажмите СТАРТ для начала игры!"
            )


# ==================== ОСНОВНАЯ ИГРА ====================
class PongGame(QWidget):
    """Основной класс игры Pong"""

    def __init__(self, difficulty="medium", username=None, game_mode="pvp"):
        super().__init__()
        self.difficulty = difficulty  # Уровень сложности
        self.username = username      # Имя пользователя
        self.game_mode = game_mode    # Режим игры: "pvp" или "ai"

        # Настройка заголовка окна
        mode_title = "Два игрока" if game_mode == "pvp" else "Игрок против AI"
        user_title = f"Пользователь: {username}" if username else "Гость"
        self.setWindowTitle(
            f"Pong Game - {mode_title} ({self.get_difficulty_name()})"
            f" - {user_title}"
        )

        self.setFixedSize(800, 650)

        # ========== ПАРАМЕТРЫ ИГРЫ ==========
        self.WIDTH = 800
        self.HEIGHT = 550
        self.PADDLE_WIDTH = 15    # Ширина ракетки
        self.PADDLE_HEIGHT = 100  # Высота ракетки
        self.BALL_SIZE = 20       # Размер мяча

        # Настройка скорости в зависимости от сложности
        if difficulty == "easy":
            self.BALL_SPEED = 10
            self.PADDLE_SPEED = 10
        elif difficulty == "medium":
            self.BALL_SPEED = 15
            self.PADDLE_SPEED = 15
        elif difficulty == "hard":
            self.BALL_SPEED = 20
            self.PADDLE_SPEED = 20

        # Настройка ИИ в зависимости от сложности
        self.AI_SPEED = 0
        if self.game_mode == "ai":
            if difficulty == "easy":
                self.AI_SPEED = self.PADDLE_SPEED * 0.5   # Медленный ИИ
            elif difficulty == "medium":
                self.AI_SPEED = self.PADDLE_SPEED * 0.75  # Средний ИИ
            elif difficulty == "hard":
                self.AI_SPEED = self.PADDLE_SPEED * 1.0   # Быстрый ИИ

        # ========== ИНИЦИАЛИЗАЦИЯ ПЕРЕМЕННЫХ ==========
        # Позиции ракеток
        self.player1_y = self.HEIGHT // 2 - self.PADDLE_HEIGHT // 2
        self.player2_y = self.HEIGHT // 2 - self.PADDLE_HEIGHT // 2

        # Позиция мяча
        self.ball_x = self.WIDTH // 2 - self.BALL_SIZE // 2
        self.ball_y = self.HEIGHT // 2 - self.BALL_SIZE // 2

        # Направление движения мяча
        self.ball_dx = self.BALL_SPEED
        self.ball_dy = random.choice([-self.BALL_SPEED, self.BALL_SPEED])

        # Счет
        self.score1 = 0
        self.score2 = 0

        # Состояние игры
        self.game_paused = False
        self.game_started = False

        # Таймер для игрового цикла
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_game)
        self.timer.start(30)  # Обновление каждые 30 мс

        # Отслеживание нажатых клавиш
        self.keys_pressed = {
            Qt.Key_W: False,      # Игрок 1: вверх
            Qt.Key_S: False,      # Игрок 1: вниз
            Qt.Key_Up: False,     # Игрок 2: вверх (только в PvP)
            Qt.Key_Down: False    # Игрок 2: вниз (только в PvP)
        }

        self.init_ui()

    def get_difficulty_name(self):
        """Возвращает русское название сложности"""
        names = {
            "easy": "Легкая",
            "medium": "Средняя",
            "hard": "Сложная"
        }
        return names.get(self.difficulty, "Средняя")

    def get_difficulty_color(self):
        """Возвращает цвет для отображения сложности"""
        colors = {
            "easy": "#4CAF50",   # Зеленый
            "medium": "#FF9800",  # Оранжевый
            "hard": "#F44336"    # Красный
        }
        return colors.get(self.difficulty, "#FF9800")

    def init_ui(self):
        """Инициализация пользовательского интерфейса"""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ========== ПАНЕЛЬ ИНФОРМАЦИИ ==========
        info_layout = QHBoxLayout()

        # Счет игрока 1
        self.score_label1 = QLabel("Игрок 1 (WASD): 0")
        self.score_label1.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 16px;
                font-weight: bold;
                background-color: #333;
                padding: 10px;
                border-radius: 5px;
                margin: 5px;
            }
        """)
        self.score_label1.setAlignment(Qt.AlignCenter)

        # Информация о сложности и пользователе
        user_info = f"- Пользователь: {self.username}" if self.username else ""
        difficulty_label = QLabel(
            f"Сложность: {self.get_difficulty_name()}{user_info}"
        )
        difficulty_label.setStyleSheet(f"""
            QLabel {{
                color: white;
                font-size: 16px;
                font-weight: bold;
                background-color: {self.get_difficulty_color()};
                padding: 10px;
                border-radius: 5px;
                margin: 5px;
            }}
        """)
        difficulty_label.setAlignment(Qt.AlignCenter)

        # Счет игрока 2 или AI
        player2_name = "(Компьютер)" if self.game_mode == "ai" else "Игрок 2"
        self.score_label2 = QLabel(f"{player2_name}: 0")
        self.score_label2.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 16px;
                font-weight: bold;
                background-color: #333;
                padding: 10px;
                border-radius: 5px;
                margin: 5px;
            }
        """)
        self.score_label2.setAlignment(Qt.AlignCenter)

        info_layout.addWidget(self.score_label1)
        info_layout.addWidget(difficulty_label)
        info_layout.addWidget(self.score_label2)

        # Равномерное распределение пространства
        info_layout.setStretchFactor(self.score_label1, 1)
        info_layout.setStretchFactor(difficulty_label, 1)
        info_layout.setStretchFactor(self.score_label2, 1)

        main_layout.addLayout(info_layout)

        # ========== ИГРОВОЕ ПОЛЕ ==========
        self.game_widget = GameWidget(self)
        main_layout.addWidget(self.game_widget)

        # ========== ПАНЕЛЬ УПРАВЛЕНИЯ ==========
        self.button_frame = QWidget()
        self.button_frame.setStyleSheet("""
            QWidget {
                background-color: rgba(51, 51, 51, 200);
                border-top: 2px solid #666;
            }
        """)

        button_layout = QHBoxLayout()

        # Кнопка Старт
        self.start_button = QPushButton("Старт")
        self.start_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50; color: white; font-size: 16px;
                padding: 10px 20px; border: none; border-radius: 5px;
                margin: 5px;
            }
            QPushButton:hover { background-color: #45a049; }
            QPushButton:disabled { background-color: #2d5a2f; color: #ccc; }
        """)
        self.start_button.clicked.connect(self.start_game)

        # Кнопка Пауза
        self.pause_button = QPushButton("Пауза")
        self.pause_button.setStyleSheet("""
            QPushButton {
                background-color: #ff9800; color: white; font-size: 16px;
                padding: 10px 20px; border: none; border-radius: 5px;
                margin: 5px;
            }
            QPushButton:hover { background-color: #e68900; }
            QPushButton:disabled { background-color: #7d5a2d; color: #ccc; }
        """)
        self.pause_button.clicked.connect(self.toggle_pause)
        self.pause_button.setEnabled(False)

        # Кнопка Меню
        self.menu_button = QPushButton("Меню")
        self.menu_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3; color: white; font-size: 16px;
                padding: 10px 20px; border: none; border-radius: 5px;
                margin: 5px;
            }
            QPushButton:hover { background-color: #0b7dda; }
        """)
        self.menu_button.clicked.connect(self.return_to_menu)

        button_layout.addWidget(self.start_button)
        button_layout.addWidget(self.pause_button)
        button_layout.addWidget(self.menu_button)

        self.button_frame.setLayout(button_layout)
        main_layout.addWidget(self.button_frame)

        self.setFocusPolicy(Qt.StrongFocus)
        self.setLayout(main_layout)
        self.update_button_visibility()

    def update_button_visibility(self):
        """Обновление видимости кнопок в зависимости от состояния игры"""
        if self.game_started and not self.game_paused:
            # Прозрачная панель во время игры
            self.button_frame.setStyleSheet("""
                QWidget {
                    background-color: rgba(51, 51, 51, 100);
                    border-top: 2px solid #666;
                }
            """)
        else:
            # Непрозрачная панель в меню или на паузе
            self.button_frame.setStyleSheet("""
                QWidget {
                    background-color: rgba(51, 51, 51, 200);
                    border-top: 2px solid #666;
                }
            """)

    def keyPressEvent(self, event):
        """Обработка нажатия клавиш"""
        key = event.key()
        if key in self.keys_pressed:
            self.keys_pressed[key] = True
        if key == Qt.Key_Space:
            self.toggle_pause()  # Пауза на пробел

    def keyReleaseEvent(self, event):
        """Обработка отпускания клавиш"""
        key = event.key()
        if key in self.keys_pressed:
            self.keys_pressed[key] = False

    def move_ai_paddle(self):
        """Управление ракеткой компьютера (ИИ)"""
        paddle_center = self.player2_y + self.PADDLE_HEIGHT / 2
        ball_center = self.ball_y + self.BALL_SIZE / 2

        # Двигаем ракетку только когда мяч летит в сторону ИИ
        if self.ball_dx > 0:
            if (paddle_center < ball_center and
                    self.player2_y < self.HEIGHT - self.PADDLE_HEIGHT):
                self.player2_y += self.AI_SPEED  # Вниз
            elif paddle_center > ball_center and self.player2_y > 0:
                self.player2_y -= self.AI_SPEED  # Вверх

    def handle_movement(self):
        """Обработка движения ракеток игроков"""
        if not self.game_started or self.game_paused:
            return

        # Управление игрока 1 (WASD)
        if self.keys_pressed[Qt.Key_W] and self.player1_y > 0:
            self.player1_y -= self.PADDLE_SPEED  # Вверх
        if (self.keys_pressed[Qt.Key_S] and
                self.player1_y < self.HEIGHT - self.PADDLE_HEIGHT):
            self.player1_y += self.PADDLE_SPEED  # Вниз

        # Управление игрока 2 (стрелки) только в режиме PvP
        if self.game_mode == "pvp":
            if self.keys_pressed[Qt.Key_Up] and self.player2_y > 0:
                self.player2_y -= self.PADDLE_SPEED  # Вверх
            if (self.keys_pressed[Qt.Key_Down] and
                    self.player2_y < self.HEIGHT - self.PADDLE_HEIGHT):
                self.player2_y += self.PADDLE_SPEED  # Вниз

    def start_game(self):
        """Начало игры"""
        self.game_started = True
        self.game_paused = False
        self.reset_ball()
        self.start_button.setEnabled(False)
        self.pause_button.setEnabled(True)
        self.pause_button.setText("Пауза")
        self.setFocus()  # Возвращаем фокус на игровое поле
        self.update_button_visibility()

    def toggle_pause(self):
        """Включение/выключение паузы"""
        if self.game_started:
            self.game_paused = not self.game_paused
            self.pause_button.setText(
                "Продолжить" if self.game_paused else "Пауза"
            )
            self.update_button_visibility()
            if not self.game_paused:
                self.setFocus()  # Возвращаем фокус после паузы

    def return_to_menu(self):
        """Возврат в главное меню"""
        self.timer.stop()
        self.close()
        if hasattr(self, 'menu_window'):
            self.menu_window.show()

    def reset_ball(self):
        """Сброс мяча в центр поля"""
        self.ball_x = self.WIDTH // 2 - self.BALL_SIZE // 2
        self.ball_y = self.HEIGHT // 2 - self.BALL_SIZE // 2
        # Случайное направление движения
        self.ball_dx = random.choice([-self.BALL_SPEED, self.BALL_SPEED])
        self.ball_dy = random.choice([-self.BALL_SPEED, self.BALL_SPEED])

    def check_collision(self, paddle_x, paddle_y):
        """Проверка столкновения мяча с ракеткой"""
        ball_x_int = int(self.ball_x)
        ball_y_int = int(self.ball_y)
        paddle_y_int = int(paddle_y)

        # Создание прямоугольников для проверки пересечения
        ball_rect = QRect(ball_x_int, ball_y_int,
                          self.BALL_SIZE, self.BALL_SIZE)
        paddle_rect = QRect(paddle_x, paddle_y_int,
                            self.PADDLE_WIDTH, self.PADDLE_HEIGHT)

        return ball_rect.intersects(paddle_rect)

    def update_game(self):
        """Основной игровой цикл - вызывается таймером"""
        if not self.game_started or self.game_paused:
            return

        # Обработка движения игроков
        self.handle_movement()

        # Движение ИИ если включен режим против компьютера
        if self.game_mode == "ai":
            self.move_ai_paddle()

        # Движение мяча
        self.ball_x += self.ball_dx
        self.ball_y += self.ball_dy

        # Отскок от верхней и нижней границ
        if self.ball_y <= 0:
            self.ball_y = 0
            self.ball_dy = abs(self.ball_dy)  # Меняем направление по Y
        elif self.ball_y >= self.HEIGHT - self.BALL_SIZE:
            self.ball_y = self.HEIGHT - self.BALL_SIZE
            self.ball_dy = -abs(self.ball_dy)  # Меняем направление по Y

        # Столкновение с левой ракеткой (игрок 1)
        if self.check_collision(20, self.player1_y):
            self.ball_x = 20 + self.PADDLE_WIDTH
            self.ball_dx = abs(self.ball_dx)  # Мяч летит вправо

            # Расчет угла отскока в зависимости от места удара по ракетке
            hit_y = (self.ball_y + self.BALL_SIZE/2) - self.player1_y
            normalized = (hit_y / self.PADDLE_HEIGHT) * 2 - 1
            self.ball_dy = normalized * self.BALL_SPEED

        # Столкновение с правой ракеткой (игрок 2 или AI)
        if self.check_collision(self.WIDTH - 20 - self.PADDLE_WIDTH,
                                self.player2_y):
            self.ball_x = (self.WIDTH - 20 - self.PADDLE_WIDTH -
                           self.BALL_SIZE)
            self.ball_dx = -abs(self.ball_dx)  # Мяч летит влево

            # Расчет угла отскока
            hit_y = (self.ball_y + self.BALL_SIZE/2) - self.player2_y
            normalized = (hit_y / self.PADDLE_HEIGHT) * 2 - 1
            self.ball_dy = normalized * self.BALL_SPEED

        # Проверка забития гола
        if self.ball_x < 0:
            self.score2 += 1  # Гол игроку 2/AI
            self.reset_ball()
        elif self.ball_x > self.WIDTH:
            self.score1 += 1  # Гол игроку 1
            self.reset_ball()

        # Обновление счета на экране
        player2_name = "AI" if self.game_mode == "ai" else "Игрок 2"
        self.score_label1.setText(f"Игрок 1 (WASD): {self.score1}")
        self.score_label2.setText(f"{player2_name}: {self.score2}")

        # Проверка победы (до 5 очков)
        if self.score1 >= 5 or self.score2 >= 5:
            winner = ("Игрок 1" if self.score1 >= 5 else
                      ("AI" if self.game_mode == "ai" else "Игрок 2"))

            # Обновление статистики если пользователь авторизован
            if self.username:
                self.update_user_stats(winner)

            # Показ сообщения о победе
            QMessageBox.information(
                self, "Победа!",
                f"{winner} выиграл!\n\nСчет: {self.score1} - {self.score2}\n"
                f"Сложность: {self.get_difficulty_name()}"
            )

            # Сброс игры
            self.score1 = 0
            self.score2 = 0
            self.game_started = False
            self.start_button.setEnabled(True)
            self.pause_button.setEnabled(False)
            self.reset_ball()
            self.update_button_visibility()

        # Обновление графики
        self.game_widget.update()

    def update_user_stats(self, winner):
        """Обновление статистики пользователя в базе данных"""
        conn = sqlite3.connect('pong_users.db')
        c = conn.cursor()

        # Увеличиваем счетчик сыгранных игр
        c.execute(
            "UPDATE users SET games_played = games_played + 1 "
            "WHERE username = ?", (self.username,)
        )

        # Увеличиваем счетчик побед если игрок 1 выиграл
        if winner == "Игрок 1":
            c.execute(
                "UPDATE users SET wins = wins + 1 WHERE username = ?",
                (self.username,)
            )

        conn.commit()
        conn.close()


# ==================== ГЛАВНОЕ МЕНЮ ====================
class MainMenu(QWidget):
    """Главное меню игры"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pong - Главное меню")
        self.setFixedSize(500, 700)
        self.setStyleSheet("background-color: #1a1a1a;")
        self.current_user = None  # Текущий пользователь
        self.game_mode = "pvp"    # Режим игры по умолчанию
        self.init_ui()

    def init_ui(self):
        """Инициализация интерфейса главного меню"""
        layout = QVBoxLayout()

        # ========== ЗАГОЛОВОК ==========
        title = QLabel("PONG")
        title.setStyleSheet(
            "color: #ffffff; font-size: 72px; font-weight: bold;"
        )
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Классическая аркада")
        subtitle.setStyleSheet("color: #cccccc; font-size: 24px;")
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)

        layout.addSpacing(20)

        # ========== ИНФОРМАЦИЯ О ПОЛЬЗОВАТЕЛЕ ==========
        self.user_info = QLabel("Гость")
        self.user_info.setStyleSheet("""
            color: #ffffff; font-size: 16px; background-color: #333;
            padding: 10px; border-radius: 5px;
        """)
        self.user_info.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.user_info)

        # ========== КНОПКИ АВТОРИЗАЦИИ ==========
        auth_layout = QHBoxLayout()

        login_btn = QPushButton("Войти")
        login_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3; color: white; font-size: 16px;
                padding: 10px; border: none; border-radius: 5px; margin: 5px;
            }
            QPushButton:hover { background-color: #0b7dda; }
        """)
        login_btn.clicked.connect(self.login)

        register_btn = QPushButton("Регистрация")
        register_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50; color: white; font-size: 16px;
                padding: 10px; border: none; border-radius: 5px; margin: 5px;
            }
            QPushButton:hover { background-color: #45a049; }
        """)
        register_btn.clicked.connect(self.register)

        logout_btn = QPushButton("Выйти")
        logout_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336; color: white; font-size: 16px;
                padding: 10px; border: none; border-radius: 5px; margin: 5px;
            }
            QPushButton:hover { background-color: #da190b; }
        """)
        logout_btn.clicked.connect(self.logout)

        auth_layout.addWidget(login_btn)
        auth_layout.addWidget(register_btn)
        auth_layout.addWidget(logout_btn)
        layout.addLayout(auth_layout)

        layout.addSpacing(15)

        # ========== ВЫБОР РЕЖИМА ИГРЫ ==========
        mode_label = QLabel("Выберите режим игры:")
        mode_label.setStyleSheet(
            "color: #ffffff; font-size: 20px; font-weight: bold;"
        )
        mode_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(mode_label)

        mode_layout = QHBoxLayout()
        self.pvp_button = QPushButton("Игрок vs Игрок")
        self.ai_button = QPushButton("Игрок vs AI")

        # Делаем кнопки переключаемыми
        self.pvp_button.setCheckable(True)
        self.ai_button.setCheckable(True)

        mode_button_style = """
            QPushButton {{
                background-color: #555; color: white; font-size: 16px;
                padding: 10px; border: 2px solid #666; border-radius: 5px;
                margin: 5px;
            }}
            QPushButton:hover {{ background-color: #666; }}
            QPushButton:checked {{
                background-color: #2196F3; border-color: #0b7dda;
            }}
        """
        self.pvp_button.setStyleSheet(mode_button_style)
        self.ai_button.setStyleSheet(mode_button_style)

        self.pvp_button.clicked.connect(lambda: self.select_mode("pvp"))
        self.ai_button.clicked.connect(lambda: self.select_mode("ai"))

        mode_layout.addWidget(self.pvp_button)
        mode_layout.addWidget(self.ai_button)
        layout.addLayout(mode_layout)

        # Установка режима по умолчанию
        self.select_mode("pvp")

        layout.addSpacing(15)

        # ========== ВЫБОР СЛОЖНОСТИ ==========
        difficulty_layout = QVBoxLayout()
        difficulty_label = QLabel("Выберите сложность:")
        difficulty_label.setStyleSheet(
            "color: #ffffff; font-size: 20px; font-weight: bold;"
        )
        difficulty_label.setAlignment(Qt.AlignCenter)
        difficulty_layout.addWidget(difficulty_label)

        self.difficulty_combo = QComboBox()
        self.difficulty_combo.addItem("Легкая", "easy")
        self.difficulty_combo.addItem("Средняя", "medium")
        self.difficulty_combo.addItem("Сложная", "hard")
        self.difficulty_combo.setCurrentIndex(1)  # Средняя по умолчанию

        self.difficulty_combo.setStyleSheet("""
            QComboBox {
                background-color: #333; color: white; font-size: 18px;
                padding: 15px; border: 2px solid #555; border-radius: 8px;
                margin: 10px;
            }
            QComboBox::drop-down { border: none; }
            QComboBox QAbstractItemView {
                background-color: #333; color: white;
                selection-background-color: #555;
            }
        """)

        difficulty_layout.addWidget(self.difficulty_combo)
        layout.addLayout(difficulty_layout)

        # Описание уровней сложности
        description = QLabel(
            "Легкая: мяч медленный, AI медленный\n"
            "Средняя: мяч быстрый, AI сбалансирован\n"
            "Сложная: мяч очень быстрый, AI быстрый"
        )
        description.setStyleSheet("""
            color: #888888; font-size: 14px; background-color: #222;
            padding: 10px; border-radius: 5px;
        """)
        description.setAlignment(Qt.AlignCenter)
        description.setWordWrap(True)
        layout.addWidget(description)

        layout.addSpacing(20)

        # ========== КНОПКИ УПРАВЛЕНИЯ ==========
        start_btn = QPushButton("Играть")
        start_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800; color: white; font-size: 24px;
                padding: 20px; border: none; border-radius: 10px; margin: 10px;
            }
            QPushButton:hover { background-color: #e68900; }
        """)
        start_btn.clicked.connect(self.start_game)
        layout.addWidget(start_btn)

        exit_btn = QPushButton("Выход")
        exit_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336; color: white; font-size: 24px;
                padding: 20px; border: none; border-radius: 10px; margin: 10px;
            }
            QPushButton:hover { background-color: #da190b; }
        """)
        exit_btn.clicked.connect(QApplication.instance().quit)
        layout.addWidget(exit_btn)

        layout.addSpacing(20)

        self.setLayout(layout)
        self.update_user_display()

    def select_mode(self, mode):
        """Выбор режима игры"""
        self.game_mode = mode
        if mode == "pvp":
            self.pvp_button.setChecked(True)
            self.ai_button.setChecked(False)
        else:
            self.pvp_button.setChecked(False)
            self.ai_button.setChecked(True)

    def update_user_display(self):
        """Обновление информации о пользователе"""
        if self.current_user:
            # Получение статистики из базы данных
            conn = sqlite3.connect('pong_users.db')
            c = conn.cursor()
            c.execute(
                "SELECT games_played, wins FROM users WHERE username = ?",
                (self.current_user,)
            )
            result = c.fetchone()
            conn.close()

            if result:
                games_played, wins = result
                self.user_info.setText(
                    f"Пользователь: {self.current_user}\n"
                    f"Игр: {games_played} | Побед: {wins}"
                )
            else:
                self.user_info.setText(f"Пользователь: {self.current_user}")
        else:
            self.user_info.setText("Гость")

    def login(self):
        """Вход пользователя"""
        dialog = AuthDialog(self, "login")
        if dialog.exec_() == QDialog.Accepted:
            self.current_user = dialog.username
            self.update_user_display()
            QMessageBox.information(
                self, "Успех", f"Добро пожаловать, {self.current_user}!"
            )

    def register(self):
        """Регистрация пользователя"""
        dialog = AuthDialog(self, "register")
        if dialog.exec_() == QDialog.Accepted:
            self.current_user = dialog.username
            self.update_user_display()

    def logout(self):
        """Выход пользователя"""
        self.current_user = None
        self.update_user_display()
        QMessageBox.information(self, "Выход", "Вы вышли из системы.")

    def start_game(self):
        """Запуск игры с выбранными параметрами"""
        difficulty = self.difficulty_combo.currentData()
        self.game_window = PongGame(
            difficulty, self.current_user, self.game_mode
        )
        self.game_window.menu_window = self  # Ссылка на меню для возврата
        self.game_window.show()
        self.hide()  # Скрываем меню


# ==================== ЗАПУСК ПРИЛОЖЕНИЯ ====================
def main():
    """Основная функция запуска приложения"""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # Установка стиля Fusion

    menu = MainMenu()
    menu.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
