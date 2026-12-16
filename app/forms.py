import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation


def text(form, name, label, max_length, min_length=1):
    value = form.get(name, "").strip()
    if min_length == 1 and not value:
        raise ValueError(f"Заполните поле «{label}»")
    if len(value) < min_length:
        raise ValueError(f"«{label}»: слишком короткое значение, минимум символов: {min_length}")
    if len(value) > max_length:
        raise ValueError(f"«{label}»: не больше {max_length} символов")
    return value


def optional_text(form, name, label, max_length):
    return text(form, name, label, max_length, min_length=0) or None


def integer(form, name, label, low=0, high=1_000_000):
    raw = form.get(name, "").strip()
    if not re.fullmatch(r"[0-9]{1,9}", raw) or not low <= int(raw) <= high:
        raise ValueError(f"«{label}»: введите целое число от {low} до {high}")
    return int(raw)


def choice(form, name, label):
    raw = form.get(name, "").strip()
    if not re.fullmatch(r"[0-9]{1,9}", raw):
        raise ValueError(f"Выберите значение в поле «{label}»")
    return int(raw)


def price(form, name, label):
    raw = form.get(name, "").replace(" ", "").replace(",", ".")
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"«{label}»: введите число") from None
    if not value.is_finite() or not Decimal("0.01") <= value <= Decimal("99999999.99"):
        raise ValueError(f"«{label}»: введите число больше 0 и меньше 100 000 000")
    return value.quantize(Decimal("0.01"))


def phone(form, name="phone"):
    digits = re.sub(r"[^0-9]", "", form.get(name, ""))
    if len(digits) == 11 and digits[0] in "78":
        return "+7" + digits[1:]
    if len(digits) == 10:
        return "+7" + digits
    raise ValueError("Телефон: введите номер в формате +7 701 123 45 67")


def email(form, name="email"):
    value = form.get(name, "").strip().lower()
    if len(value) > 100 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        raise ValueError("Введите корректный email, например name@mail.kz")
    return value


def optional_int(args, name):
    raw = args.get(name, "").strip()
    return int(raw) if re.fullmatch(r"[0-9]{1,9}", raw) else None


def birth_date(form, name="birth_date"):
    raw = form.get(name, "").strip()
    if not raw:
        return None
    try:
        value = date.fromisoformat(raw)
    except ValueError:
        raise ValueError("Введите корректную дату рождения") from None
    if not date(1920, 1, 1) <= value <= date.today():
        raise ValueError("Дата рождения: с 1920 года до сегодняшнего дня")
    return value


def date_time(form, name, label):
    try:
        return datetime.strptime(form.get(name, "").strip()[:16], "%Y-%m-%dT%H:%M")
    except ValueError:
        raise ValueError(f"«{label}»: выберите дату и время") from None


def page(args, total, size):
    pages = max(1, -(-total // size))
    return min(max(1, optional_int(args, "page") or 1), pages), pages
