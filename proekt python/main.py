from dataclasses import dataclass, asdict
from datetime import datetime
import json
import math
import os
import random
import re
from typing import Any


class CalcError(Exception):
    """Единое исключение калькулятора с явным типом ошибки."""

    def __init__(self, error_type: str, message: str):
        super().__init__(message)
        self.error_type = error_type
        self.message = message


@dataclass
class HistoryEntry:
    timestamp: str
    mode: str
    operation: str
    status: str  # "OK" или "ERROR"
    result_or_error: str
    details: str


class CalculatorApp:
    """Консольный калькулятор: базовая математика, геометрия, память и история."""

    MATH_FUNCTIONS: dict[str, tuple[str, str]] = {
        "1": ("add_sub", "Сложение и вычитание (+ / -), например: 15 + 4 - 2.5"),
        "2": ("sin", "Синус угла в градусах: sin(x)"),
        "3": ("cos", "Косинус угла в градусах: cos(x)"),
        "4": ("random_float", "Случайное вещественное число в [min, max]"),
        "5": ("random_int", "Случайное целое число в [min, max]"),
        "6": ("sqrt", "Квадратный корень: sqrt(x)"),
        "7": ("log10", "Десятичный логарифм: log10(x)"),
        "8": ("ln", "Натуральный логарифм: ln(x)"),
        "9": ("log", "Логарифм по произвольному основанию: log_base(x)"),
        "10": ("tan", "Тангенс угла в градусах: tan(x)"),
        "11": ("pow", "Возведение в степень: x^y"),
    }

    MATH_ALIASES: dict[str, str] = {
        "1": "add_sub", "+": "add_sub", "-": "add_sub", "+-": "add_sub", "add": "add_sub", "sub": "add_sub",
        "2": "sin", "sin": "sin", "синус": "sin",
        "3": "cos", "cos": "cos", "косинус": "cos",
        "4": "random_float", "rand": "random_float", "random": "random_float", "rfloat": "random_float",
        "5": "random_int", "randint": "random_int", "rint": "random_int",
        "6": "sqrt", "root": "sqrt", "корень": "sqrt",
        "7": "log10", "lg": "log10",
        "8": "ln", "logn": "ln",
        "9": "log", "лог": "log", "логарифм": "log",
        "10": "tan", "tg": "tan", "тангенс": "tan",
        "11": "pow", "^": "pow", "**": "pow", "степень": "pow",
    }

    GEO_FUNCTIONS: dict[str, tuple[str, str]] = {
        "1": ("circle_area", "Площадь круга: S = pi * r^2"),
        "2": ("circle_length", "Длина окружности: C = 2 * pi * r"),
        "3": ("rect_area_perim", "Площадь и периметр прямоугольника: S = a * b, P = 2 * (a + b)"),
        "4": ("square_area_perim", "Площадь и периметр квадрата: S = a^2, P = 4 * a"),
        "5": ("triangle_heron", "Площадь треугольника по 3 сторонам (формула Герона)"),
        "6": ("triangle_base_h", "Площадь треугольника по основанию и высоте: S = 0.5 * a * h"),
        "7": ("trapezoid_area", "Площадь трапеции: S = ((a + b) / 2) * h"),
        "8": ("sphere_vol_area", "Объём и площадь поверхности шара"),
        "9": ("cylinder_vol_area", "Объём и полная поверхность цилиндра"),
        "10": ("cone_vol", "Объём конуса: V = (1/3) * pi * r^2 * h"),
        "11": ("box_vol_area", "Объём и площадь поверхности прямоугольного параллелепипеда"),
        "12": ("pythagoras", "Теорема Пифагора: гипотенуза c = sqrt(a^2 + b^2)"),
    }

    GEO_ALIASES: dict[str, str] = {
        "1": "circle_area", "круг": "circle_area", "площадь круга": "circle_area",
        "2": "circle_length", "окружность": "circle_length", "длина окружности": "circle_length",
        "3": "rect_area_perim", "прямоугольник": "rect_area_perim", "rect": "rect_area_perim",
        "4": "square_area_perim", "квадрат": "square_area_perim", "square": "square_area_perim",
        "5": "triangle_heron", "герон": "triangle_heron", "треугольник стороны": "triangle_heron",
        "6": "triangle_base_h", "треугольник": "triangle_base_h", "triangle": "triangle_base_h",
        "7": "trapezoid_area", "трапеция": "trapezoid_area", "trapezoid": "trapezoid_area",
        "8": "sphere_vol_area", "шар": "sphere_vol_area", "сфера": "sphere_vol_area", "sphere": "sphere_vol_area",
        "9": "cylinder_vol_area", "цилиндр": "cylinder_vol_area", "cylinder": "cylinder_vol_area",
        "10": "cone_vol", "конус": "cone_vol", "cone": "cone_vol",
        "11": "box_vol_area", "параллелепипед": "box_vol_area", "коробка": "box_vol_area", "box": "box_vol_area",
        "12": "pythagoras", "пифагор": "pythagoras", "гипотенуза": "pythagoras",
    }

    def __init__(self) -> None:
        self.memory: float = 0.0
        self.last_result: float | None = None
        self.history: list[HistoryEntry] = []

    def _record_ok(self, mode: str, operation: str, result_text: str, details: str = "") -> None:
        self.history.append(
            HistoryEntry(
                timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                mode=mode,
                operation=operation,
                status="OK",
                result_or_error=result_text,
                details=details,
            )
        )

    def _record_error(self, mode: str, operation: str, err: CalcError) -> None:
        self.history.append(
            HistoryEntry(
                timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                mode=mode,
                operation=operation,
                status="ERROR",
                result_or_error=err.error_type,
                details=err.message,
            )
        )

    @staticmethod
    def print_error(err: CalcError) -> None:
        print(f"\n[ОШИБКА] Тип: {err.error_type}")
        print(f"Описание: {err.message}")

    @staticmethod
    def format_number(val: float) -> str:
        if math.isnan(val) or math.isinf(val):
            raise CalcError("OverflowError", "Число выходит за допустимые пределы.")
        if abs(val) < 1e15 and val.is_integer():
            return str(int(val))
        return f"{val:.10g}"

    def parse_number(self, raw: str, name: str = "число") -> float:
        """Парсит число; поддерживает 'ans' (последний результат) и 'mem' (память)."""
        cleaned = raw.strip().lower().replace(",", ".")
        if cleaned in ("ans", "last", "ответ"):
            if self.last_result is None:
                raise CalcError("ValueError", "Последний результат (ans) пока отсутствует.")
            return self.last_result
        if cleaned in ("mem", "mr", "память"):
            return self.memory

        try:
            num = float(cleaned)
        except ValueError:
            raise CalcError("ValueError", f"Некорректное значение для '{name}': '{raw}'.")

        if math.isnan(num) or math.isinf(num):
            raise CalcError("OverflowError", f"Значение '{name}' выходит за допустимые пределы.")
        return num

    def parse_positive(self, raw: str, name: str = "параметр", allow_zero: bool = False) -> float:
        val = self.parse_number(raw, name=name)
        if allow_zero:
            if val < 0:
                raise CalcError("DomainError", f"Параметр '{name}' не может быть отрицательным ({val}).")
        else:
            if val <= 0:
                raise CalcError("DomainError", f"Параметр '{name}' должен быть строго больше 0 ({val}).")
        return val

    @staticmethod
    def check_triangle_inequality(a: float, b: float, c: float) -> None:
        if a + b <= c or a + c <= b or b + c <= a:
            raise CalcError(
                "TriangleInequalityError",
                f"Треугольник со сторонами {a}, {b}, {c} не существует (нарушено неравенство треугольника)."
            )

    def eval_add_sub(self, expr: str) -> float:
        cleaned = expr.strip().replace(" ", "").replace(",", ".")
        if not cleaned:
            raise CalcError("SyntaxError", "Пустое выражение.")
        if not re.fullmatch(r"[+\-0-9.a-zа-я_]+", cleaned.lower()):
            raise CalcError("SyntaxError", "Для операции '+ / -' допустимы числа, 'ans', 'mem' и знаки '+' / '-'.")

        # Заменяем токены ans / mem если встречаются
        def repl_token(match: re.Match[str]) -> str:
            token = match.group(0).lower()
            if token == "ans":
                if self.last_result is None:
                    raise CalcError("ValueError", "Переменная 'ans' ещё не определена.")
                return repr(self.last_result)
            if token == "mem":
                return repr(self.memory)
            raise CalcError("SyntaxError", f"Недопустимый идентификатор '{match.group(0)}' в выражении.")

        expanded = re.sub(r"[a-zа-я_]+", repl_token, cleaned, flags=re.IGNORECASE)
        tokens = re.findall(r"[+\-]?(?:[0-9]+(?:\.[0-9]+)?(?:e[+\-]?[0-9]+)?)", expanded, flags=re.IGNORECASE)
        if "".join(tokens) != expanded:
            raise CalcError("SyntaxError", f"Некорректный синтаксис выражения: '{expr}'.")
        if not tokens:
            raise CalcError("SyntaxError", "Не найдено ни одного числа для сложения/вычитания.")

        total = 0.0
        for tok in tokens:
            if tok in ("+", "-"):
                raise CalcError("SyntaxError", f"Незавершённый оператор '{tok}'.")
            total += self.parse_number(tok, name="слагаемое")

        if math.isnan(total) or math.isinf(total):
            raise CalcError("OverflowError", "Результат сложения/вычитания вышел за пределы.")
        return total

    # ---------------- БАЗОВЫЕ 11 ФУНКЦИЙ ----------------

    def recognize_math_function(self, user_input: str) -> str:
        key = re.sub(r"\s+", " ", user_input.strip().lower())
        if key in self.MATH_ALIASES:
            return self.MATH_ALIASES[key]

        for alias, func_name in self.MATH_ALIASES.items():
            if alias.isdigit():
                continue
            if re.search(rf"(^|[^a-zа-я0-9_]){re.escape(alias)}([^a-zа-я0-9_]|$)", key):
                return func_name

        raise CalcError(
            "FunctionNotFoundError",
            f"Не удалось распознать функцию '{user_input}'. Выберите пункт 1–11 или введите название."
        )

    def execute_math_function(self, func_name: str) -> float:
        if func_name == "add_sub":
            expr = input("Введите выражение (+ / -), например '10 + 5 - 3' или 'ans + 10': ")
            return self.eval_add_sub(expr)
        if func_name == "sin":
            x = self.parse_number(input("Введите угол в градусах для sin: "), "угол x")
            return math.sin(math.radians(x))
        if func_name == "cos":
            x = self.parse_number(input("Введите угол в градусах для cos: "), "угол x")
            return math.cos(math.radians(x))
        if func_name == "random_float":
            a = self.parse_number(input("Введите нижнюю границу (min): "), "min")
            b = self.parse_number(input("Введите верхнюю границу (max): "), "max")
            if a > b:
                raise CalcError("DomainError", f"Нижняя граница ({a}) больше верхней ({b}).")
            return random.uniform(a, b)
        if func_name == "random_int":
            a_num = self.parse_number(input("Введите целую нижнюю границу (min): "), "min")
            b_num = self.parse_number(input("Введите целую верхнюю границу (max): "), "max")
            if not a_num.is_integer() or not b_num.is_integer():
                raise CalcError("TypeError", "Границы случайного целого числа должны быть целыми.")
            a, b = int(a_num), int(b_num)
            if a > b:
                raise CalcError("DomainError", f"Нижняя граница ({a}) больше верхней ({b}).")
            return float(random.randint(a, b))
        if func_name == "sqrt":
            x = self.parse_number(input("Введите число для квадратного корня: "), "x")
            if x < 0:
                raise CalcError("MathDomainError", "Квадратный корень из отрицательного числа не определён.")
            return math.sqrt(x)
        if func_name == "log10":
            x = self.parse_number(input("Введите число для log10: "), "x")
            if x <= 0:
                raise CalcError("MathDomainError", "Аргумент логарифма должен быть строго больше 0.")
            return math.log10(x)
        if func_name == "ln":
            x = self.parse_number(input("Введите число для ln: "), "x")
            if x <= 0:
                raise CalcError("MathDomainError", "Аргумент натурального логарифма должен быть строго больше 0.")
            return math.log(x)
        if func_name == "log":
            x = self.parse_number(input("Введите аргумент x: "), "x")
            base = self.parse_number(input("Введите основание логарифма: "), "base")
            if x <= 0:
                raise CalcError("MathDomainError", "Аргумент x должен быть строго больше 0.")
            if base <= 0 or base == 1:
                raise CalcError("MathDomainError", "Основание должно быть > 0 и не равно 1.")
            return math.log(x, base)
        if func_name == "tan":
            x = self.parse_number(input("Введите угол в градусах для tan: "), "угол x")
            if abs(math.cos(math.radians(x))) < 1e-12:
                raise CalcError("MathDomainError", f"Тангенс не определён при угле {x}°.")
            return math.tan(math.radians(x))
        if func_name == "pow":
            x = self.parse_number(input("Введите основание (x): "), "x")
            y = self.parse_number(input("Введите степень (y): "), "y")
            try:
                res = math.pow(x, y)
            except ValueError as exc:
                raise CalcError("MathDomainError", str(exc))
            except OverflowError as exc:
                raise CalcError("OverflowError", str(exc))
            if math.isnan(res) or math.isinf(res):
                raise CalcError("OverflowError", "Результат возведения в степень вышел за пределы.")
            return res

        raise CalcError("FunctionNotFoundError", f"Неизвестная функция: '{func_name}'.")

    # ---------------- ГЕОМЕТРИЯ (12 ФУНКЦИЙ) ----------------

    def recognize_geo_function(self, user_input: str) -> str:
        key = re.sub(r"\s+", " ", user_input.strip().lower())
        if key in self.GEO_ALIASES:
            return self.GEO_ALIASES[key]

        for alias, func_name in self.GEO_ALIASES.items():
            if alias.isdigit():
                continue
            if re.search(rf"(^|[^a-zа-я0-9_]){re.escape(alias)}([^a-zа-я0-9_]|$)", key):
                return func_name

        raise CalcError(
            "GeoFunctionNotFoundError",
            f"Не удалось распознать геометрическую функцию '{user_input}'. Выберите пункт 1–12."
        )

    def execute_geo_function(self, func_name: str) -> dict[str, float]:
        if func_name == "circle_area":
            r = self.parse_positive(input("Введите радиус r: "), "радиус r")
            return {"S": math.pi * r * r}
        if func_name == "circle_length":
            r = self.parse_positive(input("Введите радиус r: "), "радиус r")
            return {"C": 2 * math.pi * r}
        if func_name == "rect_area_perim":
            a = self.parse_positive(input("Введите сторону a: "), "сторона a")
            b = self.parse_positive(input("Введите сторону b: "), "сторона b")
            return {"S": a * b, "P": 2 * (a + b)}
        if func_name == "square_area_perim":
            a = self.parse_positive(input("Введите сторону a: "), "сторона a")
            return {"S": a * a, "P": 4 * a}
        if func_name == "triangle_heron":
            a = self.parse_positive(input("Введите сторону a: "), "сторона a")
            b = self.parse_positive(input("Введите сторону b: "), "сторона b")
            c = self.parse_positive(input("Введите сторону c: "), "сторона c")
            self.check_triangle_inequality(a, b, c)
            p = (a + b + c) / 2
            area = math.sqrt(max(0.0, p * (p - a) * (p - b) * (p - c)))
            return {"S": area, "P": a + b + c}
        if func_name == "triangle_base_h":
            base = self.parse_positive(input("Введите основание a: "), "основание a")
            h = self.parse_positive(input("Введите высоту h: "), "высота h")
            return {"S": 0.5 * base * h}
        if func_name == "trapezoid_area":
            a = self.parse_positive(input("Введите основание a: "), "основание a")
            b = self.parse_positive(input("Введите основание b: "), "основание b")
            h = self.parse_positive(input("Введите высоту h: "), "высота h")
            return {"S": ((a + b) / 2) * h}
        if func_name == "sphere_vol_area":
            r = self.parse_positive(input("Введите радиус r: "), "радиус r")
            return {"V": (4 / 3) * math.pi * (r ** 3), "S_пов": 4 * math.pi * (r ** 2)}
        if func_name == "cylinder_vol_area":
            r = self.parse_positive(input("Введите радиус r: "), "радиус r")
            h = self.parse_positive(input("Введите высоту h: "), "высота h")
            return {"V": math.pi * (r ** 2) * h, "S_полн": 2 * math.pi * r * (r + h)}
        if func_name == "cone_vol":
            r = self.parse_positive(input("Введите радиус r: "), "радиус r")
            h = self.parse_positive(input("Введите высоту h: "), "высота h")
            return {"V": (1 / 3) * math.pi * (r ** 2) * h}
        if func_name == "box_vol_area":
            a = self.parse_positive(input("Введите длину a: "), "длина a")
            b = self.parse_positive(input("Введите ширину b: "), "ширина b")
            c = self.parse_positive(input("Введите высоту c: "), "высота c")
            return {"V": a * b * c, "S_полн": 2 * (a * b + b * c + a * c)}
        if func_name == "pythagoras":
            a = self.parse_positive(input("Введите катет a: "), "катет a")
            b = self.parse_positive(input("Введите катет b: "), "катет b")
            return {"c": math.hypot(a, b)}

        raise CalcError("GeoFunctionNotFoundError", f"Неизвестная геометрическая функция: '{func_name}'.")

    # ---------------- ДОПОЛНИТЕЛЬНЫЕ МОДУЛИ ----------------

    def run_converter_mode(self) -> None:
        print("\n=== КОНВЕРТЕР ВЕЛИЧИН ===")
        print("1. Градусы -> Радианы")
        print("2. Радианы -> Градусы")
        print("3. Метры -> Сантиметры / Километры")
        print("4. Сантиметры -> Метры")

        choice = input("Выберите конвертацию (1-4): ").strip()
        try:
            if choice == "1":
                deg = self.parse_number(input("Введите градусы: "), "градусы")
                res = math.radians(deg)
                self.last_result = res
                text = f"{self.format_number(deg)}° = {self.format_number(res)} рад"
                print("Результат:", text)
                self._record_ok("conv", "deg_to_rad", text)
            elif choice == "2":
                rad = self.parse_number(input("Введите радианы: "), "радианы")
                res = math.degrees(rad)
                self.last_result = res
                text = f"{self.format_number(rad)} рад = {self.format_number(res)}°"
                print("Результат:", text)
                self._record_ok("conv", "rad_to_deg", text)
            elif choice == "3":
                m = self.parse_number(input("Введите метры: "), "метры")
                cm, km = m * 100, m / 1000
                self.last_result = m
                text = f"{self.format_number(m)} м = {self.format_number(cm)} см = {self.format_number(km)} км"
                print("Результат:", text)
                self._record_ok("conv", "m_to_cm_km", text)
            elif choice == "4":
                cm = self.parse_number(input("Введите сантиметры: "), "сантиметры")
                m = cm / 100
                self.last_result = m
                text = f"{self.format_number(cm)} см = {self.format_number(m)} м"
                print("Результат:", text)
                self._record_ok("conv", "cm_to_m", text)
            else:
                raise CalcError("ConverterOptionError", f"Неверный пункт конвертера: '{choice}'.")
        except CalcError as err:
            self.print_error(err)
            self._record_error("conv", f"choice={choice}", err)

    def handle_memory_command(self, cmd: str) -> None:
        cmd_low = cmd.strip().lower()
        target = self.last_result if self.last_result is not None else 0.0
        try:
            if cmd_low == "mr":
                print(f"Память (M): {self.format_number(self.memory)}")
            elif cmd_low == "mc":
                self.memory = 0.0
                print("Память очищена (M = 0).")
            elif cmd_low == "m+":
                self.memory += target
                print(f"Добавлено {self.format_number(target)} в память. Текущая M: {self.format_number(self.memory)}")
            elif cmd_low == "m-":
                self.memory -= target
                print(f"Вычтено {self.format_number(target)} из памяти. Текущая M: {self.format_number(self.memory)}")
        except CalcError as err:
            self.print_error(err)

    def show_history(self) -> None:
        if not self.history:
            print("\nИстория пока пуста.")
            return
        print(f"\n=== ИСТОРИЯ ({len(self.history)} записей) ===")
        for idx, item in enumerate(self.history, start=1):
            extra = f" | {item.details}" if item.details else ""
            print(f"{idx:>2}. [{item.timestamp}] [{item.mode}/{item.operation}] [{item.status}] -> {item.result_or_error}{extra}")

    def save_history_to_files(self) -> None:
        base_name = input("Имя файла без расширения (по умолчанию 'calc_history'): ").strip() or "calc_history"
        txt_path = f"{base_name}.txt"
        json_path = f"{base_name}.json"

        try:
            with open(txt_path, "w", encoding="utf-8") as f_txt:
                for idx, item in enumerate(self.history, start=1):
                    f_txt.write(
                        f"{idx}. [{item.timestamp}] ({item.mode}:{item.operation}) "
                        f"{item.status}: {item.result_or_error}"
                        f"{' — ' + item.details if item.details else ''}\n"
                    )

            payload: dict[str, Any] = {
                "exported_at": datetime.now().isoformat(),
                "memory": self.memory,
                "last_result": self.last_result,
                "entries": [asdict(e) for e in self.history],
            }
            with open(json_path, "w", encoding="utf-8") as f_json:
                json.dump(payload, f_json, ensure_ascii=False, indent=2)

            print(f"История сохранена в '{os.path.abspath(txt_path)}' и '{os.path.abspath(json_path)}'.")
        except OSError as exc:
            err = CalcError("FileIOError", f"Не удалось записать файл истории: {exc}")
            self.print_error(err)
            self._record_error("system", "save_history", err)

    def run_math_mode(self) -> None:
        print("\n=== БАЗОВЫЙ КАЛЬКУЛЯТОР (11 ФУНКЦИЙ) ===")
        for num, (name, desc) in self.MATH_FUNCTIONS.items():
            print(f"{num:>2}. {name:<13} — {desc}")
        print("Подсказка: в числах можно использовать 'ans' (прошлый ответ) и 'mem' (память).")

        while True:
            raw = input("\nФункция (1-11, название или 'назад'): ").strip()
            if raw.lower() in ("back", "назад", "exit", "quit"):
                break
            try:
                func_name = self.recognize_math_function(raw)
                res = self.execute_math_function(func_name)
                formatted = self.format_number(res)
                self.last_result = res
                print(f"Результат [{func_name}]: {formatted}")
                self._record_ok("math", func_name, formatted)
            except CalcError as err:
                self.print_error(err)
                self._record_error("math", raw, err)

    def run_geometry_mode(self) -> None:
        print("\n=== ГЕОМЕТРИЯ (12 ФУНКЦИЙ) ===")
        for num, (name, desc) in self.GEO_FUNCTIONS.items():
            print(f"{num:>2}. {name:<18} — {desc}")

        while True:
            raw = input("\nГеометрическая функция (1-12, название или 'назад'): ").strip()
            if raw.lower() in ("back", "назад", "exit", "quit"):
                break
            try:
                func_name = self.recognize_geo_function(raw)
                outputs = self.execute_geo_function(func_name)
                parts = []
                first_val: float | None = None
                for k, v in outputs.items():
                    f_val = self.format_number(v)
                    parts.append(f"{k} = {f_val}")
                    if first_val is None:
                        first_val = v
                if first_val is not None:
                    self.last_result = first_val
                summary = ", ".join(parts)
                print(f"Результат [{func_name}]: {summary}")
                self._record_ok("geo", func_name, summary)
            except CalcError as err:
                self.print_error(err)
                self._record_error("geo", raw, err)

    def print_main_menu(self) -> None:
        last_str = self.format_number(self.last_result) if self.last_result is not None else "нет"
        mem_str = self.format_number(self.memory)
        print("\n========================================================")
        print(f"  УНИВЕРСАЛЬНЫЙ КОНСОЛЬНЫЙ КАЛЬКУЛЯТОР | ans={last_str} | M={mem_str}")
        print("========================================================")
        print("  math (1)     — Базовый калькулятор (+, -, sin, cos, rand, sqrt, log, tan, pow)")
        print("  geo  (2)     — Геометрия (12 фигур и тел: площади, периметры, объёмы, Пифагор)")
        print("  conv (3)     — Конвертер величин (градусы/радианы, метры/см/км)")
        print("  m+ / m- / mr / mc — Работа с памятью калькулятора")
        print("  history      — Показать историю вычислений и ошибок")
        print("  save         — Сохранить историю в .txt и .json")
        print("  clear        — Очистить историю в текущей сессии")
        print("  menu / help  — Показать это меню")
        print("  exit / quit  — Выход")

    def run(self) -> None:
        self.print_main_menu()
        while True:
            try:
                cmd = input("\nКоманда / режим: ").strip()
                if not cmd:
                    continue
                low = cmd.lower()

                if low in ("exit", "quit", "выход"):
                    print("Выход из калькулятора.")
                    break
                if low in ("menu", "help", "меню"):
                    self.print_main_menu()
                elif low in ("math", "1", "база", "алгебра"):
                    self.run_math_mode()
                elif low in ("geo", "2", "гео", "геометрия"):
                    self.run_geometry_mode()
                elif low in ("conv", "3", "конвертер"):
                    self.run_converter_mode()
                elif low in ("m+", "m-", "mr", "mc"):
                    self.handle_memory_command(low)
                elif low in ("history", "hist", "история"):
                    self.show_history()
                elif low in ("save", "сохранить"):
                    self.save_history_to_files()
                elif low in ("clear", "очистить"):
                    self.history.clear()
                    print("История сессии очищена.")
                else:
                    # Позволяем сразу ввести название/номер функции из math или geo
                    try:
                        func_name = self.recognize_math_function(cmd)
                        res = self.execute_math_function(func_name)
                        formatted = self.format_number(res)
                        self.last_result = res
                        print(f"Результат [{func_name}]: {formatted}")
                        self._record_ok("math", func_name, formatted)
                    except CalcError as math_err:
                        if math_err.error_type != "FunctionNotFoundError":
                            self.print_error(math_err)
                            self._record_error("math", cmd, math_err)
                        else:
                            try:
                                g_name = self.recognize_geo_function(cmd)
                                outputs = self.execute_geo_function(g_name)
                                summary = ", ".join(f"{k} = {self.format_number(v)}" for k, v in outputs.items())
                                first_val = next(iter(outputs.values()))
                                self.last_result = first_val
                                print(f"Результат [{g_name}]: {summary}")
                                self._record_ok("geo", g_name, summary)
                            except CalcError as geo_err:
                                if geo_err.error_type == "GeoFunctionNotFoundError":
                                    err = CalcError(
                                        "CommandNotFoundError",
                                        f"Неизвестная команда или функция '{cmd}'. Введите 'help' для списка команд."
                                    )
                                    self.print_error(err)
                                    self._record_error("main", cmd, err)
                                else:
                                    self.print_error(geo_err)
                                    self._record_error("geo", cmd, geo_err)

            except KeyboardInterrupt:
                print("\nПрервано пользователем (KeyboardInterrupt).")
                break
            except Exception as exc:
                err = CalcError("UnexpectedRuntimeError", str(exc))
                self.print_error(err)
                self._record_error("system", cmd if "cmd" in locals() else "unknown", err)


if __name__ == "__main__":
    CalculatorApp().run()