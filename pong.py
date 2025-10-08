import sys
import random
import sqlite3
import hashlib
import re
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QPushButton, QMessageBox, QComboBox, 
                             QLineEdit, QDialog, QDialogButtonBox, QGridLayout)
from PyQt5.QtCore import Qt, QTimer, QRect
from PyQt5.QtGui import QPainter, QColor, QFont

def init_db():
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

class CaptchaDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Проверка безопасности")
        self.setFixedSize(300, 200)
        self.captcha_text = self.generate_captcha()
        self.init_ui()
    
    def generate_captcha(self):
        """Генерирует случайную капчу из 4 цифр"""
        return ''.join(random.choices('0123456789', k=4))
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        captcha_label = QLabel("Введите код с картинки:")
        captcha_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(captcha_label)
        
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
        self.captcha_input = QLineEdit()
        self.captcha_input.setPlaceholderText("Введите код...")
        self.captcha_input.setMaxLength(4)
        layout.addWidget(self.captcha_input)
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
        self.setLayout(layout)
    
    def get_captcha_result(self):
        return self.captcha_input.text().strip() == self.captcha_text

class AuthDialog(QDialog):
    def __init__(self, parent=None, mode="login"):
        super().__init__(parent)
        self.mode = mode 
        self.setWindowTitle("Вход в систему" if mode == "login" else "Регистрация")
        self.setFixedSize(350, 300)
        self.failed_attempts = 0
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Заголовок
        title = QLabel("Вход в систему" if self.mode == "login" else "Регистрация")
        title.setStyleSheet("font-size: 20px; font-weight: bold;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # Форма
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
        
        if self.mode == "register":
            form_layout.addWidget(QLabel("Повтор пароля:"), 2, 0)
            self.password_confirm_input = QLineEdit()
            self.password_confirm_input.setPlaceholderText("Повторите пароль")
            self.password_confirm_input.setEchoMode(QLineEdit.Password)
            form_layout.addWidget(self.password_confirm_input, 2, 1)
            
            # Подсказка о требованиях к паролю
            password_hint = QLabel("Пароль должен содержать:\n- Большие и маленькие буквы\n- Цифры\n- Минимум 6 символов")
            password_hint.setStyleSheet("color: #666; font-size: 10px;")
            form_layout.addWidget(password_hint, 3, 0, 1, 2)
        
        layout.addLayout(form_layout)
        layout.addSpacing(20)
        
        # Кнопки
        button_layout = QHBoxLayout()
        
        if self.mode == "login":
            switch_btn = QPushButton("Регистрация")
            switch_btn.clicked.connect(self.switch_to_register)
            button_layout.addWidget(switch_btn)
        else:
            switch_btn = QPushButton("Вход")
            switch_btn.clicked.connect(self.switch_to_login)
            button_layout.addWidget(switch_btn)
        
        button_layout.addStretch()
        
        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.try_auth)
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        
        button_layout.addWidget(ok_btn)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def switch_to_register(self):
        self.mode = "register"
        self.close()
        dialog = AuthDialog(self.parent(), "register")
        if dialog.exec_() == QDialog.Accepted:
            self.done(QDialog.Accepted)
    
    def switch_to_login(self):
        self.mode = "login"
        self.close()
        dialog = AuthDialog(self.parent(), "login")
        if dialog.exec_() == QDialog.Accepted:
            self.done(QDialog.Accepted)
    
    def hash_password(self, password):
        """Хеширование пароля"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def is_password_strong(self, password):
        """Проверка сложности пароля"""
        if len(password) < 6:
            return False, "Пароль должен быть не менее 6 символов!"
        
        if not re.search(r'[A-ZА-Я]', password):
            return False, "Пароль должен содержать хотя бы одну большую букву!"
        
        if not re.search(r'[a-zа-я]', password):
            return False, "Пароль должен содержать хотя бы одну маленькую букву!"
        
        if not re.search(r'\d', password):
            return False, "Пароль должен содержать хотя бы одну цифру!"
        
        return True, "Пароль соответствует требованиям!"
    
    def try_auth(self):
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()
        
        if not username or not password:
            QMessageBox.warning(self, "Ошибка", "Заполните все поля!")
            return
        
        if self.mode == "register":
            password_confirm = self.password_confirm_input.text().strip()
            if password != password_confirm:
                QMessageBox.warning(self, "Ошибка", "Пароли не совпадают!")
                return
            

            is_strong, message = self.is_password_strong(password)
            if not is_strong:
                QMessageBox.warning(self, "Ошибка", message)
                return
        
        if self.failed_attempts >= 3:
            captcha_dialog = CaptchaDialog(self)
            if captcha_dialog.exec_() != QDialog.Accepted or not captcha_dialog.get_captcha_result():
                QMessageBox.warning(self, "Ошибка", "Неверная капча!")
                self.failed_attempts += 1
                return
        
        conn = sqlite3.connect('pong_users.db')
        c = conn.cursor()
        
        if self.mode == "login":
            c.execute("SELECT password FROM users WHERE username = ?", (username,))
            result = c.fetchone()
            if result and result[0] == self.hash_password(password):
                self.username = username
                conn.close()
                self.accept()
            else:
                self.failed_attempts += 1
                if self.failed_attempts >= 3:
                    QMessageBox.warning(self, "Ошибка", "Неверный логин или пароль! Требуется капча.")
                else:
                    QMessageBox.warning(self, "Ошибка", "Неверный логин или пароль!")
                conn.close()
        
        else:
            try:
                c.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                         (username, self.hash_password(password)))
                conn.commit()
                self.username = username
                conn.close()
                QMessageBox.information(self, "Успех", "Регистрация прошла успешно!")
                self.accept()
            except sqlite3.IntegrityError:
                QMessageBox.warning(self, "Ошибка", "Пользователь с таким логином уже существует!")
                conn.close()

class GameWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_game = parent
        self.setFixedSize(800, 550)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        
        painter.fillRect(0, 0, self.width(), self.height(), QColor(0, 0, 0))
        
        
        painter.setPen(QColor(255, 255, 255))
        for y in range(0, self.height(), 20):
            painter.drawLine(self.width() // 2, y, self.width() // 2, y + 10)
        
        if self.parent_game.game_started:
            
            painter.fillRect(20, int(self.parent_game.player1_y), 
                           self.parent_game.PADDLE_WIDTH, self.parent_game.PADDLE_HEIGHT, QColor(0, 255, 0))
            
            painter.fillRect(self.width() - 20 - self.parent_game.PADDLE_WIDTH, int(self.parent_game.player2_y), 
                           self.parent_game.PADDLE_WIDTH, self.parent_game.PADDLE_HEIGHT, QColor(255, 0, 0))
            
            painter.setBrush(QColor(255, 255, 255))
            painter.drawEllipse(int(self.parent_game.ball_x), int(self.parent_game.ball_y), 
                              self.parent_game.BALL_SIZE, self.parent_game.BALL_SIZE)
        else:
            painter.setPen(QColor(255, 255, 255))
            painter.setFont(QFont("Arial", 24, QFont.Bold))
            painter.drawText(self.rect(), Qt.AlignCenter, "Нажмите СТАРТ для начала игры!")

class PongGame(QWidget):
    def __init__(self, difficulty="medium", username=None):
        super().__init__()
        self.difficulty = difficulty
        self.username = username
        self.setWindowTitle(f"Pong Game - Два игрока ({self.get_difficulty_name()}) - Пользователь: {username}" if username else f"Pong Game - Два игрока ({self.get_difficulty_name()})")
        self.setFixedSize(800, 650)
        
        self.WIDTH = 800
        self.HEIGHT = 550
        self.PADDLE_WIDTH = 15
        self.PADDLE_HEIGHT = 100
        self.BALL_SIZE = 20
        
        if difficulty == "easy":
            self.BALL_SPEED = 10
            self.PADDLE_SPEED = 10
        elif difficulty == "medium":
            self.BALL_SPEED = 15
            self.PADDLE_SPEED = 15
        elif difficulty == "hard":
            self.BALL_SPEED = 20
            self.PADDLE_SPEED = 20
        
        self.player1_y = self.HEIGHT // 2 - self.PADDLE_HEIGHT // 2
        self.player2_y = self.HEIGHT // 2 - self.PADDLE_HEIGHT // 2
        self.ball_x = self.WIDTH // 2 - self.BALL_SIZE // 2
        self.ball_y = self.HEIGHT // 2 - self.BALL_SIZE // 2

        self.ball_dx = self.BALL_SPEED
        self.ball_dy = random.choice([-self.BALL_SPEED, self.BALL_SPEED])
        
        self.score1 = 0
        self.score2 = 0
        
        self.game_paused = False
        self.game_started = False

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_game)
        self.timer.start(30)

        self.keys_pressed = {
            Qt.Key_W: False,
            Qt.Key_S: False,
            Qt.Key_Up: False,
            Qt.Key_Down: False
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
            "easy": "#4CAF50",    # Зеленый
            "medium": "#FF9800",  # Оранжевый
            "hard": "#F44336"     # Красный
        }
        return colors.get(self.difficulty, "#FF9800")

    def init_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        info_layout = QHBoxLayout()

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

        user_info = f" - Пользователь: {self.username}" if self.username else " - Гость"
        difficulty_label = QLabel(f"Сложность: {self.get_difficulty_name()}{user_info}")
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

        self.score_label2 = QLabel("Игрок 2 (Стрелки): 0")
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
        
        info_layout.setStretchFactor(self.score_label1, 1)
        info_layout.setStretchFactor(difficulty_label, 1)
        info_layout.setStretchFactor(self.score_label2, 1)
        
        main_layout.addLayout(info_layout)

        self.game_widget = GameWidget(self)
        main_layout.addWidget(self.game_widget)

        self.button_frame = QWidget()
        self.button_frame.setStyleSheet("""
            QWidget {
                background-color: rgba(51, 51, 51, 200);
                border-top: 2px solid #666;
            }
        """)
        
        button_layout = QHBoxLayout()
        
        self.start_button = QPushButton("Старт")
        self.start_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-size: 16px;
                padding: 10px 20px;
                border: none;
                border-radius: 5px;
                margin: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #2d5a2f;
                color: #ccc;
            }
        """)
        self.start_button.clicked.connect(self.start_game)
        
        self.pause_button = QPushButton("Пауза")
        self.pause_button.setStyleSheet("""
            QPushButton {
                background-color: #ff9800;
                color: white;
                font-size: 16px;
                padding: 10px 20px;
                border: none;
                border-radius: 5px;
                margin: 5px;
            }
            QPushButton:hover {
                background-color: #e68900;
            }
            QPushButton:disabled {
                background-color: #7d5a2d;
                color: #ccc;
            }
        """)
        self.pause_button.clicked.connect(self.toggle_pause)
        self.pause_button.setEnabled(False)
        
        self.menu_button = QPushButton("Меню")
        self.menu_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                font-size: 16px;
                padding: 10px 20px;
                border: none;
                border-radius: 5px;
                margin: 5px;
            }
            QPushButton:hover {
                background-color: #0b7dda;
            }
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
        if self.game_started and not self.game_paused:
            self.button_frame.setStyleSheet("""
                QWidget {
                    background-color: rgba(51, 51, 51, 100);
                    border-top: 2px solid #666;
                }
            """)
        else:
            self.button_frame.setStyleSheet("""
                QWidget {
                    background-color: rgba(51, 51, 51, 200);
                    border-top: 2px solid #666;
                }
            """)
    
    def keyPressEvent(self, event):
        key = event.key()
        if key in self.keys_pressed:
            self.keys_pressed[key] = True
        if key == Qt.Key_Space:
            self.toggle_pause()
    
    def keyReleaseEvent(self, event):
        key = event.key()
        if key in self.keys_pressed:
            self.keys_pressed[key] = False
    
    def handle_movement(self):
        if not self.game_started or self.game_paused:
            return
            
        if self.keys_pressed[Qt.Key_W] and self.player1_y > 0:
            self.player1_y -= self.PADDLE_SPEED
        if self.keys_pressed[Qt.Key_S] and self.player1_y < self.HEIGHT - self.PADDLE_HEIGHT:
            self.player1_y += self.PADDLE_SPEED
            
        if self.keys_pressed[Qt.Key_Up] and self.player2_y > 0:
            self.player2_y -= self.PADDLE_SPEED
        if self.keys_pressed[Qt.Key_Down] and self.player2_y < self.HEIGHT - self.PADDLE_HEIGHT:
            self.player2_y += self.PADDLE_SPEED
    
    def start_game(self):
        self.game_started = True
        self.game_paused = False
        self.reset_ball()
        self.start_button.setEnabled(False)
        self.pause_button.setEnabled(True)
        self.pause_button.setText("Пауза")
        self.setFocus()
        self.update_button_visibility()
    
    def toggle_pause(self):
        if self.game_started:
            self.game_paused = not self.game_paused
            self.pause_button.setText("Продолжить" if self.game_paused else "Пауза")
            self.update_button_visibility()
            if not self.game_paused:
                self.setFocus()
    
    def return_to_menu(self):
        self.timer.stop()
        self.close()
        if hasattr(self, 'menu_window'):
            self.menu_window.show()
    
    def reset_ball(self):
        self.ball_x = self.WIDTH // 2 - self.BALL_SIZE // 2
        self.ball_y = self.HEIGHT // 2 - self.BALL_SIZE // 2
        self.ball_dx = random.choice([-self.BALL_SPEED, self.BALL_SPEED])
        self.ball_dy = random.choice([-self.BALL_SPEED, self.BALL_SPEED])
    
    def check_collision(self, paddle_x, paddle_y):
        ball_x_int = int(self.ball_x)
        ball_y_int = int(self.ball_y)
        paddle_y_int = int(paddle_y)
        
        ball_rect = QRect(ball_x_int, ball_y_int, self.BALL_SIZE, self.BALL_SIZE)
        paddle_rect = QRect(paddle_x, paddle_y_int, self.PADDLE_WIDTH, self.PADDLE_HEIGHT)
        
        return ball_rect.intersects(paddle_rect)
    
    def update_game(self):
        if not self.game_started or self.game_paused:
            return
            
        self.handle_movement()
        self.ball_x += self.ball_dx
        self.ball_y += self.ball_dy
        
        if self.ball_y <= 0:
            self.ball_y = 0
            self.ball_dy = abs(self.ball_dy)
        elif self.ball_y >= self.HEIGHT - self.BALL_SIZE:
            self.ball_y = self.HEIGHT - self.BALL_SIZE
            self.ball_dy = -abs(self.ball_dy)
        
        if self.check_collision(20, self.player1_y):
            self.ball_x = 20 + self.PADDLE_WIDTH
            self.ball_dx = abs(self.ball_dx)
            hit_y = (self.ball_y + self.BALL_SIZE/2) - self.player1_y
            normalized = (hit_y / self.PADDLE_HEIGHT) * 2 - 1
            self.ball_dy = normalized * self.BALL_SPEED
        
        if self.check_collision(self.WIDTH - 20 - self.PADDLE_WIDTH, self.player2_y):
            self.ball_x = self.WIDTH - 20 - self.PADDLE_WIDTH - self.BALL_SIZE
            self.ball_dx = -abs(self.ball_dx)
            hit_y = (self.ball_y + self.BALL_SIZE/2) - self.player2_y
            normalized = (hit_y / self.PADDLE_HEIGHT) * 2 - 1
            self.ball_dy = normalized * self.BALL_SPEED
        
        if self.ball_x < 0:
            self.score2 += 1
            self.reset_ball()
        elif self.ball_x > self.WIDTH:
            self.score1 += 1
            self.reset_ball()
        
        self.score_label1.setText(f"Игрок 1 (WS): {self.score1}")
        self.score_label2.setText(f"Игрок 2 (Стрелки): {self.score2}")
        
        if self.score1 >= 5 or self.score2 >= 5:
            winner = "Игрок 1" if self.score1 >= 5 else "Игрок 2"
            
            if self.username:
                self.update_user_stats(winner)
            
            QMessageBox.information(self, "Победа!", 
                                  f"{winner} выиграл!\n\nСчет: {self.score1} - {self.score2}\nСложность: {self.get_difficulty_name()}")
            self.score1 = 0
            self.score2 = 0
            self.game_started = False
            self.start_button.setEnabled(True)
            self.pause_button.setEnabled(False)
            self.reset_ball()
            self.update_button_visibility()
        
        self.game_widget.update()
    
    def update_user_stats(self, winner):
        """Обновление статистики пользователя в базе данных"""
        conn = sqlite3.connect('pong_users.db')
        c = conn.cursor()
        
        c.execute("UPDATE users SET games_played = games_played + 1 WHERE username = ?", (self.username,))
        
        if winner == "Игрок 1":
            c.execute("UPDATE users SET wins = wins + 1 WHERE username = ?", (self.username,))
        
        conn.commit()
        conn.close()

class MainMenu(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pong - Главное меню")
        self.setFixedSize(500, 700)
        self.setStyleSheet("background-color: #1a1a1a;")
        self.current_user = None
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        title = QLabel("PONG")
        title.setStyleSheet("color: #ffffff; font-size: 72px; font-weight: bold;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        subtitle = QLabel("Классическая аркада")
        subtitle.setStyleSheet("color: #cccccc; font-size: 24px;")
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)
        
        layout.addSpacing(20)
        
        self.user_info = QLabel("Гость")
        self.user_info.setStyleSheet("color: #ffffff; font-size: 16px; background-color: #333; padding: 10px; border-radius: 5px;")
        self.user_info.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.user_info)
        
        auth_layout = QHBoxLayout()
        
        login_btn = QPushButton("Войти")
        login_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                font-size: 16px;
                padding: 10px;
                border: none;
                border-radius: 5px;
                margin: 5px;
            }
            QPushButton:hover {
                background-color: #0b7dda;
            }
        """)
        login_btn.clicked.connect(self.login)
        
        register_btn = QPushButton("Регистрация")
        register_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-size: 16px;
                padding: 10px;
                border: none;
                border-radius: 5px;
                margin: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        register_btn.clicked.connect(self.register)
        
        logout_btn = QPushButton("Выйти")
        logout_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                font-size: 16px;
                padding: 10px;
                border: none;
                border-radius: 5px;
                margin: 5px;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
        """)
        logout_btn.clicked.connect(self.logout)
        
        auth_layout.addWidget(login_btn)
        auth_layout.addWidget(register_btn)
        auth_layout.addWidget(logout_btn)
        layout.addLayout(auth_layout)
        
        layout.addSpacing(20)
    
        difficulty_layout = QVBoxLayout()
        difficulty_label = QLabel("Выберите сложность:")
        difficulty_label.setStyleSheet("color: #ffffff; font-size: 20px; font-weight: bold;")
        difficulty_label.setAlignment(Qt.AlignCenter)
        difficulty_layout.addWidget(difficulty_label)
        
        self.difficulty_combo = QComboBox()
        self.difficulty_combo.addItem("Легкая", "easy")
        self.difficulty_combo.addItem("Средняя", "medium")
        self.difficulty_combo.addItem("Сложная", "hard")
        self.difficulty_combo.setCurrentIndex(1)
        
        self.difficulty_combo.setStyleSheet("""
            QComboBox {
                background-color: #333;
                color: white;
                font-size: 18px;
                padding: 15px;
                border: 2px solid #555;
                border-radius: 8px;
                margin: 10px;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox QAbstractItemView {
                background-color: #333;
                color: white;
                selection-background-color: #555;
            }
        """)
        
        difficulty_layout.addWidget(self.difficulty_combo)
        layout.addLayout(difficulty_layout)
        
        description = QLabel(
            "Легкая: мяч медленный (10)\n"
            "Средняя: мяч быстрый (15)\n"
            "Сложная: мяч очень быстрый (20), ракетки быстрее (20)"
        )
        description.setStyleSheet("color: #888888; font-size: 14px; background-color: #222; padding: 10px; border-radius: 5px;")
        description.setAlignment(Qt.AlignCenter)
        description.setWordWrap(True)
        layout.addWidget(description)
        
        layout.addSpacing(20)
        
        start_btn = QPushButton("Играть")
        start_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                font-size: 24px;
                padding: 20px;
                border: none;
                border-radius: 10px;
                margin: 10px;
            }
            QPushButton:hover {
                background-color: #e68900;
            }
        """)
        start_btn.clicked.connect(self.start_game)
        layout.addWidget(start_btn)

        exit_btn = QPushButton("Выход")
        exit_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                font-size: 24px;
                padding: 20px;
                border: none;
                border-radius: 10px;
                margin: 10px;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
        """)
        exit_btn.clicked.connect(QApplication.instance().quit)
        layout.addWidget(exit_btn)
        
        layout.addSpacing(20)
        
        self.setLayout(layout)
        self.update_user_display()
    
    def update_user_display(self):
        if self.current_user:
            conn = sqlite3.connect('pong_users.db')
            c = conn.cursor()
            c.execute("SELECT games_played, wins FROM users WHERE username = ?", (self.current_user,))
            result = c.fetchone()
            conn.close()
            
            if result:
                games_played, wins = result
                self.user_info.setText(f"Пользователь: {self.current_user}\nИгр: {games_played} | Побед: {wins}")
            else:
                self.user_info.setText(f"Пользователь: {self.current_user}")
        else:
            self.user_info.setText("Гость")
    
    def login(self):
        dialog = AuthDialog(self, "login")
        if dialog.exec_() == QDialog.Accepted:
            self.current_user = dialog.username
            self.update_user_display()
            QMessageBox.information(self, "Успех", f"Добро пожаловать, {self.current_user}!")
    
    def register(self):
        dialog = AuthDialog(self, "register")
        if dialog.exec_() == QDialog.Accepted:
            self.current_user = dialog.username
            self.update_user_display()
    
    def logout(self):
        self.current_user = None
        self.update_user_display()
        QMessageBox.information(self, "Выход", "Вы вышли из системы.")
    
    def start_game(self):
        difficulty = self.difficulty_combo.currentData()
        self.game_window = PongGame(difficulty, self.current_user)
        self.game_window.menu_window = self
        self.game_window.show()
        self.hide()

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    menu = MainMenu()
    menu.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()