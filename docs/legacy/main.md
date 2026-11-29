---
owner: "@LYarmoliuk"
status: published
review_date: 2027-02-27
tags: [legacy, ops]
---
# Legacy-компонент `app.main`

*Мінімальний реверс-інжиніринг (ЛР№12).* Компонент обрано автоматично за аудитом документації: 100% функцій без docstring, у `docs/` згадується.
Файл: `app/main.py`. Кожне твердження нижче має рівень довіри: **verified** (перевірено аналізом коду) або **assumed**
(гіпотеза, що потребує підтвердження).

> Оновлено після CAPA-1: стримування відмов застосовано (`app/ops_guard.py`).

## Граф залежностей

```mermaid
flowchart LR
    C0["викликачів у коді не знайдено"] -.-> M
    M["app.main"]
    M --> I_get_dependency_with_resilience["app.dependency.get_dependency_with_resilience (internal)"]
    M --> I_request_dependency["app.dependency.request_dependency (internal)"]
```

## Функції

| Функція | Параметри | CC | Docstring | Залежності | Рядок |
|---|---|---|---|---|---|
| `get_tasks` | - | 1 | ні | - | 22 |
| `get_task` | task_id | 2 | ні | - | 30 |
| `create_task` | task_data | 2 | ні | - | 44 |
| `update_task_status` | task_id, status | 2 | ні | - | 58 |
| `delete_task` | task_id | 2 | ні | - | 71 |
| `dependency_raw` | - | 1 | ні | `request_dependency` | 81 |
| `dependency_resilient` | - | 1 | ні | `get_dependency_with_resilience` | 86 |
| `lab10_stats_v2` | - | 1 | ні | - | 96 |

## Схема даних і конфігурація

Класів зі схемою даних у модулі не виявлено (verified: AST).

Змінні середовища: `STATS_V2_TTL`.

## Твердження і рівні довіри

| Твердження | Рівень довіри | Доказ |
|---|---|---|
| Модуль `app.main` містить 8 функцій і 0 класів, 99 рядків коду | verified | AST-аналіз |
| Залежності виклику: `get_dependency_with_resilience`, `request_dependency` | verified | AST: імпорти, що викликаються у функціях |
| Викликачі: не знайдено | verified | пошук імпортів у репозиторії |
| Тести, що посилаються на модуль: tests/test_checkout.py | verified | пошук у `tests/` |
| Змінні середовища: STATS_V2_TTL | verified | regexp за вихідним кодом |
| Призначення модуля випливає з назв функцій (`get_tasks`, `get_task`, `create_task`, `update_task_status`) | assumed | гіпотеза за назвами; потребує підтвердження власником коду |
| Збій залежності в продакшні має ту саму поведінку, що й у симуляції (виняток `OSError`) | assumed | перевіряється fault-injection у INC-001, але не на реальній інфраструктурі |
| Продакшн-навантаження на модуль невелике | assumed | метрик використання немає |

## Реєстр технічного боргу

| ID | Тип | Опис | Довіра | Наслідок | Пріоритет |
|---|---|---|---|---|---|
| TD-01 | documentation debt | Немає docstring: `get_tasks`, `get_task`, `create_task`, `update_task_status`, `delete_task`, `dependency_raw` та ін. | verified (AST) | призначення відновлюється лише з коду | середній |
| TD-02 | documentation debt | Немає docstring модуля | verified (AST) | контекст модуля не зафіксовано | низький |
| TD-03 | architecture debt | Модуль не імпортується іншими файлами проєкту | verified (пошук імпортів) | можливо, мертвий код або точка входу; потребує підтвердження | низький |
